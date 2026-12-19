# HỆ THỐNG QUẢN LÝ CẮT GÁC TỰ ĐỘNG - QĐND VIỆT NAM

**Tác giả:** Phạm Hữu Trần Tiến - PTM - BCHQS TP Đà Nẵng  
**Phiên bản:** 1.0.0 (Offline 100%)  
**Mật khẩu đăng nhập mặc định:** `123456` (có thể đổi mật khẩu bất cứ lúc nào trong mục **Đổi mật khẩu**).

---

## 1. Mở sử dụng ngay không cần cài đặt (Offline 100%)
1. Giải nén thư mục gói phần mềm.
2. Nhấp đúp vào tệp **`Mo_Phan_Mem_Khong_Can_Cai_Dat.bat`** (hoặc mở trực tiếp `web/index.html`).
3. Nhập mật khẩu mặc định `123456` để đăng nhập.

## 2. Tự động tạo bộ cài `Setup.exe` & `Portable.zip` trên GitHub
1. Tạo 1 kho lưu trữ (Repository) mới trên GitHub.
2. Tải toàn bộ thư mục/tệp trong gói này lên kho lưu trữ (bao gồm `.github/workflows/build.yml`, `app.py`, `installer.iss`, `requirements.txt`, `web/index.html`, `assets/logo.ico`, `assets/logo.png`).
3. Vào tab **Actions** trên GitHub để theo dõi quá trình đóng gói tự động (khoảng 2–3 phút). Sau khi hoàn tất, vào mục **Releases** bên phải trang chủ kho để tải về:
   - `Setup_HeThong_CatGac_TuDong_v1.0.0.exe` (Bộ cài đặt Windows hoàn chỉnh có biểu tượng Quân hiệu).
   - `HeThong_CatGac_TuDong_Portable.zip` (Bản `.exe` giải nén mở thẳng không cần cài đặt).
