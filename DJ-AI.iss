; DJ AI 产品 · Inno Setup 安装脚本（阶段四）
; 用法：先用 PyInstaller 打出 dist\DJ-AI\，再用 Inno Setup 打开本文件编译，
; 产物在 Output\DJ-AI-Setup-1.0.exe。
; 数据口径：安装包不带曲库数据库；程序运行时把库放在
; %LOCALAPPDATA%\DJ-AI\dj_library.db，升级/卸载都不动它。

[Setup]
AppId={{8F3A2C1E-6B4D-4E9A-B7C2-5D1F0A9E8C34}
AppName=DJ AI 产品
AppVersion=1.0
AppPublisher=Azinc Kami
DefaultDirName={autopf}\DJ-AI
DefaultGroupName=DJ AI 产品
OutputDir=Output
OutputBaseFilename=DJ-AI-Setup-1.0
SetupIconFile=DJ-AI.ico
Compression=lzma2
SolidCompression=yes
WizardStyle=modern
DisableProgramGroupPage=yes

[Tasks]
Name: "desktopicon"; Description: "创建桌面快捷方式"; GroupDescription: "附加任务："

[Files]
; 打包产物全量装入程序目录，但不带数据库（数据归数据目录管）
Source: "dist\DJ-AI\*"; DestDir: "{app}"; Excludes: "dj_library.db"; Flags: recursesubdirs createallsubdirs
; 图标文件单独装一份，快捷方式直接指它，不依赖 exe 内嵌图标是否被系统缓存
Source: "DJ-AI.ico"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\DJ AI 产品"; Filename: "{app}\DJ-AI.exe"; IconFilename: "{app}\DJ-AI.ico"
Name: "{autodesktop}\DJ AI 产品"; Filename: "{app}\DJ-AI.exe"; IconFilename: "{app}\DJ-AI.ico"; Tasks: desktopicon

[Run]
Filename: "{app}\DJ-AI.exe"; Description: "现在启动 DJ AI 产品"; Flags: nowait postinstall skipifsilent
