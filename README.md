# Cài đặt 1 Click AI MCP (v1.3.0)

**Hỗ trợ:** LÊ NGUYỄN KHÁNH TOÀN • **Zalo:** `0902822878` • **Phát hành:** `21/12/2026`

Ứng dụng Windows (Python + PySide6) hỗ trợ quét tự động phần mềm AEC & Văn phòng, cài phần mềm mã nguồn mở thay thế qua `winget`, triển khai MCP Server (**AutoCAD COM API**, **QGIS Local Socket hỗ trợ VN-2000**, **Office Word/Excel/PowerPoint & WPS**) và ghi cấu hình an toàn cho **10 AI Client**.

## Danh sách 10 AI Client được hỗ trợ

### 6 AI chính theo mẫu
1. **Claude Desktop** (`json_merge` → `%APPDATA%\Claude\claude_desktop_config.json`)
2. **Antigravity** (`json_merge` → `%USERPROFILE%\.gemini\config\mcp_config.json`, fallback `%USERPROFILE%\.gemini\antigravity\mcp_config.json`)
3. **QwenPaw** (`export_only` → `%USERPROFILE%\.aec-mcp\qwenpaw_mcp_import.json`, có nút mở bộ cài & cài bằng `pip install qwenpaw`)
4. **Codex** (`toml_merge` → `%USERPROFILE%\.codex\config.toml`, mục `[mcp_servers.*]`)
5. **Hermes** (`yaml_merge` → `%USERPROFILE%\.hermes\config.yaml`, mục `mcp_servers:`)
6. **Cline** (`json_merge` → `%APPDATA%\Code\User\globalStorage\saoudrizwan.claude-dev\settings\cline_mcp_settings.json`)

### 4 AI bổ sung
7. **Cursor IDE** (`json_merge` → `%USERPROFILE%\.cursor\mcp.json`)
8. **Windsurf (Devin Desktop)** (`json_merge` → ưu tiên `%APPDATA%\devin\mcp_config.json` hoặc `%USERPROFILE%\.codeium\windsurf\mcp_config.json`)
9. **Cherry Studio** (`export_only` → `%USERPROFILE%\.aec-mcp\cherry_studio_mcp_import.json`)
10. **Continue (VS Code)** (`json_merge` → `%USERPROFILE%\.continue\mcpServers\aec_mcp.json`)

## Cập nhật & Build `.exe` tự động trên GitHub Actions

1. Giải nén file `aec-mcp-installer.zip` và chép đè vào thư mục dự án cũ (giữ nguyên thư mục `.git`).
2. Mở PowerShell ngay trong thư mục chứa `push_to_github.ps1` và chạy:
   ```powershell
   powershell -ExecutionPolicy Bypass -File .\push_to_github.ps1 -RepoUrl "https://github.com/giaky1211986-cyber/Toan.git" -Tag "v1.3.0"
   ```
3. Đợi 2–3 phút rồi tải `AEC-MCP-1Click-Installer.exe` bản `v1.3.0` tại mục **Releases** hoặc **Actions → Artifacts**.

## Build trực tiếp trên máy Windows (tùy chọn)

Nhấp đúp `build_exe_local.bat` (cần cài sẵn Python 3.10–3.12). File `.exe` xuất tại `dist\AEC-MCP-1Click-Installer.exe`.

## Lưu ý khi sử dụng MCP Server

- Đóng hẳn rồi mở lại AI Client sau khi cấu hình (Codex hỗ trợ `/mcp`, Hermes hỗ trợ `/reload-mcp`).
- **AutoCAD MCP:** Mở sẵn AutoCAD và bản vẽ `.dwg`.
- **Office MCP:** Mở sẵn Word / Excel / PowerPoint (hoặc WPS khi bật COM).
- **QGIS MCP:** Chạy `qgis_bridge_plugin.py` trong QGIS Python Console (cổng `127.0.0.1:9876`).
