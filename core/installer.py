"""Chạy lệnh winget, cài VS Code extension và thư viện Python ngầm không hiện cửa sổ CMD."""

from __future__ import annotations

import os
import shutil
import subprocess
from dataclasses import dataclass
from typing import Callable

LogCallback = Callable[[str], None]
CancelCheck = Callable[[], bool]


@dataclass
class InstallResult:
    """Kết quả thực thi một lệnh cài đặt."""

    success: bool
    message: str
    return_code: int = -1
    already_installed: bool = False


def _subprocess_creation_flags() -> int:
    """Ẩn hoàn toàn cửa sổ đen CMD khi gọi tiến trình con trên Windows."""
    if os.name == "nt":
        return getattr(subprocess, "CREATE_NO_WINDOW", 0)
    return 0


def _run_streamed_command(
    cmd: list[str],
    log_cb: LogCallback,
    is_cancelled: CancelCheck | None = None,
) -> tuple[int, list[str]]:
    """Chạy tiến trình con và truyền từng dòng log theo thời gian thực."""
    output_lines: list[str] = []
    try:
        proc = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            creationflags=_subprocess_creation_flags(),
        )
    except OSError as exc:
        msg = f"Không thể khởi chạy lệnh {' '.join(cmd)}: {exc}"
        log_cb(msg)
        return -1, [msg]

    assert proc.stdout is not None
    try:
        for raw_line in proc.stdout:
            if is_cancelled and is_cancelled():
                proc.terminate()
                log_cb("Người dùng đã yêu cầu hủy tiến trình.")
                return -2, output_lines
            line = raw_line.strip()
            if line:
                output_lines.append(line)
                log_cb(line)
        proc.wait()
    finally:
        proc.stdout.close()

    return proc.returncode, output_lines


def install_winget_package(
    package_id: str,
    display_name: str,
    log_cb: LogCallback,
    is_cancelled: CancelCheck | None = None,
) -> InstallResult:
    """Cài đặt phần mềm qua Windows Package Manager (winget) ở chế độ chạy ngầm."""
    if os.name != "nt":
        msg = f"Không thể cài {display_name}: winget chỉ hỗ trợ trên hệ điều hành Windows."
        log_cb(msg)
        return InstallResult(success=False, message=msg)

    winget_exe = shutil.which("winget")
    if not winget_exe:
        msg = (
            "Chưa tìm thấy winget (App Installer) trên máy. "
            "Vui lòng cài App Installer từ Microsoft Store trước khi thử lại."
        )
        log_cb(msg)
        return InstallResult(success=False, message=msg)

    cmd = [
        winget_exe,
        "install",
        "--id",
        package_id,
        "--exact",
        "--silent",
        "--accept-package-agreements",
        "--accept-source-agreements",
    ]
    log_cb(f"Đang cài đặt {display_name} ({package_id}) qua winget...")
    code, lines = _run_streamed_command(cmd, log_cb, is_cancelled)
    joined_low = "\n".join(lines).lower()

    if code == -2:
        return InstallResult(success=False, message=f"Đã hủy cài đặt {display_name}.", return_code=code)

    if code == 0:
        msg = f"Đã cài đặt thành công {display_name}."
        log_cb(msg)
        return InstallResult(success=True, message=msg, return_code=0)

    already_hints = (
        "already installed",
        "no available upgrade found",
        "found an existing package already installed",
    )
    if any(hint in joined_low for hint in already_hints):
        msg = f"{display_name} đã được cài đặt sẵn phiên bản mới nhất trên máy."
        log_cb(msg)
        return InstallResult(success=True, message=msg, return_code=code, already_installed=True)

    msg = f"Cài đặt {display_name} không thành công (mã thoát winget: {code}). Vui lòng kiểm tra log phía trên."
    log_cb(msg)
    return InstallResult(success=False, message=msg, return_code=code)


def install_vscode_extension(
    extension_id: str,
    display_name: str,
    log_cb: LogCallback,
    is_cancelled: CancelCheck | None = None,
) -> InstallResult:
    """Cài đặt tiện ích mở rộng cho VS Code (Cline / Continue)."""
    code_exe = shutil.which("code")
    if not code_exe:
        local_candidate = os.path.expandvars(r"%LOCALAPPDATA%\Programs\Microsoft VS Code\bin\code.cmd")
        if os.path.exists(local_candidate):
            code_exe = local_candidate
    if not code_exe:
        msg = f"Chưa tìm thấy lệnh 'code' của VS Code để cài {display_name}. Hãy cài VS Code trước."
        log_cb(msg)
        return InstallResult(success=False, message=msg)

    cmd = [code_exe, "--install-extension", extension_id, "--force"]
    log_cb(f"Đang cài extension VS Code cho {display_name} ({extension_id})...")
    code, _ = _run_streamed_command(cmd, log_cb, is_cancelled)
    if code == 0:
        msg = f"Đã cài đặt thành công extension {display_name}."
        log_cb(msg)
        return InstallResult(success=True, message=msg, return_code=0)
    msg = f"Không thể cài extension {display_name} (mã thoát: {code})."
    log_cb(msg)
    return InstallResult(success=False, message=msg, return_code=code)


def install_python_packages(
    python_exe: str,
    packages: list[str],
    log_cb: LogCallback,
    is_cancelled: CancelCheck | None = None,
) -> InstallResult:
    """Cài đặt các gói Python cần thiết cho MCP Server (fastmcp, pywin32...)."""
    if not packages:
        return InstallResult(success=True, message="Không có thư viện Python bổ sung cần cài.", return_code=0)

    cmd = [python_exe, "-m", "pip", "install", "--upgrade", *packages]
    log_cb(f"Đang cài thư viện Python: {', '.join(packages)}...")
    code, _ = _run_streamed_command(cmd, log_cb, is_cancelled)
    if code == 0:
        msg = f"Đã cài đặt xong thư viện: {', '.join(packages)}."
        log_cb(msg)
        return InstallResult(success=True, message=msg, return_code=0)
    msg = f"Lỗi khi cài thư viện Python (mã thoát: {code})."
    log_cb(msg)
    return InstallResult(success=False, message=msg, return_code=code)
