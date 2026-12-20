[Setup]
AppId={{97B8D4E2-4C3A-4F81-9E12-77A097C4B901}
AppName=Hệ Thống Quản Lý Cắt Gác Tự Động
AppVersion=1.0.0
AppPublisher=Tô Xuân Huy - Tiểu đoàn 97 - BTL Pháo Binh-Tên Lửa
DefaultDirName={autopf}\HeThong_CatGac_TuDong
DefaultGroupName=Hệ Thống Quản Lý Cắt Gác Tự Động
AllowNoIcons=yes
OutputDir=release_out
OutputBaseFilename=Setup_HeThong_CatGac_TuDong_v1.0.0
SetupIconFile=assets\logo.ico
Compression=lzma2/max
SolidCompression=yes
WizardStyle=modern
PrivilegesRequired=lowest

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Tasks]
Name: "desktopicon"; Description: "Tạo biểu tượng ngoài màn hình chính (Desktop)"; GroupDescription: "Tùy chọn bổ sung:"

[Files]
Source: "dist\HeThong_CatGac_TuDong\*"; DestDir: "{app}"; Flags: ignoreversion recursesubdirs createallsubdirs
Source: "assets\logo.ico"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\Hệ Thống Quản Lý Cắt Gác Tự Động"; Filename: "{app}\HeThong_CatGac_TuDong.exe"; IconFilename: "{app}\logo.ico"
Name: "{autodesktop}\Quản Lý Cắt Gác Tự Động"; Filename: "{app}\HeThong_CatGac_TuDong.exe"; IconFilename: "{app}\logo.ico"; Tasks: desktopicon

[Run]
Filename: "{app}\HeThong_CatGac_TuDong.exe"; Description: "Mở Hệ Thống Quản Lý Cắt Gác Tự Động ngay sau khi cài đặt"; Flags: nowait postinstall skipifsilent
