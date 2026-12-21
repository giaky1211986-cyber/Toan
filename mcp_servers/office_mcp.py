"""Office MCP Server (FastMCP + Windows COM API qua pywin32).

Hỗ trợ Microsoft Office (Word, Excel, PowerPoint) đang mở và tự động fallback sang
WPS Office (KWPS.Application, KET.Application, KWPP.Application) nếu COM được bật.

Lưu ý kỹ thuật:
- Không dùng print() ra stdout để tránh làm hỏng luồng JSON-RPC (stdio).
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
    format="[office-mcp] %(levelname)s: %(message)s",
)
logger = logging.getLogger("office_mcp")

try:
    import pythoncom
    import win32com.client
    PYWIN32_AVAILABLE = True
except ImportError:
    pythoncom = None
    win32com = None
    PYWIN32_AVAILABLE = False

mcp = FastMCP(name="AEC-Office-MCP")

WORD_PROG_IDS = ("Word.Application", "KWPS.Application")
EXCEL_PROG_IDS = ("Excel.Application", "KET.Application")
PPT_PROG_IDS = ("PowerPoint.Application", "KWPP.Application")


@contextmanager
def _office_app(prog_ids: tuple[str, ...], display_name: str) -> Iterator[tuple[Any, str]]:
    """Khởi tạo COM apartment và bám vào tiến trình Office/WPS đang mở."""
    if not PYWIN32_AVAILABLE:
        raise RuntimeError(
            "Thiếu thư viện pywin32 hoặc môi trường hiện tại không phải Windows. "
            "Hãy chạy: pip install pywin32"
        )
    pythoncom.CoInitialize()
    try:
        last_err: Exception | None = None
        for prog_id in prog_ids:
            try:
                app = win32com.client.GetActiveObject(prog_id)
                yield app, prog_id
                return
            except Exception as exc:
                last_err = exc
        raise RuntimeError(
            f"Chưa phát hiện {display_name} đang mở qua COM ({', '.join(prog_ids)}). "
            f"Vui lòng mở sẵn ứng dụng và một tệp trước khi gọi công cụ. "
            f"(Lưu ý: một số bản WPS Office mới mặc định tắt COM automation.)"
        ) from last_err
    finally:
        pythoncom.CoUninitialize()


def _parse_excel_input(raw_value: str) -> Any:
    """Chuyển chuỗi đầu vào thành số khi an toàn, giữ nguyên mã số có số 0 đứng đầu và công thức."""
    if raw_value == "":
        return ""
    if raw_value.startswith("'"):
        return raw_value[1:]
    if raw_value.startswith("="):
        return raw_value
    stripped = raw_value.strip()
    if not stripped:
        return raw_value
    # Giữ nguyên số điện thoại / mã hồ sơ bắt đầu bằng 0 (vd: "0901234567", "001")
    if len(stripped) > 1 and stripped[0] == "0" and stripped[1].isdigit():
        return raw_value
    if stripped[0] in "+-" and len(stripped) > 2 and stripped[1] == "0" and stripped[2].isdigit():
        return raw_value
    try:
        if any(ch in stripped for ch in (".", "e", "E")):
            return float(stripped)
        return int(stripped)
    except ValueError:
        return raw_value


def _to_json(payload: dict[str, Any]) -> str:
    return json.dumps(payload, ensure_ascii=False, indent=2, default=str)


def _error_json(exc: Exception, context: str) -> str:
    logger.exception("Lỗi trong %s", context)
    return _to_json({"status": "error", "message": str(exc)})


def _get_excel_sheet(wb: Any, sheet_name: str = "") -> Any:
    clean = sheet_name.strip()
    if clean:
        try:
            return wb.Worksheets.Item(clean)
        except Exception as exc:
            raise RuntimeError(f"Không tìm thấy sheet '{clean}' trong workbook '{wb.Name}'.") from exc
    return wb.ActiveSheet


# =====================================================================
# 1. KIỂM TRA TRẠNG THÁI CHUNG
# =====================================================================


@mcp.tool()
def get_office_status() -> str:
    """Kiểm tra ứng dụng Microsoft Office / WPS nào đang mở (Word, Excel, PowerPoint) và tệp đang kích hoạt."""
    if not PYWIN32_AVAILABLE:
        return _to_json(
            {
                "status": "error",
                "message": "Thiếu thư viện pywin32 hoặc môi trường hiện tại không phải Windows.",
            }
        )
    status: dict[str, Any] = {}
    targets = (
        ("word", WORD_PROG_IDS, lambda a: getattr(a.ActiveDocument, "Name", None) if a.Documents.Count > 0 else None),
        ("excel", EXCEL_PROG_IDS, lambda a: getattr(a.ActiveWorkbook, "Name", None) if a.Workbooks.Count > 0 else None),
        ("powerpoint", PPT_PROG_IDS, lambda a: getattr(a.ActivePresentation, "Name", None) if a.Presentations.Count > 0 else None),
    )
    pythoncom.CoInitialize()
    try:
        for key, prog_ids, get_active_name in targets:
            found_info: dict[str, Any] = {"running": False, "prog_id": None, "active_file": None}
            for pid in prog_ids:
                try:
                    app = win32com.client.GetActiveObject(pid)
                    found_info["running"] = True
                    found_info["prog_id"] = pid
                    try:
                        found_info["active_file"] = str(get_active_name(app) or "") or None
                    except Exception:
                        found_info["active_file"] = None
                    break
                except Exception:
                    continue
            status[key] = found_info
        return _to_json({"status": "ok", "apps": status})
    finally:
        pythoncom.CoUninitialize()


# =====================================================================
# 2. MICROSOFT WORD / WPS WRITER
# =====================================================================


@mcp.tool()
def word_get_active_document() -> str:
    """Lấy thông tin tài liệu Word / WPS Writer đang mở (tên file, đường dẫn, số đoạn, số từ, trạng thái lưu)."""
    try:
        with _office_app(WORD_PROG_IDS, "Microsoft Word / WPS Writer") as (app, prog_id):
            if int(app.Documents.Count) == 0:
                raise RuntimeError("Word đang mở nhưng chưa có tài liệu nào được kích hoạt.")
            doc = app.ActiveDocument
            content_text = str(doc.Content.Text or "")
            return _to_json(
                {
                    "status": "ok",
                    "prog_id": prog_id,
                    "name": str(doc.Name),
                    "full_name": str(getattr(doc, "FullName", "")),
                    "saved": bool(getattr(doc, "Saved", False)),
                    "paragraph_count": int(doc.Paragraphs.Count),
                    "word_count": int(doc.Words.Count),
                    "char_count": len(content_text),
                    "preview": content_text[:400],
                }
            )
    except Exception as exc:
        return _error_json(exc, "word_get_active_document")


@mcp.tool()
def word_read_text(max_chars: int = 8000) -> str:
    """Đọc nội dung văn bản của tài liệu Word đang mở (giới hạn mặc định 8000 ký tự để tránh quá tải ngữ cảnh)."""
    try:
        limit = max(100, min(100000, int(max_chars)))
        with _office_app(WORD_PROG_IDS, "Microsoft Word / WPS Writer") as (app, _):
            if int(app.Documents.Count) == 0:
                raise RuntimeError("Word đang mở nhưng chưa có tài liệu nào được kích hoạt.")
            doc = app.ActiveDocument
            raw = str(doc.Content.Text or "")
            normalized = raw.replace("\r\n", "\n").replace("\r", "\n")
            return _to_json(
                {
                    "status": "ok",
                    "name": str(doc.Name),
                    "total_chars": len(normalized),
                    "truncated": len(normalized) > limit,
                    "text": normalized[:limit],
                }
            )
    except Exception as exc:
        return _error_json(exc, "word_read_text")


@mcp.tool()
def word_append_text(text: str, add_paragraph: bool = True, bold: bool = False) -> str:
    """Chèn thêm nội dung vào cuối tài liệu Word đang mở."""
    try:
        with _office_app(WORD_PROG_IDS, "Microsoft Word / WPS Writer") as (app, _):
            if int(app.Documents.Count) == 0:
                raise RuntimeError("Word đang mở nhưng chưa có tài liệu nào được kích hoạt.")
            doc = app.ActiveDocument
            rng = doc.Content
            rng.Collapse(0)  # wdCollapseEnd = 0
            if add_paragraph and len(str(doc.Content.Text or "").strip()) > 0:
                rng.InsertParagraphAfter()
                rng.Collapse(0)
            rng.InsertAfter(text)
            rng.Font.Bold = -1 if bold else 0  # VBA True = -1, False = 0
            return _to_json(
                {
                    "status": "ok",
                    "name": str(doc.Name),
                    "appended_chars": len(text),
                    "add_paragraph": bool(add_paragraph),
                    "bold": bool(bold),
                }
            )
    except Exception as exc:
        return _error_json(exc, "word_append_text")


@mcp.tool()
def word_find_replace(
    find_text: str,
    replace_text: str,
    match_case: bool = False,
    replace_all: bool = True,
) -> str:
    """Tìm và thay thế chuỗi văn bản trong toàn bộ tài liệu Word đang mở."""
    try:
        if not find_text:
            raise ValueError("Tham số find_text không được để trống.")
        with _office_app(WORD_PROG_IDS, "Microsoft Word / WPS Writer") as (app, _):
            if int(app.Documents.Count) == 0:
                raise RuntimeError("Word đang mở nhưng chưa có tài liệu nào được kích hoạt.")
            doc = app.ActiveDocument
            find_obj = doc.Content.Find
            find_obj.ClearFormatting()
            find_obj.Replacement.ClearFormatting()
            replace_mode = 2 if replace_all else 1  # wdReplaceAll=2, wdReplaceOne=1
            # Dùng đối số theo vị trí để tương thích cả late-binding MS Word lẫn WPS Writer
            executed = bool(
                find_obj.Execute(
                    find_text,
                    bool(match_case),
                    False,
                    False,
                    False,
                    False,
                    True,
                    1,  # wdFindContinue = 1
                    False,
                    replace_text,
                    replace_mode,
                )
            )
            return _to_json(
                {
                    "status": "ok",
                    "name": str(doc.Name),
                    "find_text": find_text,
                    "replace_text": replace_text,
                    "replace_all": bool(replace_all),
                    "replaced": executed,
                }
            )
    except Exception as exc:
        return _error_json(exc, "word_find_replace")


@mcp.tool()
def word_save_document() -> str:
    """Lưu tài liệu Word đang mở (chỉ áp dụng cho tệp đã có đường dẫn trên ổ đĩa)."""
    try:
        with _office_app(WORD_PROG_IDS, "Microsoft Word / WPS Writer") as (app, _):
            if int(app.Documents.Count) == 0:
                raise RuntimeError("Word đang mở nhưng chưa có tài liệu nào được kích hoạt.")
            doc = app.ActiveDocument
            if not str(getattr(doc, "Path", "")).strip():
                return _to_json(
                    {
                        "status": "needs_save_as",
                        "message": "Tài liệu chưa từng được lưu. Hãy nhấn Ctrl+S trong Word để chọn nơi lưu trước.",
                    }
                )
            doc.Save()
            return _to_json({"status": "ok", "full_name": str(doc.FullName), "saved": True})
    except Exception as exc:
        return _error_json(exc, "word_save_document")


# =====================================================================
# 3. MICROSOFT EXCEL / WPS SPREADSHEETS
# =====================================================================


@mcp.tool()
def excel_get_active_workbook() -> str:
    """Lấy thông tin file Excel / WPS Spreadsheets đang mở (tên file, đường dẫn, danh sách sheet, sheet hiện hành)."""
    try:
        with _office_app(EXCEL_PROG_IDS, "Microsoft Excel / WPS Spreadsheets") as (app, prog_id):
            if int(app.Workbooks.Count) == 0:
                raise RuntimeError("Excel đang mở nhưng chưa có workbook nào được kích hoạt.")
            wb = app.ActiveWorkbook
            sheets = [
                str(wb.Worksheets.Item(idx).Name)
                for idx in range(1, int(wb.Worksheets.Count) + 1)
            ]
            return _to_json(
                {
                    "status": "ok",
                    "prog_id": prog_id,
                    "name": str(wb.Name),
                    "full_name": str(getattr(wb, "FullName", "")),
                    "active_sheet": str(wb.ActiveSheet.Name),
                    "sheet_count": len(sheets),
                    "sheets": sheets,
                    "saved": bool(getattr(wb, "Saved", False)),
                }
            )
    except Exception as exc:
        return _error_json(exc, "excel_get_active_workbook")


@mcp.tool()
def excel_read_range(cell_range: str = "A1:H20", sheet_name: str = "") -> str:
    """Đọc giá trị một vùng ô Excel (vd: 'A1:F30'). Để trống sheet_name để đọc sheet hiện hành."""
    try:
        with _office_app(EXCEL_PROG_IDS, "Microsoft Excel / WPS Spreadsheets") as (app, _):
            if int(app.Workbooks.Count) == 0:
                raise RuntimeError("Excel đang mở nhưng chưa có workbook nào được kích hoạt.")
            wb = app.ActiveWorkbook
            ws = _get_excel_sheet(wb, sheet_name)
            rng = ws.Range(cell_range)
            raw_val = rng.Value
            if isinstance(raw_val, tuple):
                rows = [list(r) if isinstance(r, tuple) else [r] for r in raw_val]
            else:
                rows = [[raw_val]]
            return _to_json(
                {
                    "status": "ok",
                    "workbook": str(wb.Name),
                    "sheet": str(ws.Name),
                    "range": str(cell_range),
                    "row_count": len(rows),
                    "col_count": len(rows[0]) if rows else 0,
                    "values": rows,
                }
            )
    except Exception as exc:
        return _error_json(exc, "excel_read_range")


@mcp.tool()
def excel_write_cell(cell: str, value: str, sheet_name: str = "") -> str:
    """Ghi giá trị hoặc công thức vào một ô Excel (vd: cell='C5', value='=SUM(C2:C4)').

    Chuỗi bắt đầu bằng '=' được ghi như công thức Excel. Số nguyên/thực được tự chuyển kiểu.
    Để ép giữ dạng văn bản (vd mã số '001'), thêm dấu nháy đơn ở đầu: \"'001\".
    """
    try:
        with _office_app(EXCEL_PROG_IDS, "Microsoft Excel / WPS Spreadsheets") as (app, _):
            if int(app.Workbooks.Count) == 0:
                raise RuntimeError("Excel đang mở nhưng chưa có workbook nào được kích hoạt.")
            wb = app.ActiveWorkbook
            ws = _get_excel_sheet(wb, sheet_name)
            target = ws.Range(cell)
            parsed = _parse_excel_input(str(value))
            if isinstance(parsed, str) and parsed.startswith("="):
                target.Formula = parsed
                mode = "formula"
            else:
                if isinstance(value, str) and value.startswith("'"):
                    target.NumberFormat = "@"
                target.Value = parsed
                mode = "value"
            return _to_json(
                {
                    "status": "ok",
                    "workbook": str(wb.Name),
                    "sheet": str(ws.Name),
                    "cell": str(cell),
                    "mode": mode,
                    "written": parsed,
                    "evaluated_value": target.Value,
                }
            )
    except Exception as exc:
        return _error_json(exc, "excel_write_cell")


@mcp.tool()
def excel_write_range(start_cell: str, rows_json: str, sheet_name: str = "") -> str:
    """Ghi một bảng dữ liệu 2D (giá trị hoặc công thức) bắt đầu từ start_cell.

    rows_json phải là chuỗi JSON mảng 2 chiều, ví dụ:
    '[[\"STT\", \"Hạng mục\", \"Thành tiền\"], [1, \"Đào đất\", \"=10*25000\"]]'
    """
    try:
        rows = json.loads(rows_json)
        if not isinstance(rows, list) or not rows or not all(isinstance(r, list) for r in rows):
            raise ValueError("rows_json phải là mảng JSON 2 chiều không rỗng, ví dụ [[\"A\", \"B\"], [1, 2]].")
        max_cols = max(len(r) for r in rows)
        if max_cols == 0:
            raise ValueError("Các hàng trong rows_json không được rỗng.")

        with _office_app(EXCEL_PROG_IDS, "Microsoft Excel / WPS Spreadsheets") as (app, _):
            if int(app.Workbooks.Count) == 0:
                raise RuntimeError("Excel đang mở nhưng chưa có workbook nào được kích hoạt.")
            wb = app.ActiveWorkbook
            ws = _get_excel_sheet(wb, sheet_name)
            origin = ws.Range(start_cell)
            base_row = int(origin.Row)
            base_col = int(origin.Column)
            for r_offset, row_data in enumerate(rows):
                for c_offset, item in enumerate(row_data):
                    target = ws.Cells(base_row + r_offset, base_col + c_offset)
                    if isinstance(item, str):
                        parsed = _parse_excel_input(item)
                        if isinstance(parsed, str) and parsed.startswith("="):
                            target.Formula = parsed
                        else:
                            if item.startswith("'"):
                                target.NumberFormat = "@"
                            target.Value = parsed
                    else:
                        target.Value = item
            return _to_json(
                {
                    "status": "ok",
                    "workbook": str(wb.Name),
                    "sheet": str(ws.Name),
                    "start_cell": str(start_cell),
                    "rows_written": len(rows),
                    "cols_written": max_cols,
                }
            )
    except Exception as exc:
        return _error_json(exc, "excel_write_range")


@mcp.tool()
def excel_save_workbook() -> str:
    """Lưu file Excel đang mở (chỉ áp dụng cho workbook đã có đường dẫn trên ổ đĩa)."""
    try:
        with _office_app(EXCEL_PROG_IDS, "Microsoft Excel / WPS Spreadsheets") as (app, _):
            if int(app.Workbooks.Count) == 0:
                raise RuntimeError("Excel đang mở nhưng chưa có workbook nào được kích hoạt.")
            wb = app.ActiveWorkbook
            if not str(getattr(wb, "Path", "")).strip():
                return _to_json(
                    {
                        "status": "needs_save_as",
                        "message": "Workbook chưa từng được lưu. Hãy nhấn Ctrl+S trong Excel để chọn nơi lưu trước.",
                    }
                )
            wb.Save()
            return _to_json({"status": "ok", "full_name": str(wb.FullName), "saved": True})
    except Exception as exc:
        return _error_json(exc, "excel_save_workbook")


# =====================================================================
# 4. MICROSOFT POWERPOINT / WPS PRESENTATION
# =====================================================================


@mcp.tool()
def ppt_get_active_presentation() -> str:
    """Lấy thông tin bài thuyết trình PowerPoint / WPS Presentation đang mở (tên file, số slide, kích thước)."""
    try:
        with _office_app(PPT_PROG_IDS, "Microsoft PowerPoint / WPS Presentation") as (app, prog_id):
            if int(app.Presentations.Count) == 0:
                raise RuntimeError("PowerPoint đang mở nhưng chưa có bài thuyết trình nào được kích hoạt.")
            pres = app.ActivePresentation
            page_setup = pres.PageSetup
            return _to_json(
                {
                    "status": "ok",
                    "prog_id": prog_id,
                    "name": str(pres.Name),
                    "full_name": str(getattr(pres, "FullName", "")),
                    "slide_count": int(pres.Slides.Count),
                    "slide_width_pt": round(float(page_setup.SlideWidth), 2),
                    "slide_height_pt": round(float(page_setup.SlideHeight), 2),
                    "saved": bool(getattr(pres, "Saved", False)),
                }
            )
    except Exception as exc:
        return _error_json(exc, "ppt_get_active_presentation")


@mcp.tool()
def ppt_add_slide(title: str = "", body: str = "", layout_index: int = 2) -> str:
    """Thêm một slide mới vào cuối bài thuyết trình PowerPoint đang mở và điền tiêu đề / nội dung.

    layout_index phổ biến: 1 (Title Slide), 2 (Title and Content), 12 (Blank).
    """
    try:
        with _office_app(PPT_PROG_IDS, "Microsoft PowerPoint / WPS Presentation") as (app, _):
            if int(app.Presentations.Count) == 0:
                raise RuntimeError("PowerPoint đang mở nhưng chưa có bài thuyết trình nào được kích hoạt.")
            pres = app.ActivePresentation
            new_index = int(pres.Slides.Count) + 1
            slide = pres.Slides.Add(new_index, int(layout_index))

            title_written = False
            body_written = False
            if title:
                try:
                    if getattr(slide.Shapes, "HasTitle", False):
                        slide.Shapes.Title.TextFrame.TextRange.Text = title
                        title_written = True
                except Exception:
                    pass
                if not title_written:
                    tb = slide.Shapes.AddTextbox(1, 48, 36, 624, 56)  # msoTextOrientationHorizontal = 1
                    tb.TextFrame.TextRange.Text = title
                    title_written = True

            if body:
                try:
                    if int(slide.Shapes.Placeholders.Count) >= 2:
                        slide.Shapes.Placeholders(2).TextFrame.TextRange.Text = body
                        body_written = True
                except Exception:
                    pass
                if not body_written:
                    tb = slide.Shapes.AddTextbox(1, 48, 112, 624, 340)
                    tb.TextFrame.TextRange.Text = body
                    body_written = True

            return _to_json(
                {
                    "status": "ok",
                    "presentation": str(pres.Name),
                    "slide_index": new_index,
                    "layout_index": int(layout_index),
                    "title_written": title_written,
                    "body_written": body_written,
                }
            )
    except Exception as exc:
        return _error_json(exc, "ppt_add_slide")


@mcp.tool()
def ppt_save_presentation() -> str:
    """Lưu bài thuyết trình PowerPoint đang mở (chỉ áp dụng cho file đã lưu trên ổ đĩa)."""
    try:
        with _office_app(PPT_PROG_IDS, "Microsoft PowerPoint / WPS Presentation") as (app, _):
            if int(app.Presentations.Count) == 0:
                raise RuntimeError("PowerPoint đang mở nhưng chưa có bài thuyết trình nào được kích hoạt.")
            pres = app.ActivePresentation
            if not str(getattr(pres, "Path", "")).strip():
                return _to_json(
                    {
                        "status": "needs_save_as",
                        "message": "Bài thuyết trình chưa từng được lưu. Hãy nhấn Ctrl+S trong PowerPoint để chọn nơi lưu trước.",
                    }
                )
            pres.Save()
            return _to_json({"status": "ok", "full_name": str(pres.FullName), "saved": True})
    except Exception as exc:
        return _error_json(exc, "ppt_save_presentation")


if __name__ == "__main__":
    mcp.run()
