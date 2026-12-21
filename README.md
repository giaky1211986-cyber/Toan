# AEC MCP 1-Click Installer

Ứng dụng Windows (Python + PySide6) hỗ trợ quét phần mềm AEC, cài đặt phần mềm mã nguồn mở thay thế qua `winget`, triển khai MCP Server (AutoCAD COM API & QGIS Local Socket hỗ trợ VN-2000) và hợp nhất cấu hình an toàn cho 6 AI Client.

## Cấu trúc dự án

- `main.py`: Điểm khởi chạy ứng dụng GUI (Wizard 5 bước).
- `core/`: Danh mục phần mềm (`catalog.py`), quản lý đường dẫn (`paths.py`), quét Registry/Program Files (`scanner.py`), cài đặt `winget`/extension (`installer.py`), sao lưu & hợp nhất JSON an toàn (`ai_configurator.py`).
- `mcp_servers/`:
  - `autocad_mcp.py`: AutoCAD MCP Server qua Windows COM API (`pywin32`).
  - `qgis_mcp.py`: QGIS MCP Server kết nối TCP cục bộ `127.0.0.1:9876`.
  - `qgis_bridge_plugin.py`: Script chạy trong QGIS Python Console.
  - `office_mcp.py`: Office MCP Server qua COM API (`pywin32`) cho Microsoft Word, Excel, PowerPoint (có fallback sang WPS Office khi bật COM).
- `ui/`: Giao diện QSS (`styles.py`), QThread Worker (`workers.py`), cửa sổ 5 bước (`main_window.py`).
- `.github/workflows/build.yml`: Workflow GitHub Actions tự động build `AEC-MCP-1Click-Installer.exe` trên `windows-latest`.
- `build_exe_local.bat`: Script đóng gói `.exe` trực tiếp trên máy Windows bằng 1 lần nhấp đúp.
- `push_to_github.ps1`: Script PowerShell đẩy nhanh mã nguồn và tag lên repository GitHub của bạn.

## Cách 1: Build tự động trên GitHub Actions (khuyến nghị)

1. Giải nén file ZIP vào một thư mục trên máy (ví dụ `D:\aec-mcp-installer`).
2. Tạo repository mới trên GitHub (ví dụ `aec-mcp-installer`).
3. Mở PowerShell tại thư mục vừa giải nén và chạy:
   ```powershell
   powershell -ExecutionPolicy Bypass -File .\push_to_github.ps1 -RepoUrl "https://github.com/<tai-khoan>/aec-mcp-installer.git" -Tag "v1.2.0"
   ```
4. Đợi khoảng 3–5 phút, sau đó tải `AEC-MCP-1Click-Installer.exe` tại:
   - Mục **Releases** (bản phát hành `v1.2.0`), hoặc
   - Mục **Actions → Build AEC MCP 1-Click Installer → Artifacts → AEC-MCP-1Click-Installer-Windows**.

*Lưu ý:* Nếu đẩy thủ công bằng giao diện web GitHub, nhớ tạo đủ thư mục `.github/workflows/build.yml` (thư mục ẩn `.github` có thể bị bỏ qua nếu chỉ kéo thả không bật hiện file ẩn).

## Cách 2: Build trực tiếp trên máy Windows (không cần GitHub)

1. Cài đặt Python 3.10–3.12 (tích chọn **Add python.exe to PATH**).
2. Nhấp đúp `build_exe_local.bat`.
3. File thành phẩm nằm tại `dist\AEC-MCP-1Click-Installer.exe`.

## Chạy thử từ mã nguồn

```powershell
pip install -r requirements.txt
python main.py
```

## Lưu ý khi sử dụng MCP Server

- **AutoCAD MCP:** Mở sẵn AutoCAD và một bản vẽ `.dwg` trước khi gọi tool từ AI.
- **QGIS MCP:** Mở QGIS → **Plugins → Python Console → Show Editor** → mở file `qgis_bridge_plugin.py` (nút **Sao chép đường dẫn QGIS Bridge** ở Bước 5) và bấm **Run Script**.
- **Office MCP (Word / Excel / PowerPoint):** Mở sẵn ứng dụng và file đang làm việc trước khi gọi tool từ AI; công cụ `word_save_document` / `excel_save_workbook` / `ppt_save_presentation` chỉ lưu trực tiếp cho file đã có đường dẫn trên ổ đĩa.
- **WPS Office:** Hỗ trợ fallback qua `KWPS.Application`, `KET.Application`, `KWPP.Application` (một số bản WPS mới mặc định tắt COM automation).
- **Cherry Studio:** Ở Bước 5 mở file JSON đã xuất, sau đó vào **Cài đặt → MCP Servers → + Thêm → Nhập từ JSON**.
