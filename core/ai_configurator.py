"""Đọc, sao lưu và hợp nhất an toàn cấu hình mcpServers cho các AI Client."""

from __future__ import annotations

import json
import os
import shutil
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from core.catalog import AIClientSpec, MCPServerSpec
from core.paths import expand_win_path, get_backup_dir


@dataclass
class ConfigApplyResult:
    """Kết quả ghi cấu hình cho một AI Client."""

    client_id: str
    client_name: str
    config_path: Path
    backup_path: Path | None
    mode: str  # "json_merge" | "export_only"
    success: bool
    message: str


def _resolve_target_path(spec: AIClientSpec) -> Path:
    """Lấy đường dẫn file cấu hình đích (ưu tiên đường dẫn mới nếu đã tồn tại)."""
    if spec.fallback_config_rel_path:
        fallback = expand_win_path(spec.fallback_config_rel_path)
        if fallback.exists() or fallback.parent.exists():
            return fallback
    return expand_win_path(spec.config_rel_path)


def _create_backup(target_path: Path, client_id: str) -> Path | None:
    """Tạo bản sao lưu có dấu thời gian trước khi chỉnh sửa file cấu hình."""
    if not target_path.exists():
        return None
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_file = get_backup_dir() / f"{client_id}_{target_path.name}.{timestamp}.bak"
    shutil.copy2(target_path, backup_file)
    return backup_file


def _load_existing_json(target_path: Path) -> dict:
    """Đọc an toàn file JSON hiện có (chấp nhận UTF-8 BOM hoặc file rỗng)."""
    if not target_path.exists():
        return {}
    raw = target_path.read_text(encoding="utf-8-sig").strip()
    if not raw:
        return {}
    data = json.loads(raw)
    if not isinstance(data, dict):
        raise ValueError(
            f"Cấu trúc JSON trong {target_path} không phải là đối tượng (object)."
        )
    return data


def _atomic_write_json(target_path: Path, payload: dict) -> None:
    """Ghi JSON nguyên tử qua file tạm rồi os.replace() và xác minh lại cú pháp."""
    target_path.parent.mkdir(parents=True, exist_ok=True)
    serialized = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
    tmp_path = target_path.with_suffix(target_path.suffix + ".tmp")
    tmp_path.write_text(serialized, encoding="utf-8")
    json.loads(tmp_path.read_text(encoding="utf-8"))
    os.replace(tmp_path, target_path)


def build_mcp_entries(
    python_executable: str,
    selected_servers: list[MCPServerSpec],
    deployed_paths: dict[str, Path],
) -> dict[str, dict]:
    """Tạo đối tượng mcpServers chuẩn cho các MCP Server được chọn."""
    entries: dict[str, dict] = {}
    for spec in selected_servers:
        script_path = deployed_paths[spec.id]
        entry: dict = {
            "command": python_executable,
            "args": [str(script_path)],
        }
        if spec.id == "qgis":
            entry["env"] = {
                "QGIS_MCP_HOST": "127.0.0.1",
                "QGIS_MCP_PORT": "9876",
            }
        entries[spec.config_key] = entry
    return entries


def apply_config_to_client(
    spec: AIClientSpec,
    mcp_entries: dict[str, dict],
) -> ConfigApplyResult:
    """Sao lưu và hợp nhất mcpServers vào file cấu hình của AI Client mà không mất dữ liệu cũ."""
    target_path = _resolve_target_path(spec)
    backup_path: Path | None = None

    try:
        backup_path = _create_backup(target_path, spec.id)
        if spec.config_mode == "export_only":
            payload = {"mcpServers": mcp_entries}
            _atomic_write_json(target_path, payload)
            return ConfigApplyResult(
                client_id=spec.id,
                client_name=spec.name,
                config_path=target_path,
                backup_path=backup_path,
                mode=spec.config_mode,
                success=True,
                message=(
                    f"Đã xuất file JSON nhập nhanh cho {spec.name}. "
                    f"Mở Cài đặt → MCP Servers → + Thêm → Nhập từ JSON để chọn tệp."
                ),
            )

        existing = _load_existing_json(target_path)
        current_servers = existing.get("mcpServers")
        if current_servers is None:
            current_servers = {}
        elif not isinstance(current_servers, dict):
            raise ValueError(
                f"Trường 'mcpServers' trong {target_path} không đúng định dạng JSON object."
            )

        merged_servers = dict(current_servers)
        merged_servers.update(mcp_entries)
        existing["mcpServers"] = merged_servers

        _atomic_write_json(target_path, existing)

        backup_note = f" (đã sao lưu tại {backup_path.name})" if backup_path else ""
        return ConfigApplyResult(
            client_id=spec.id,
            client_name=spec.name,
            config_path=target_path,
            backup_path=backup_path,
            mode=spec.config_mode,
            success=True,
            message=f"Đã cập nhật thành công {len(mcp_entries)} MCP Server vào {spec.name}{backup_note}.",
        )

    except json.JSONDecodeError as exc:
        backup_note = f" Bản sao lưu gốc được giữ tại: {backup_path}" if backup_path else ""
        return ConfigApplyResult(
            client_id=spec.id,
            client_name=spec.name,
            config_path=target_path,
            backup_path=backup_path,
            mode=spec.config_mode,
            success=False,
            message=(
                f"Tệp cấu hình hiện tại của {spec.name} bị lỗi cú pháp JSON (dòng {exc.lineno}). "
                f"Để tránh mất dữ liệu cũ, chương trình không ghi đè.{backup_note}"
            ),
        )
    except Exception as exc:
        return ConfigApplyResult(
            client_id=spec.id,
            client_name=spec.name,
            config_path=target_path,
            backup_path=backup_path,
            mode=spec.config_mode,
            success=False,
            message=f"Không thể ghi cấu hình cho {spec.name}: {exc}",
        )
