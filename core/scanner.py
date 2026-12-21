"""Quét Windows Registry, Program Files, CLI và tiện ích VS Code để nhận diện phần mềm."""

from __future__ import annotations

import os
import shutil
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

from core.catalog import AEC_GROUPS, AI_CLIENTS, AECGroupSpec, AIClientSpec
from core.paths import expand_win_path

try:
    import winreg
except ImportError:  # Cho phép chạy kiểm thử trên Linux/macOS mà không lỗi import
    winreg = None


@dataclass
class DetectedApp:
    """Thông tin một phần mềm phát hiện được trên máy."""

    name: str
    version: str = ""
    install_location: str = ""
    source: str = "registry"  # "registry" | "filesystem" | "extension" | "cli"


@dataclass
class ClientScanResult:
    """Kết quả quét một AI Client."""

    spec: AIClientSpec
    installed: bool
    version: str = ""
    install_location: str = ""
    vscode_installed: bool = False
    extension_installed: bool = False
    resolved_config_path: Path | None = None
    note: str = ""


@dataclass
class GroupScanResult:
    """Kết quả quét một nhóm phần mềm AEC."""

    spec: AECGroupSpec
    proprietary_apps: list[DetectedApp] = field(default_factory=list)
    oss_apps: list[DetectedApp] = field(default_factory=list)

    @property
    def has_proprietary(self) -> bool:
        return len(self.proprietary_apps) > 0

    @property
    def has_oss(self) -> bool:
        return len(self.oss_apps) > 0


@dataclass
class ScanReport:
    """Báo cáo tổng hợp sau khi quét máy tính."""

    winget_available: bool
    python_path: str | None
    uv_available: bool
    clients: dict[str, ClientScanResult]
    groups: dict[str, GroupScanResult]
    warnings: list[str] = field(default_factory=list)


def _read_registry_installed_apps() -> list[DetectedApp]:
    """Đọc danh sách phần mềm đã cài từ Windows Registry (HKLM, WOW6432Node, HKCU)."""
    apps: list[DetectedApp] = []
    if winreg is None:
        return apps

    uninstall_paths = [
        (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"),
        (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall"),
        (winreg.HKEY_CURRENT_USER, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"),
    ]
    seen: set[tuple[str, str]] = set()

    for root_key, sub_path in uninstall_paths:
        try:
            with winreg.OpenKey(root_key, sub_path) as key:
                subkey_count, _, _ = winreg.QueryInfoKey(key)
                for idx in range(subkey_count):
                    try:
                        subkey_name = winreg.EnumKey(key, idx)
                        with winreg.OpenKey(key, subkey_name) as app_key:
                            name = _read_reg_value(app_key, "DisplayName")
                            if not name:
                                continue
                            version = _read_reg_value(app_key, "DisplayVersion")
                            location = _read_reg_value(app_key, "InstallLocation")
                            dedup_key = (name.strip().lower(), version.strip().lower())
                            if dedup_key not in seen:
                                seen.add(dedup_key)
                                apps.append(
                                    DetectedApp(
                                        name=name.strip(),
                                        version=version.strip(),
                                        install_location=location.strip(),
                                        source="registry",
                                    )
                                )
                    except OSError:
                        continue
        except OSError:
            continue
    return apps


def _read_reg_value(key, value_name: str) -> str:
    """Đọc an toàn một giá trị chuỗi trong Registry."""
    try:
        value, _ = winreg.QueryValueEx(key, value_name)
        return str(value) if value is not None else ""
    except OSError:
        return ""


def _program_file_roots() -> list[Path]:
    """Trả về danh sách các thư mục Program Files tồn tại trên máy."""
    candidates = [
        os.environ.get("ProgramFiles", r"C:\Program Files"),
        os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)"),
        os.path.expandvars(r"%LOCALAPPDATA%\Programs"),
    ]
    roots: list[Path] = []
    for raw in candidates:
        p = Path(raw)
        if raw and p.exists() and p not in roots:
            roots.append(p)
    return roots


def _scan_filesystem_patterns(patterns: tuple[str, ...]) -> list[DetectedApp]:
    """Quét sự tồn tại của thư mục/tệp cài đặt theo danh sách glob pattern."""
    found: list[DetectedApp] = []
    seen_paths: set[str] = set()
    for root in _program_file_roots():
        for pattern in patterns:
            normalized = pattern.replace("\\", os.sep)
            for match in root.glob(normalized):
                key = str(match).lower()
                if key in seen_paths:
                    continue
                seen_paths.add(key)
                label = match.parent.name if match.is_file() else match.name
                found.append(
                    DetectedApp(
                        name=label,
                        version="",
                        install_location=str(match),
                        source="filesystem",
                    )
                )
    return found


def _get_installed_vscode_extensions() -> set[str]:
    """Liệt kê ID các tiện ích VS Code đang cài qua thư mục ~/.vscode/extensions và CLI."""
    ext_ids: set[str] = set()
    ext_dir = Path.home() / ".vscode" / "extensions"
    if ext_dir.exists():
        for entry in ext_dir.iterdir():
            if entry.is_dir() and "-" in entry.name:
                base = entry.name.rsplit("-", 1)[0].strip().lower()
                if "." in base:
                    ext_ids.add(base)

    code_cli = shutil.which("code")
    if code_cli:
        kwargs: dict = {
            "capture_output": True,
            "text": True,
            "timeout": 10,
            "encoding": "utf-8",
            "errors": "replace",
        }
        if os.name == "nt":
            kwargs["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        try:
            proc = subprocess.run([code_cli, "--list-extensions"], **kwargs)
            if proc.returncode == 0:
                for line in proc.stdout.splitlines():
                    item = line.strip().lower()
                    if item:
                        ext_ids.add(item)
        except (OSError, subprocess.SubprocessError):
            pass

    return ext_ids


def _match_registry_apps(registry_apps: list[DetectedApp], keywords: tuple[str, ...]) -> list[DetectedApp]:
    """Lọc phần mềm trong Registry khớp từ khóa (bỏ qua gói phụ Autodesk)."""
    results: list[DetectedApp] = []
    lowered_kw = tuple(k.lower() for k in keywords)
    for app in registry_apps:
        name_low = app.name.lower()
        if any(kw in name_low for kw in lowered_kw):
            if any(
                noise in name_low
                for noise in ("hotfix", "service pack", "object enabler", "license service", "identity manager")
            ):
                continue
            results.append(app)
    return results


def _dedupe_apps(apps: list[DetectedApp]) -> list[DetectedApp]:
    """Gộp kết quả từ Registry và File System để tránh hiển thị lặp."""
    deduped: list[DetectedApp] = []
    seen_names: set[str] = set()
    for app in sorted(apps, key=lambda a: (0 if a.source == "registry" else 1, a.name.lower())):
        normalized = app.name.strip().lower()
        if normalized not in seen_names:
            seen_names.add(normalized)
            deduped.append(app)
    return deduped


def resolve_client_config_path(spec: AIClientSpec) -> Path:
    """Xác định đường dẫn file cấu hình thực tế của AI Client."""
    primary = expand_win_path(spec.config_rel_path)
    if not spec.fallback_config_rel_path:
        return primary
    fallback = expand_win_path(spec.fallback_config_rel_path)
    if spec.prefer_fallback:
        if fallback.exists() or fallback.parent.exists():
            return fallback
        return primary
    if primary.exists():
        return primary
    if fallback.exists() or fallback.parent.exists():
        return fallback
    return primary


def run_system_scan(python_path: str | None) -> ScanReport:
    """Thực hiện quét toàn bộ máy tính và trả về ScanReport."""
    registry_apps = _read_registry_installed_apps()
    vscode_exts = _get_installed_vscode_extensions()
    winget_ok = shutil.which("winget") is not None
    uv_ok = shutil.which("uv") is not None
    warnings: list[str] = []

    if os.name != "nt":
        warnings.append(
            "Hệ điều hành hiện tại không phải Windows; chức năng quét Registry và cài qua winget bị vô hiệu hóa."
        )
    elif not winget_ok:
        warnings.append(
            "Chưa phát hiện winget (App Installer). Vui lòng cài App Installer từ Microsoft Store để dùng cài đặt tự động."
        )
    if not python_path:
        warnings.append("Chưa tìm thấy Python trên máy. Hãy cài Python 3.10+ để khởi chạy các MCP Server.")

    vscode_matches = _match_registry_apps(registry_apps, ("visual studio code",))
    vscode_exists = (
        bool(vscode_matches)
        or shutil.which("code") is not None
        or expand_win_path(r"%LOCALAPPDATA%\Programs\Microsoft VS Code\Code.exe").exists()
    )

    client_results: dict[str, ClientScanResult] = {}
    for spec in AI_CLIENTS:
        matches = _match_registry_apps(registry_apps, spec.registry_keywords)
        hint_path = ""
        for hint in spec.program_hints:
            p = expand_win_path(hint)
            if p.exists():
                hint_path = str(p)
                break

        cli_path = shutil.which(spec.cli_command) if spec.cli_command else None
        cfg_hint_path = ""
        for ch in spec.config_hints:
            cp = expand_win_path(ch)
            if cp.exists():
                cfg_hint_path = str(cp)
                break

        cfg_path = resolve_client_config_path(spec)
        if spec.vscode_extension_id:
            ext_installed = spec.vscode_extension_id.lower() in vscode_exts
            is_installed = vscode_exists and ext_installed
            version_text = "Đã cài extension" if ext_installed else ("Đã có VS Code" if vscode_exists else "")
            location_text = str(cfg_path.parent) if is_installed else hint_path
            client_results[spec.id] = ClientScanResult(
                spec=spec,
                installed=is_installed,
                version=version_text,
                install_location=location_text,
                vscode_installed=vscode_exists,
                extension_installed=ext_installed,
                resolved_config_path=cfg_path,
                note=spec.setup_note,
            )
        else:
            installed = bool(matches) or bool(hint_path) or bool(cli_path) or bool(cfg_hint_path)
            if matches and matches[0].version:
                version_text = matches[0].version
            elif cli_path:
                version_text = "CLI sẵn sàng"
            elif cfg_hint_path:
                version_text = "Đã phát hiện thư mục cấu hình"
            else:
                version_text = ""
            location_text = (
                matches[0].install_location
                if matches and matches[0].install_location
                else (hint_path or cli_path or cfg_hint_path)
            )
            client_results[spec.id] = ClientScanResult(
                spec=spec,
                installed=installed,
                version=version_text,
                install_location=location_text,
                resolved_config_path=cfg_path,
                note=spec.setup_note,
            )

    group_results: dict[str, GroupScanResult] = {}
    for group in AEC_GROUPS:
        prop_reg = _match_registry_apps(registry_apps, group.proprietary_keywords)
        prop_fs = _scan_filesystem_patterns(group.proprietary_folder_patterns)
        oss_reg = _match_registry_apps(registry_apps, group.oss_keywords)
        oss_fs = _scan_filesystem_patterns(group.oss_folder_patterns)
        group_results[group.id] = GroupScanResult(
            spec=group,
            proprietary_apps=_dedupe_apps(prop_reg + prop_fs),
            oss_apps=_dedupe_apps(oss_reg + oss_fs),
        )

    return ScanReport(
        winget_available=winget_ok,
        python_path=python_path,
        uv_available=uv_ok,
        clients=client_results,
        groups=group_results,
        warnings=warnings,
    )
