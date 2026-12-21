"""AutoCAD MCP Server (FastMCP + Windows COM API qua pywin32).

Lưu ý kỹ thuật:
- Không ghi dữ liệu tùy tiện ra stdout để tránh làm hỏng luồng JSON-RPC (stdio).
- Luôn ghi log ra sys.stderr.
"""

from __future__ import annotations

import json
import logging
import sys
from contextlib import contextmanager
from typing import Any, Iterator

from fastmcp import FastMCP

logging.basicConfig(
    level=logging.INFO,
    stream=sys.stderr,
    format="[autocad-mcp] %(levelname)s: %(message)s",
)
logger = logging.getLogger("autocad_mcp")

try:
    import pythoncom
    import win32com.client
    PYWIN32_AVAILABLE = True
except ImportError:
    pythoncom = None
    win32com = None
    PYWIN32_AVAILABLE = False

mcp = FastMCP(name="AEC-AutoCAD-MCP")


@contextmanager
def _autocad_document() -> Iterator[tuple[Any, Any]]:
    """Khởi tạo COM apartment và lấy (acad_app, active_document) của AutoCAD đang mở."""
    if not PYWIN32_AVAILABLE:
        raise RuntimeError(
            "Thiếu thư viện pywin32 hoặc môi trường hiện tại không phải Windows. "
            "Hãy chạy: pip install pywin32"
        )
    pythoncom.CoInitialize()
    try:
        try:
            acad = win32com.client.GetActiveObject("AutoCAD.Application")
        except Exception as exc:
            raise RuntimeError(
                "Chưa phát hiện AutoCAD đang mở. Vui lòng mở AutoCAD và mở một bản vẽ (.dwg) trước."
            ) from exc

        try:
            doc = acad.ActiveDocument
        except Exception as exc:
            raise RuntimeError(
                "AutoCAD đang mở nhưng chưa có bản vẽ (.dwg) nào được kích hoạt."
            ) from exc

        if doc is None:
            raise RuntimeError("Không thể truy cập ActiveDocument trong AutoCAD.")
        yield acad, doc
    finally:
        pythoncom.CoUninitialize()


def _com_point(x: float, y: float, z: float = 0.0):
    """Đóng gói tọa độ 3D thành VARIANT double array cho AutoCAD COM API."""
    return win32com.client.VARIANT(
        pythoncom.VT_ARRAY | pythoncom.VT_R8,
        [float(x), float(y), float(z)],
    )


@mcp.tool()
def get_active_drawing() -> str:
    """Lấy thông tin tổng quan của bản vẽ AutoCAD đang mở (tên file, đường dẫn, layer hiện hành, số đối tượng)."""
    try:
        with _autocad_document() as (acad, doc):
            info = {
                "status": "ok",
                "autocad_version": str(getattr(acad, "Version", "")),
                "name": str(doc.Name),
                "full_name": str(getattr(doc, "FullName", "")),
                "active_layer": str(doc.ActiveLayer.Name),
                "modelspace_object_count": int(doc.ModelSpace.Count),
                "layer_count": int(doc.Layers.Count),
                "saved": bool(getattr(doc, "Saved", False)),
                "insunits": int(doc.GetVariable("INSUNITS")),
            }
            return json.dumps(info, ensure_ascii=False, indent=2)
    except Exception as exc:
        logger.exception("Lỗi trong get_active_drawing")
        return json.dumps({"status": "error", "message": str(exc)}, ensure_ascii=False)


@mcp.tool()
def list_layers() -> str:
    """Liệt kê toàn bộ danh sách layer trong bản vẽ AutoCAD hiện hành kèm thuộc tính màu sắc và trạng thái."""
    try:
        with _autocad_document() as (_, doc):
            active_name = str(doc.ActiveLayer.Name)
            layers: list[dict[str, Any]] = []
            for idx in range(doc.Layers.Count):
                layer = doc.Layers.Item(idx)
                name = str(layer.Name)
                layers.append(
                    {
                        "name": name,
                        "color_index": int(layer.Color),
                        "is_on": bool(layer.LayerOn),
                        "is_frozen": bool(layer.Freeze),
                        "is_locked": bool(layer.Lock),
                        "is_current": name == active_name,
                    }
                )
            return json.dumps(
                {"status": "ok", "count": len(layers), "layers": layers},
                ensure_ascii=False,
                indent=2,
            )
    except Exception as exc:
        logger.exception("Lỗi trong list_layers")
        return json.dumps({"status": "error", "message": str(exc)}, ensure_ascii=False)


@mcp.tool()
def draw_line(
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    z1: float = 0.0,
    z2: float = 0.0,
    layer: str = "",
) -> str:
    """Vẽ một đoạn thẳng trong ModelSpace từ (x1, y1, z1) đến (x2, y2, z2).

    Đơn vị theo bản vẽ AutoCAD hiện hành (thường là mm). Nếu truyền tên layer chưa tồn tại,
    công cụ sẽ tự động tạo mới layer đó và gán cho đoạn thẳng vừa vẽ.
    """
    try:
        with _autocad_document() as (_, doc):
            start_pt = _com_point(x1, y1, z1)
            end_pt = _com_point(x2, y2, z2)
            line_obj = doc.ModelSpace.AddLine(start_pt, end_pt)

            assigned_layer = str(line_obj.Layer)
            clean_layer = layer.strip()
            if clean_layer:
                try:
                    doc.Layers.Item(clean_layer)
                except Exception:
                    doc.Layers.Add(clean_layer)
                line_obj.Layer = clean_layer
                assigned_layer = clean_layer

            doc.Regen(1)  # acAllViewports = 1
            return json.dumps(
                {
                    "status": "ok",
                    "handle": str(line_obj.Handle),
                    "start": [x1, y1, z1],
                    "end": [x2, y2, z2],
                    "layer": assigned_layer,
                    "length": round(float(line_obj.Length), 4),
                },
                ensure_ascii=False,
                indent=2,
            )
    except Exception as exc:
        logger.exception("Lỗi trong draw_line")
        return json.dumps({"status": "error", "message": str(exc)}, ensure_ascii=False)


if __name__ == "__main__":
    mcp.run()
