"""Script cầu nối chạy trong QGIS Python Console để phục vụ qgis_mcp.py.

Cách dùng:
1. Mở QGIS Desktop (LTR).
2. Vào menu Plugins → Python Console → Show Editor.
3. Mở file qgis_bridge_plugin.py này và nhấn nút Run Script.
Bridge sẽ lắng nghe không khóa giao diện tại 127.0.0.1:9876 bằng QTimer (chạy an toàn trên Qt main thread).
"""

from __future__ import annotations

import json
import socket

from qgis.PyQt.QtCore import QTimer
from qgis.core import QgsMapLayerType, QgsProject

BRIDGE_HOST = "127.0.0.1"
BRIDGE_PORT = 9876


def _layer_type_label(layer) -> str:
    layer_type = layer.type()
    if layer_type == QgsMapLayerType.VectorLayer:
        return "vector"
    if layer_type == QgsMapLayerType.RasterLayer:
        return "raster"
    return str(layer_type)


def _handle_command(command: str, params: dict) -> dict:
    project = QgsProject.instance()

    if command == "ping":
        return {
            "status": "ok",
            "message": "QGIS Bridge đang hoạt động.",
            "project_title": project.title() or project.fileName() or "(Dự án chưa lưu)",
        }

    if command == "list_layers":
        root = project.layerTreeRoot()
        items = []
        for layer in project.mapLayers().values():
            node = root.findLayer(layer.id())
            feature_count = None
            if layer.type() == QgsMapLayerType.VectorLayer:
                feature_count = int(layer.featureCount())
            items.append(
                {
                    "id": layer.id(),
                    "name": layer.name(),
                    "type": _layer_type_label(layer),
                    "crs_authid": layer.crs().authid(),
                    "crs_description": layer.crs().description(),
                    "feature_count": feature_count,
                    "visible": bool(node.isVisible()) if node is not None else True,
                }
            )
        return {"status": "ok", "count": len(items), "layers": items}

    if command == "get_project_crs_info":
        crs = project.crs()
        desc = crs.description()
        is_vn2000 = "vn-2000" in desc.lower() or "vn2000" in desc.lower()
        return {
            "status": "ok",
            "project_title": project.title() or "(Không có tiêu đề)",
            "project_file": project.fileName(),
            "authid": crs.authid(),
            "description": desc,
            "proj4": crs.toProj(),
            "is_geographic": bool(crs.isGeographic()),
            "is_vn2000_detected": is_vn2000,
        }

    if command == "get_layer_extent":
        target_name = str(params.get("layer_name", "")).strip()
        if not target_name:
            return {"status": "error", "message": "Thiếu tham số layer_name."}
        matches = project.mapLayersByName(target_name)
        if not matches:
            return {"status": "error", "message": f"Không tìm thấy layer: {target_name}"}
        layer = matches[0]
        ext = layer.extent()
        return {
            "status": "ok",
            "layer_name": layer.name(),
            "crs_authid": layer.crs().authid(),
            "extent": {
                "xmin": ext.xMinimum(),
                "ymin": ext.yMinimum(),
                "xmax": ext.xMaximum(),
                "ymax": ext.yMaximum(),
            },
        }

    return {"status": "error", "message": f"Lệnh không được hỗ trợ: {command}"}


class QGISMCPBridge:
    """Máy chủ TCP không chặn (non-blocking) chạy an toàn bên trong Qt Event Loop của QGIS."""

    def __init__(self, host: str = BRIDGE_HOST, port: int = BRIDGE_PORT):
        self.host = host
        self.port = port
        self.server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.server_sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.server_sock.bind((self.host, self.port))
        self.server_sock.listen(5)
        self.server_sock.setblocking(False)

        self.timer = QTimer()
        self.timer.timeout.connect(self._poll)
        self.timer.start(100)
        print(f"[AEC QGIS Bridge] Đang lắng nghe tại {self.host}:{self.port}")

    def _poll(self) -> None:
        while True:
            try:
                client_sock, _ = self.server_sock.accept()
            except BlockingIOError:
                return
            except OSError:
                return
            self._process_client(client_sock)

    def _process_client(self, client_sock: socket.socket) -> None:
        try:
            client_sock.settimeout(2.0)
            chunks = []
            while True:
                data = client_sock.recv(65536)
                if not data:
                    break
                chunks.append(data)
                if b"\n" in data:
                    break
            raw = b"".join(chunks).decode("utf-8", errors="replace").strip()
            if not raw:
                return
            req = json.loads(raw.splitlines()[0])
            response = _handle_command(str(req.get("command", "")), req.get("params") or {})
        except Exception as exc:
            response = {"status": "error", "message": str(exc)}
        try:
            out = (json.dumps(response, ensure_ascii=False) + "\n").encode("utf-8")
            client_sock.sendall(out)
        finally:
            client_sock.close()

    def stop(self) -> None:
        self.timer.stop()
        self.server_sock.close()
        print("[AEC QGIS Bridge] Đã dừng máy chủ.")


if "_AEC_QGIS_BRIDGE" in globals() and globals()["_AEC_QGIS_BRIDGE"] is not None:
    try:
        globals()["_AEC_QGIS_BRIDGE"].stop()
    except Exception:
        pass

_AEC_QGIS_BRIDGE = QGISMCPBridge()
