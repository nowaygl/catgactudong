import base64
import io
import json
import os
import sys
import threading
from datetime import datetime

import webview
from docx import Document
from docx.enum.section import WD_ORIENT
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt
import openpyxl


APP_TITLE = "Hệ Thống Quản Lý Cắt Gác Tự Động - Tiểu đoàn 1 - Lữ đoàn 96"
SHIFTS = [
    ("CA 1", "18:00 - 22:00"),
    ("CA 2", "22:00 - 00:00"),
    ("CA 3", "00:00 - 02:00"),
    ("CA 4", "02:00 - 04:00"),
    ("CA 5", "04:00 - 06:00"),
]

# Keep window reference and lock outside DesktopAPI so pywebview never tries to serialize them
_MAIN_WINDOW = None
_SAVE_LOCK = threading.Lock()


def resource_path(rel_path: str) -> str:
    if hasattr(sys, "_MEIPASS"):
        base = sys._MEIPASS
    else:
        base = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(base, rel_path)


def get_data_file_path() -> str:
    if getattr(sys, "frozen", False):
        exe_dir = os.path.dirname(sys.executable)
    else:
        exe_dir = os.path.dirname(os.path.abspath(__file__))

    local_data_dir = os.path.join(exe_dir, "data")
    try:
        os.makedirs(local_data_dir, exist_ok=True)
        test_file = os.path.join(local_data_dir, ".write_test")
        with open(test_file, "w", encoding="utf-8") as f:
            f.write("ok")
        os.remove(test_file)
        return os.path.join(local_data_dir, "catgac_data.json")
    except OSError:
        appdata = os.environ.get("APPDATA") or os.path.expanduser("~")
        fallback_dir = os.path.join(appdata, "HeThong_CatGac_TuDong")
        os.makedirs(fallback_dir, exist_ok=True)
        return os.path.join(fallback_dir, "catgac_data.json")


def set_cell_shading(cell, fill_hex: str):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill_hex)
    tcPr.append(shd)


def remove_table_borders(table):
    tblPr = table._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for b in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement(f"w:{b}")
        el.set(qn("w:val"), "none")
        borders.append(el)
    tblPr.append(borders)


def format_run(run, size=13, bold=False, italic=False):
    run.font.name = "Times New Roman"
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic


class DesktopAPI:
    def __init__(self):
        self._data_path = get_data_file_path()

    def load_data(self):
        with _SAVE_LOCK:
            if not os.path.exists(self._data_path):
                return ""
            try:
                with open(self._data_path, "r", encoding="utf-8") as f:
                    raw = f.read().strip()
                if not raw:
                    return ""
                try:
                    json.loads(raw)
                    return raw
                except json.JSONDecodeError:
                    # Auto-recover if file had trailing bytes from an interrupted write
                    obj, _ = json.JSONDecoder().raw_decode(raw)
                    clean = json.dumps(obj, ensure_ascii=False)
                    self._atomic_write(clean)
                    return clean
            except Exception:
                return ""

    def _atomic_write(self, text: str):
        os.makedirs(os.path.dirname(self._data_path), exist_ok=True)
        tmp_path = self._data_path + ".tmp"
        with open(tmp_path, "w", encoding="utf-8") as f:
            f.write(text)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp_path, self._data_path)

    def save_data(self, json_str: str):
        with _SAVE_LOCK:
            try:
                # Validate JSON before persisting so disk file is never corrupted
                json.loads(json_str)
                self._atomic_write(json_str)
                return {"ok": True, "path": self._data_path}
            except Exception as e:
                return {"ok": False, "error": str(e)}

    def export_backup_json(self, json_str: str, default_filename: str = ""):
        try:
            fname = default_filename or f"Sao_Luu_Cat_Gac_{datetime.now().strftime('%Y-%m-%d')}.json"
            save_path = None
            if _MAIN_WINDOW is not None:
                result = _MAIN_WINDOW.create_file_dialog(
                    webview.SAVE_DIALOG,
                    save_filename=fname,
                    file_types=("JSON Backup (*.json)",),
                )
                if result:
                    save_path = result if isinstance(result, str) else result[0]
            if not save_path:
                return {"ok": False, "cancelled": True}
            if not save_path.lower().endswith(".json"):
                save_path += ".json"
            with open(save_path, "w", encoding="utf-8") as f:
                f.write(json_str)
            return {"ok": True, "path": save_path}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def parse_excel_base64(self, b64_str: str):
        try:
            raw = base64.b64decode(b64_str)
            wb = openpyxl.load_workbook(io.BytesIO(raw), data_only=True)
            ws = wb.active
            rows = []
            for row in ws.iter_rows(values_only=True):
                vals = [str(c).strip() if c is not None else "" for c in row]
                if any(vals):
                    rows.append(vals)
            return {"ok": True, "rows": rows}
        except Exception as e:
            return {"ok": False, "error": str(e)}

    def export_docx(self, payload_json: str):
        try:
            data = json.loads(payload_json)
            date_iso = data.get("date", datetime.now().strftime("%Y-%m-%d"))
            default_name = f"Bang_Cat_Gac_{date_iso}.docx"

            save_path = None
            if _MAIN_WINDOW is not None:
                result = _MAIN_WINDOW.create_file_dialog(
                    webview.SAVE_DIALOG,
                    save_filename=default_name,
                    file_types=("Word Document (*.docx)",),
                )
                if result:
                    save_path = result if isinstance(result, str) else result[0]
            if not save_path:
                return {"ok": False, "cancelled": True}

            if not save_path.lower().endswith(".docx"):
                save_path += ".docx"

            doc = Document()
            sec = doc.sections[0]
            sec.orientation = WD_ORIENT.LANDSCAPE
            sec.page_width = Cm(29.7)
            sec.page_height = Cm(21.0)
            sec.top_margin = Cm(1.5)
            sec.bottom_margin = Cm(1.5)
            sec.left_margin = Cm(1.8)
            sec.right_margin = Cm(1.5)

            settings = data.get("settings", {})
            posts = data.get("posts", [])
            personnel = {p["id"]: p for p in data.get("personnel", [])}
            sched = data.get("schedule", {})
            absences = data.get("absences", {})
            pw = data.get("password", {})

            ht = doc.add_table(rows=1, cols=2)
            ht.alignment = WD_TABLE_ALIGNMENT.CENTER
            remove_table_borders(ht)
            c0, c1 = ht.rows[0].cells
            p0 = c0.paragraphs[0]
            p0.alignment = WD_ALIGN_PARAGRAPH.CENTER
            format_run(p0.add_run((settings.get("parentUnit") or "LỮ ĐOÀN 96") + "\n"), size=12)
            format_run(p0.add_run(settings.get("unitName") or "TIỂU ĐOÀN 1"), size=13, bold=True)

            p1 = c1.paragraphs[0]
            p1.alignment = WD_ALIGN_PARAGRAPH.CENTER
            format_run(p1.add_run("CỘNG HÒA XÃ HỘI CHỦ NGHĨA VIỆT NAM\n"), size=12, bold=True)
            format_run(p1.add_run("Độc lập - Tự do - Hạnh phúc"), size=13, bold=True)

            tp = doc.add_paragraph()
            tp.alignment = WD_ALIGN_PARAGRAPH.CENTER
            tp.paragraph_format.space_before = Pt(8)
            tp.paragraph_format.space_after = Pt(2)
            format_run(tp.add_run("BẢNG PHÂN CÔNG CANH GÁC DOANH TRẠI"), size=15, bold=True)

            dt = datetime.strptime(date_iso, "%Y-%m-%d")
            dp = doc.add_paragraph()
            dp.alignment = WD_ALIGN_PARAGRAPH.CENTER
            dp.paragraph_format.space_after = Pt(4)
            format_run(dp.add_run(f"Ngày {dt.day:02d} tháng {dt.month:02d} năm {dt.year}"), size=12.5, italic=True)

            pwp = doc.add_paragraph()
            pwp.alignment = WD_ALIGN_PARAGRAPH.CENTER
            pwp.paragraph_format.space_after = Pt(8)
            ch = pw.get("challenge") or "................"
            rs = pw.get("response") or "................"
            format_run(pwp.add_run(f"Mật khẩu canh gác: HỎI: {ch}   —   ĐÁP: {rs}"), size=12.5, bold=True)

            req_shifts = data.get("shifts")
            if isinstance(req_shifts, list) and len(req_shifts) >= 1:
                shift_list = [
                    (
                        s.get("code") or f"CA {i + 1}",
                        s.get("time") or "",
                        bool(s.get("deep", i in (2, 3))),
                    )
                    for i, s in enumerate(req_shifts)
                ]
            else:
                shift_list = [(c, t, i in (2, 3)) for i, (c, t) in enumerate(SHIFTS)]

            num_shifts = len(shift_list)
            tbl = doc.add_table(rows=1 + len(posts), cols=1 + num_shifts)
            tbl.style = "Table Grid"
            tbl.alignment = WD_TABLE_ALIGNMENT.CENTER

            hdr_cells = tbl.rows[0].cells
            hdr_cells[0].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
            format_run(hdr_cells[0].paragraphs[0].add_run("VỌNG GÁC"), size=12, bold=True)
            set_cell_shading(hdr_cells[0], "F3E5AB")

            for i, (code, tm, is_deep) in enumerate(shift_list):
                cell = hdr_cells[i + 1]
                cell.paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
                format_run(cell.paragraphs[0].add_run(f"{code}\n({tm})"), size=11, bold=True)
                set_cell_shading(cell, "FDE68A" if is_deep else "F3E5AB")

            for r_idx, post in enumerate(posts):
                row_cells = tbl.rows[r_idx + 1].cells
                p_cell = row_cells[0].paragraphs[0]
                p_cell.alignment = WD_ALIGN_PARAGRAPH.CENTER
                format_run(p_cell.add_run(f"VG {r_idx + 1}: {post.get('name', '')}"), size=12, bold=True)

                assigned = sched.get(post.get("id", ""), [None] * num_shifts)
                for c_idx in range(num_shifts):
                    slot_val = assigned[c_idx] if c_idx < len(assigned) else None
                    slot_ids = slot_val if isinstance(slot_val, list) else [slot_val]
                    para = row_cells[c_idx + 1].paragraphs[0]
                    para.alignment = WD_ALIGN_PARAGRAPH.LEFT if len(slot_ids) > 1 else WD_ALIGN_PARAGRAPH.CENTER
                    valid_any = False
                    for s_i, sid in enumerate(slot_ids):
                        sol = personnel.get(sid) if sid else None
                        prefix = f"{s_i + 1}. " if len(slot_ids) > 1 else ""
                        suffix = "\n" if s_i < len(slot_ids) - 1 else ""
                        if sol:
                            valid_any = True
                            format_run(
                                para.add_run(f"{prefix}{sol.get('rank', '')} {sol.get('name', '')}{suffix}"),
                                size=10.5 if len(slot_ids) > 1 else 12,
                                bold=(s_i == 0),
                            )
                        elif len(slot_ids) > 1:
                            format_run(para.add_run(f"{prefix}—{suffix}"), size=10.5)
                    if not valid_any and len(slot_ids) == 1:
                        format_run(para.add_run("—"), size=12)

            abs_items = []
            for sid, reason in absences.items():
                if sid in personnel:
                    sol = personnel[sid]
                    abs_items.append(f"{sol.get('rank', '')} {sol.get('name', '')} ({reason})")
            absp = doc.add_paragraph()
            absp.paragraph_format.space_before = Pt(8)
            absp.paragraph_format.space_after = Pt(12)
            if abs_items:
                format_run(
                    absp.add_run(f"Quân số vắng mặt ({len(abs_items)} đ/c - miễn gác & bảo lưu lượt): " + "; ".join(abs_items)),
                    size=11.5,
                    italic=True,
                )
            else:
                format_run(absp.add_run("Quân số tham gia canh gác: Đủ 100% quân số sẵn sàng."), size=11.5, italic=True)

            stbl = doc.add_table(rows=1, cols=3)
            stbl.alignment = WD_TABLE_ALIGNMENT.CENTER
            remove_table_borders(stbl)
            sigs = [
                (settings.get("makerTitle") or "NGƯỜI LẬP", settings.get("makerName") or ""),
                (settings.get("dutyTitle") or "TRỰC BAN NỘI VỤ", settings.get("dutyName") or ""),
                (settings.get("cmdTitle") or "CHỈ HUY DUYỆT", settings.get("cmdName") or ""),
            ]
            for idx, (title, name) in enumerate(sigs):
                sp = stbl.rows[0].cells[idx].paragraphs[0]
                sp.alignment = WD_ALIGN_PARAGRAPH.CENTER
                format_run(sp.add_run(f"{title}\n\n\n\n"), size=12, bold=True)
                format_run(sp.add_run(name), size=12, bold=True)

            doc.save(save_path)
            return {"ok": True, "path": save_path}
        except Exception as e:
            return {"ok": False, "error": str(e)}


def main():
    global _MAIN_WINDOW
    api = DesktopAPI()
    html_path = resource_path(os.path.join("web", "index.html"))
    _MAIN_WINDOW = webview.create_window(
        APP_TITLE,
        url=html_path,
        js_api=api,
        width=1320,
        height=820,
        min_size=(960, 620),
        background_color="#8b0000",
    )
    webview.start(http_server=True)


if __name__ == "__main__":
    main()
