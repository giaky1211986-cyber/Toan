"""QGIS MCP Server (FastMCP + Local TCP Socket Bridge).

Kết nối tới qgis_bridge_plugin.py đang chạy bên trong QGIS Python Console
tại địa chỉ QGIS_MCP_HOST:QGIS_MCP_PORT (mặc định 127.0.0.1:9876).
"""

from __future__ import annotations

import json
import logging
import os
import socket
import sys
from typing import Any

from fastmcp import FastMCP

logging.basicConfig(
    level=logging.INFO,
    stream=sys.stderr,
    format="[qgis-mcp] %(levelname)s: %(message)s",
)
logger = logging.getLogger("qgis_mcp")

HOST = os.environ.get("QGIS_MCP_HOST", "127.0.0.1")
PORT = int(os.environ.get("QGIS_MCP_PORT", "9876"))
TIMEOUT_SEC = float(os.environ.get("QGIS_MCP_TIMEOUT", "10.0"))

mcp = FastMCP(name="AEC-QGIS-MCP")


def _send_command(command: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
    """Gửi yêu cầu JSON kết thúc bằng ký tự xuống dòng tới QGIS Bridge và đọc phản hồi."""
    payload = json.dumps({"command": command, "params": params or {}}, ensure_ascii=False) + "\n"
    try:
        with socket.create_connection((HOST, PORT), timeout=TIMEOUT_SEC) as sock:
            sock.settimeout(TIMEOUT_SEC)
            sock.sendall(payload.encode("utf-8"))
            chunks: list[bytes] = []
            while True:
                data = sock.recv(65536)
                if not data:
                    break
                chunks.append(data)
                if b"\n" in data:
                    break
    except OSError as exc:
        raise RuntimeError(
            f"Không thể kết nối tới QGIS Bridge tại {HOST}:{PORT} ({exc}). "
            f"Hãy mở QGIS → Plugins → Python Console và chạy file qgis_bridge_plugin.py."
        ) from exc

    raw = b"".join(chunks).decode("utf-8", errors="replace").strip()
    if not raw:
        raise RuntimeError("QGIS Bridge không trả về dữ liệu.")
    first_line = raw.splitlines()[0]
    return json.loads(first_line)


@mcp.tool()
def ping_qgis() -> str:
    """Kiểm tra trạng thái kết nối tới QGIS Bridge đang chạy cục bộ."""
    try:
        resp = _send_command("ping")
        return json.dumps(resp, ensure_ascii=False, indent=2)
    except Exception as exc:
        logger.warning("Ping QGIS thất bại: %s", exc)
        return json.dumps({"status": "error", "message": str(exc)}, ensure_ascii=False)


@mcp.tool()
def list_layers() -> str:
    """Đọc danh sách toàn bộ các layer trong dự án QGIS đang mở (tên, loại, CRS, số đối tượng)."""
    try:
        resp = _send_command("list_layers")
        return json.dumps(resp, ensure_ascii=False, indent=2)
    except Exception as exc:
        logger.exception("Lỗi trong list_layers")
        return json.dumps({"status": "error", "message": str(exc)}, ensure_ascii=False)


@mcp.tool()
def get_project_crs_info() -> str:
    """Lấy thông tin hệ tọa độ (CRS) của dự án QGIS hiện hành và nhận diện có phải VN-2000 hay không."""
    try:
        resp = _send_command("get_project_crs_info")
        return json.dumps(resp, ensure_ascii=False, indent=2)
    except Exception as exc:
        logger.exception("Lỗi trong get_project_crs_info")
        return json.dumps({"status": "error", "message": str(exc)}, ensure_ascii=False)


@mcp.tool()
def get_layer_extent(layer_name: str) -> str:
    """Trả về khung bao tọa độ (xmin, ymin, xmax, ymax) và mã CRS của một layer theo tên."""
    try:
        resp = _send_command("get_layer_extent", {"layer_name": layer_name})
        return json.dumps(resp, ensure_ascii=False, indent=2)
    except Exception as exc:
        logger.exception("Lỗi trong get_layer_extent")
        return json.dumps({"status": "error", "message": str(exc)}, ensure_ascii=False)


if __name__ == "__main__":
    mcp.run()
