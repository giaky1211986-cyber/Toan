"""Quản lý đường dẫn tài nguyên, thư mục triển khai MCP và tìm trình thông dịch Python."""

from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path

from core.catalog import APP_NAME, MCP_SERVERS


def get_base_dir() -> Path:
    """Trả về thư mục gốc tài nguyên (hỗ trợ cả chế độ mã nguồn và PyInstaller --onefile)."""
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return Path(getattr(sys, "_MEIPASS"))
    return Path(__file__).resolve().parent.parent


def get_deploy_root() -> Path:
    """Trả về thư mục lưu trữ lâu dài cho MCP Server và bản sao lưu cấu hình."""
    local_app_data = os.environ.get("LOCALAPPDATA")
    if local_app_data:
        root = Path(local_app_data) / "AEC-MCP-Installer"
    else:
        root = Path.home() / ".aec-mcp-installer"
    root.mkdir(parents=True, exist_ok=True)
    return root


def get_deployed_mcp_dir() -> Path:
    """Thư mục chứa các file MCP Server đã triển khai cố định."""
    mcp_dir = get_deploy_root() / "mcp_servers"
    mcp_dir.mkdir(parents=True, exist_ok=True)
    return mcp_dir


def get_backup_dir() -> Path:
    """Thư mục chứa bản sao lưu cấu hình JSON của AI Client."""
    backup_dir = get_deploy_root() / "backups"
    backup_dir.mkdir(parents=True, exist_ok=True)
    return backup_dir


def expand_win_path(template: str) -> Path:
    """Giải nén biến môi trường (%APPDATA%, %USERPROFILE%, %LOCALAPPDATA%) sang Path."""
    import re as _re

    expanded = os.path.expandvars(template)
    # Hỗ trợ thêm cú pháp %VAR% khi chạy kiểm thử đa nền tảng
    expanded = _re.sub(
        r"%([^%]+)%",
        lambda m: os.environ.get(m.group(1), m.group(0)),
        expanded,
    )
    if os.sep != "\\":
        expanded = expanded.replace("\\", os.sep)
    expanded = os.path.expanduser(expanded)
    return Path(expanded)


def deploy_mcp_servers(selected_server_ids: list[str] | None = None) -> dict[str, Path]:
    """Sao chép các script MCP Server từ gói cài đặt ra thư mục cố định.

    Cần thiết khi chạy bản đóng gói .exe (PyInstaller --onefile) vì thư mục tạm _MEIPASS
    sẽ bị xóa sau khi đóng ứng dụng.
    """
    src_dir = get_base_dir() / "mcp_servers"
    dst_dir = get_deployed_mcp_dir()
    deployed: dict[str, Path] = {}

    for spec in MCP_SERVERS:
        if selected_server_ids is not None and spec.id not in selected_server_ids:
            continue
        files_to_copy = (spec.entry_script,) + spec.helper_scripts
        for filename in files_to_copy:
            src_file = src_dir / filename
            if not src_file.exists():
                raise FileNotFoundError(
                    f"Không tìm thấy tệp MCP Server nguồn: {src_file}. "
                    f"Vui lòng kiểm tra lại cấu trúc thư mục dự án {APP_NAME}."
                )
            dst_file = dst_dir / filename
            shutil.copy2(src_file, dst_file)
            if filename == spec.entry_script:
                deployed[spec.id] = dst_file

    return deployed


def find_python_executable() -> str | None:
    """Tìm trình thông dịch Python thực trên máy người dùng (bỏ qua alias Microsoft Store).

    Khi ứng dụng được đóng gói thành file .exe, sys.executable trỏ tới chính file .exe đó
    nên không thể dùng để chạy MCP Server.
    """
    if not getattr(sys, "frozen", False):
        return sys.executable

    for cmd in ("python", "python3"):
        found = shutil.which(cmd)
        if found and "WindowsApps" not in found:
            return found

    local_app_data = os.environ.get("LOCALAPPDATA", "")
    search_roots = [
        Path(local_app_data) / "Programs" / "Python",
        Path(r"C:\Program Files"),
    ]
    candidates: list[Path] = []
    for root in search_roots:
        if root.exists():
            candidates.extend(root.glob("Python*/python.exe"))
    if candidates:
        candidates.sort(reverse=True)
        return str(candidates[0])

    return None
