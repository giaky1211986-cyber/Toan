"""Các QThread Worker để chạy quét máy, cài đặt winget/pip và triển khai 1-Click không treo GUI."""

from __future__ import annotations

import threading

from PySide6.QtCore import QThread, Signal

from core.ai_configurator import ConfigApplyResult, apply_config_to_client, build_mcp_entries
from core.catalog import AIClientSpec, MCPServerSpec
from core.installer import (
    InstallResult,
    install_python_packages,
    install_vscode_extension,
    install_winget_package,
)
from core.paths import deploy_mcp_servers, find_python_executable
from core.scanner import run_system_scan


class ScanWorker(QThread):
    """Chạy quét Registry / Program Files / CLI ở luồng nền."""

    finished_scan = Signal(object)

    def run(self) -> None:
        python_path = find_python_executable()
        report = run_system_scan(python_path)
        self.finished_scan.emit(report)


class SingleInstallWorker(QThread):
    """Cài đặt một phần mềm, gói Python (QwenPaw) hoặc extension đơn lẻ ở Bước 1 / Bước 2."""

    log_signal = Signal(str)
    finished_install = Signal(str, object)

    def __init__(
        self,
        task_id: str,
        display_name: str,
        winget_id: str | None = None,
        vscode_extension_id: str | None = None,
        install_vscode_first: bool = False,
        python_package: str | None = None,
    ) -> None:
        super().__init__()
        self.task_id = task_id
        self.display_name = display_name
        self.winget_id = winget_id
        self.vscode_extension_id = vscode_extension_id
        self.install_vscode_first = install_vscode_first
        self.python_package = python_package
        self._cancel_event = threading.Event()

    def cancel(self) -> None:
        self._cancel_event.set()

    def run(self) -> None:
        if self.python_package:
            python_exe = find_python_executable()
            if not python_exe:
                self.finished_install.emit(
                    self.task_id,
                    InstallResult(
                        success=False,
                        message=(
                            f"Chưa tìm thấy Python trên máy để cài {self.display_name}. "
                            "Hãy cài Python 3.11–3.13 trước (hoặc bấm nút 'Tải và mở bộ cài')."
                        ),
                    ),
                )
                return
            res = install_python_packages(
                python_exe,
                [self.python_package],
                self.log_signal.emit,
                self._cancel_event.is_set,
            )
            if res.success:
                res.message = (
                    f"Đã cài gói Python '{self.python_package}'. "
                    "Mở PowerShell chạy 'qwenpaw init --defaults' rồi 'qwenpaw app' để khởi động."
                )
            self.finished_install.emit(self.task_id, res)
            return

        if self.install_vscode_first and self.winget_id:
            vs_res = install_winget_package(
                self.winget_id,
                "Visual Studio Code",
                self.log_signal.emit,
                self._cancel_event.is_set,
            )
            if not vs_res.success:
                self.finished_install.emit(self.task_id, vs_res)
                return

        if self.vscode_extension_id:
            ext_res = install_vscode_extension(
                self.vscode_extension_id,
                self.display_name,
                self.log_signal.emit,
                self._cancel_event.is_set,
            )
            self.finished_install.emit(self.task_id, ext_res)
            return

        if self.winget_id:
            res = install_winget_package(
                self.winget_id,
                self.display_name,
                self.log_signal.emit,
                self._cancel_event.is_set,
            )
            self.finished_install.emit(self.task_id, res)
            return

        self.finished_install.emit(
            self.task_id,
            InstallResult(success=False, message=f"Không có gói cài đặt cho {self.display_name}."),
        )


class ActivationWorker(QThread):
    """Quy trình kích hoạt & cấu hình 1-Click tại Bước 4."""

    progress_signal = Signal(int, str)
    log_signal = Signal(str)
    finished_activation = Signal(list)

    def __init__(
        self,
        selected_clients: list[AIClientSpec],
        selected_servers: list[MCPServerSpec],
        install_python_deps: bool,
    ) -> None:
        super().__init__()
        self.selected_clients = selected_clients
        self.selected_servers = selected_servers
        self.install_python_deps = install_python_deps
        self._cancel_event = threading.Event()

    def cancel(self) -> None:
        self._cancel_event.set()

    def run(self) -> None:
        results: list[ConfigApplyResult] = []
        total_steps = 2 + (1 if self.install_python_deps else 0) + len(self.selected_clients)
        current_step = 0

        def advance(status_text: str) -> None:
            nonlocal current_step
            current_step += 1
            pct = min(100, int(current_step * 100 / max(1, total_steps)))
            self.progress_signal.emit(pct, status_text)

        python_exe = find_python_executable()
        if not python_exe:
            self.log_signal.emit(
                "LỖI: Không tìm thấy trình thông dịch Python trên máy. "
                "Vui lòng cài Python 3.10+ (winget install --id Python.Python.3.12 -e)."
            )
            self.progress_signal.emit(0, "Thiếu Python trên máy.")
            self.finished_activation.emit(results)
            return

        self.log_signal.emit(f"Python sử dụng: {python_exe}")

        if self.install_python_deps:
            pkgs = ["fastmcp"]
            if any(s.requires_pywin32 for s in self.selected_servers):
                pkgs.append("pywin32")
            advance("Đang kiểm tra / cài đặt thư viện Python...")
            dep_res = install_python_packages(
                python_exe, pkgs, self.log_signal.emit, self._cancel_event.is_set
            )
            if self._cancel_event.is_set():
                self.finished_activation.emit(results)
                return
            if not dep_res.success:
                self.log_signal.emit(
                    "CẢNH BÁO: Không cài được tự động một số thư viện Python; "
                    "bạn có thể chạy thủ công: pip install " + " ".join(pkgs)
                )

        advance("Đang triển khai tệp MCP Server...")
        try:
            deployed_paths = deploy_mcp_servers([s.id for s in self.selected_servers])
            for srv_id, path in deployed_paths.items():
                self.log_signal.emit(f"Đã triển khai [{srv_id}] → {path}")
        except Exception as exc:
            self.log_signal.emit(f"LỖI triển khai MCP Server: {exc}")
            self.progress_signal.emit(0, "Lỗi triển khai tệp MCP Server.")
            self.finished_activation.emit(results)
            return

        mcp_entries = build_mcp_entries(python_exe, self.selected_servers, deployed_paths)
        for client_spec in self.selected_clients:
            if self._cancel_event.is_set():
                self.log_signal.emit("Đã hủy giữa chừng.")
                break
            advance(f"Đang cấu hình {client_spec.name}...")
            res = apply_config_to_client(client_spec, mcp_entries)
            results.append(res)
            prefix = "THÀNH CÔNG" if res.success else "LỖI"
            self.log_signal.emit(f"[{prefix}] {res.client_name}: {res.message}")
            self.log_signal.emit(f"   → Đường dẫn: {res.config_path}")

        self.progress_signal.emit(100, "Hoàn tất quá trình kích hoạt 1-Click.")
        self.finished_activation.emit(results)
