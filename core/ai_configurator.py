"""Đọc, sao lưu và hợp nhất an toàn cấu hình MCP (JSON / TOML / YAML) cho 10 AI Client."""

from __future__ import annotations

import json
import os
import re
import shutil
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from core.catalog import AIClientSpec, MCPServerSpec
from core.paths import get_backup_dir
from core.scanner import resolve_client_config_path

try:
    import tomllib  # Python 3.11+
except ImportError:
    tomllib = None


@dataclass
class ConfigApplyResult:
    """Kết quả ghi cấu hình cho một AI Client."""

    client_id: str
    client_name: str
    config_path: Path
    backup_path: Path | None
    mode: str  # "json_merge" | "toml_merge" | "yaml_merge" | "export_only"
    success: bool
    message: str


def _create_backup(target_path: Path, client_id: str) -> Path | None:
    """Tạo bản sao lưu có dấu thời gian trước khi chỉnh sửa file cấu hình."""
    if not target_path.exists():
        return None
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup_file = get_backup_dir() / f"{client_id}_{target_path.name}.{timestamp}.bak"
    shutil.copy2(target_path, backup_file)
    return backup_file


def _atomic_write_text(target_path: Path, content: str) -> None:
    """Ghi tệp nguyên tử qua tệp tạm rồi os.replace()."""
    target_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = target_path.with_suffix(target_path.suffix + ".tmp")
    tmp_path.write_text(content, encoding="utf-8")
    os.replace(tmp_path, target_path)


def _atomic_write_json(target_path: Path, payload: dict) -> None:
    """Ghi JSON nguyên tử và xác minh cú pháp trước khi thay thế bản chính."""
    serialized = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
    json.loads(serialized)
    _atomic_write_text(target_path, serialized)


def _load_existing_json(target_path: Path) -> dict:
    """Đọc an toàn file JSON hiện có (chấp nhận UTF-8 BOM hoặc file rỗng)."""
    if not target_path.exists():
        return {}
    raw = target_path.read_text(encoding="utf-8-sig").strip()
    if not raw:
        return {}
    data = json.loads(raw)
    if not isinstance(data, dict):
        raise ValueError(f"Cấu trúc JSON trong {target_path} không phải là đối tượng (object).")
    return data


def _toml_str(val: str) -> str:
    """Mã hóa chuỗi UTF-8 an toàn theo chuẩn TOML basic string (tương thích backslash Windows)."""
    return json.dumps(str(val), ensure_ascii=False)


def _strip_toml_sections(text: str, section_headers: set[str]) -> str:
    """Loại bỏ các section [header] cụ thể nhưng giữ nguyên mọi dòng khác và comment."""
    lines = text.splitlines(keepends=True)
    out: list[str] = []
    skipping = False
    header_re = re.compile(r"^\s*\[([^\]]+)\]\s*(?:#.*)?$")
    for line in lines:
        m = header_re.match(line.rstrip("\r\n"))
        if m:
            sec_name = m.group(1).strip()
            skipping = sec_name in section_headers
            if skipping:
                continue
        if not skipping:
            out.append(line)
    return "".join(out)


def _render_codex_toml_blocks(mcp_entries: dict[str, dict]) -> str:
    """Sinh các bảng TOML [mcp_servers.<name>] cho OpenAI Codex."""
    blocks: list[str] = []
    for key, cfg in mcp_entries.items():
        args_str = ", ".join(_toml_str(a) for a in cfg.get("args", []))
        lines = [
            f"[mcp_servers.{key}]",
            f"command = {_toml_str(cfg['command'])}",
            f"args = [{args_str}]",
            "enabled = true",
        ]
        env = cfg.get("env")
        if isinstance(env, dict) and env:
            lines.append("")
            lines.append(f"[mcp_servers.{key}.env]")
            for env_k, env_v in env.items():
                lines.append(f"{env_k} = {_toml_str(env_v)}")
        blocks.append("\n".join(lines))
    return "\n\n".join(blocks) + "\n"


def _merge_codex_toml(target_path: Path, mcp_entries: dict[str, dict]) -> None:
    """Hợp nhất an toàn [mcp_servers.*] vào ~/.codex/config.toml (giữ nguyên cấu hình cũ)."""
    existing_text = ""
    if target_path.exists():
        existing_text = target_path.read_text(encoding="utf-8-sig")
        if tomllib is not None and existing_text.strip():
            tomllib.loads(existing_text)

    drop_headers: set[str] = set()
    for key in mcp_entries:
        drop_headers.add(f"mcp_servers.{key}")
        drop_headers.add(f"mcp_servers.{key}.env")

    cleaned = _strip_toml_sections(existing_text, drop_headers).rstrip()
    new_blocks = _render_codex_toml_blocks(mcp_entries)
    merged = (cleaned + "\n\n" + new_blocks) if cleaned else new_blocks

    if tomllib is not None:
        tomllib.loads(merged)

    _atomic_write_text(target_path, merged)


def _yaml_scalar(val: str) -> str:
    """Mã hóa chuỗi UTF-8 an toàn theo chuẩn YAML double-quoted scalar."""
    return json.dumps(str(val), ensure_ascii=False)


def _render_hermes_yaml_entries(mcp_entries: dict[str, dict], indent: str = "  ") -> list[str]:
    """Sinh các dòng con dưới mcp_servers: cho ~/.hermes/config.yaml."""
    lines: list[str] = []
    sub = indent + "  "
    for key, cfg in mcp_entries.items():
        lines.append(f"{indent}{key}:\n")
        lines.append(f"{sub}command: {_yaml_scalar(cfg['command'])}\n")
        args = cfg.get("args", [])
        if args:
            lines.append(f"{sub}args:\n")
            for a in args:
                lines.append(f"{sub}  - {_yaml_scalar(a)}\n")
        else:
            lines.append(f"{sub}args: []\n")
        env = cfg.get("env")
        if isinstance(env, dict) and env:
            lines.append(f"{sub}env:\n")
            for env_k, env_v in env.items():
                lines.append(f"{sub}  {env_k}: {_yaml_scalar(env_v)}\n")
    return lines


def _merge_hermes_yaml(target_path: Path, mcp_entries: dict[str, dict]) -> None:
    """Hợp nhất an toàn mcp_servers vào ~/.hermes/config.yaml (giữ nguyên các key & server khác)."""
    existing_text = ""
    if target_path.exists():
        existing_text = target_path.read_text(encoding="utf-8-sig")

    if not existing_text.strip():
        merged = "mcp_servers:\n" + "".join(_render_hermes_yaml_entries(mcp_entries))
        _atomic_write_text(target_path, merged)
        return

    lines = existing_text.splitlines(keepends=True)
    if lines and not lines[-1].endswith("\n"):
        lines[-1] += "\n"

    top_re = re.compile(r"^mcp_servers\s*:(.*)$")
    start_idx = None
    inline_rest = ""
    for i, line in enumerate(lines):
        m = top_re.match(line.rstrip("\r\n"))
        if m:
            start_idx = i
            inline_rest = m.group(1).strip()
            break

    if start_idx is None:
        sep = "\n" if lines and lines[-1].strip() else ""
        merged = "".join(lines) + sep + "mcp_servers:\n" + "".join(_render_hermes_yaml_entries(mcp_entries))
        _atomic_write_text(target_path, merged)
        return

    end_idx = len(lines)
    for j in range(start_idx + 1, len(lines)):
        raw = lines[j]
        stripped = raw.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if not raw[0].isspace():
            end_idx = j
            break

    header_line = "mcp_servers:\n"
    if inline_rest in ("{}", "null", "~", ""):
        body_lines = lines[start_idx + 1 : end_idx] if inline_rest == "" else []
    else:
        raise ValueError("Mục 'mcp_servers' trong config.yaml đang dùng định dạng đặc biệt không thể tự hợp nhất an toàn.")

    filtered_body: list[str] = []
    skipping_indent: int | None = None
    target_keys = set(mcp_entries.keys())
    entry_re = re.compile(r"^(\s+)([A-Za-z0-9_.\-]+)\s*:")
    for bl in body_lines:
        stripped = bl.strip()
        if not stripped:
            if skipping_indent is None:
                filtered_body.append(bl)
            continue
        curr_indent = len(bl) - len(bl.lstrip(" "))
        if skipping_indent is not None:
            if curr_indent > skipping_indent:
                continue
            skipping_indent = None
        m = entry_re.match(bl)
        if m and curr_indent == 2 and m.group(2) in target_keys:
            skipping_indent = curr_indent
            continue
        filtered_body.append(bl)

    new_entries = _render_hermes_yaml_entries(mcp_entries, indent="  ")
    rebuilt = lines[:start_idx] + [header_line] + filtered_body + new_entries + lines[end_idx:]
    _atomic_write_text(target_path, "".join(rebuilt))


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
    """Sao lưu và hợp nhất cấu hình MCP an toàn vào AI Client (JSON / TOML / YAML / Export)."""
    target_path = resolve_client_config_path(spec)
    backup_path: Path | None = None

    try:
        backup_path = _create_backup(target_path, spec.id)
        backup_note = f" (đã sao lưu tại {backup_path.name})" if backup_path else ""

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
                message=f"Đã xuất file JSON nhập nhanh cho {spec.name}. {spec.setup_note}",
            )

        if spec.config_mode == "toml_merge":
            _merge_codex_toml(target_path, mcp_entries)
            return ConfigApplyResult(
                client_id=spec.id,
                client_name=spec.name,
                config_path=target_path,
                backup_path=backup_path,
                mode=spec.config_mode,
                success=True,
                message=f"Đã cập nhật {len(mcp_entries)} MCP Server vào cấu hình TOML của {spec.name}{backup_note}.",
            )

        if spec.config_mode == "yaml_merge":
            _merge_hermes_yaml(target_path, mcp_entries)
            return ConfigApplyResult(
                client_id=spec.id,
                client_name=spec.name,
                config_path=target_path,
                backup_path=backup_path,
                mode=spec.config_mode,
                success=True,
                message=f"Đã cập nhật {len(mcp_entries)} MCP Server vào cấu hình YAML của {spec.name}{backup_note}.",
            )

        existing = _load_existing_json(target_path)
        current_servers = existing.get("mcpServers")
        if current_servers is None:
            current_servers = {}
        elif not isinstance(current_servers, dict):
            raise ValueError(f"Trường 'mcpServers' trong {target_path} không đúng định dạng JSON object.")

        merged_servers = dict(current_servers)
        merged_servers.update(mcp_entries)
        existing["mcpServers"] = merged_servers
        _atomic_write_json(target_path, existing)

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
        backup_note = f" Bản sao lưu gốc được giữ tại: {backup_path}" if backup_path else ""
        return ConfigApplyResult(
            client_id=spec.id,
            client_name=spec.name,
            config_path=target_path,
            backup_path=backup_path,
            mode=spec.config_mode,
            success=False,
            message=f"Không thể ghi cấu hình cho {spec.name}: {exc}{backup_note}",
        )
