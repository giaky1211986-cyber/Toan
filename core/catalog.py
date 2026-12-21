"""Danh mục phần mềm AI Client, nhóm phần mềm AEC, MCP Server và Prompt mẫu."""

from __future__ import annotations

from dataclasses import dataclass, field


APP_NAME = "AEC MCP 1-Click Installer"
APP_VERSION = "1.1.0"


@dataclass(frozen=True)
class AIClientSpec:
    """Thông số nhận diện, cài đặt và đường dẫn cấu hình cho một AI Client."""

    id: str
    name: str
    short_desc: str
    winget_id: str | None
    vscode_extension_id: str | None
    registry_keywords: tuple[str, ...]
    program_hints: tuple[str, ...]
    config_mode: str  # "json_merge" | "export_only"
    config_rel_path: str  # Dùng %APPDATA% hoặc %USERPROFILE%
    fallback_config_rel_path: str | None = None
    setup_note: str = ""


@dataclass(frozen=True)
class AECGroupSpec:
    """Nhóm phần mềm chuyên ngành AEC kèm gợi ý mã nguồn mở thay thế."""

    id: str
    title: str
    accent_color: str
    proprietary_label: str
    proprietary_keywords: tuple[str, ...]
    proprietary_folder_patterns: tuple[str, ...]
    oss_name: str
    oss_button_label: str
    oss_winget_id: str
    oss_keywords: tuple[str, ...]
    oss_folder_patterns: tuple[str, ...]
    oss_description: str
    extra_note: str = ""


@dataclass(frozen=True)
class MCPServerSpec:
    """Thông tin một MCP Server đóng gói sẵn trong dự án."""

    id: str
    config_key: str
    name: str
    description: str
    entry_script: str
    helper_scripts: tuple[str, ...] = field(default_factory=tuple)
    requires_pywin32: bool = False
    linked_group_id: str = ""
    setup_note: str = ""


@dataclass(frozen=True)
class SamplePrompt:
    """Bộ câu lệnh mẫu tiếng Việt để kiểm thử nhanh sau khi cấu hình."""

    title: str
    target_mcp: str
    prompt_text: str


AI_CLIENTS: tuple[AIClientSpec, ...] = (
    AIClientSpec(
        id="claude_desktop",
        name="Claude Desktop",
        short_desc="Ứng dụng desktop của Anthropic, hỗ trợ MCP trực tiếp qua file JSON.",
        winget_id="Anthropic.Claude",
        vscode_extension_id=None,
        registry_keywords=("claude",),
        program_hints=(r"%LOCALAPPDATA%\Programs\Claude\Claude.exe", r"%LOCALAPPDATA%\AnthropicClaude\claude.exe"),
        config_mode="json_merge",
        config_rel_path=r"%APPDATA%\Claude\claude_desktop_config.json",
        setup_note="Khởi động lại hoàn toàn Claude Desktop (thoát cả dưới khay hệ thống) sau khi cấu hình.",
    ),
    AIClientSpec(
        id="cursor",
        name="Cursor IDE",
        short_desc="Trình soạn thảo AI hỗ trợ MCP toàn cục tại ~/.cursor/mcp.json.",
        winget_id="Anysphere.Cursor",
        vscode_extension_id=None,
        registry_keywords=("cursor",),
        program_hints=(r"%LOCALAPPDATA%\Programs\cursor\Cursor.exe",),
        config_mode="json_merge",
        config_rel_path=r"%USERPROFILE%\.cursor\mcp.json",
        setup_note="Mở Cursor → Settings → Tools & MCP để kiểm tra trạng thái kết nối màu xanh.",
    ),
    AIClientSpec(
        id="windsurf",
        name="Windsurf (Devin Desktop)",
        short_desc="IDE AI tích hợp Cascade hỗ trợ MCP qua file mcp_config.json.",
        winget_id="Codeium.Windsurf",
        vscode_extension_id=None,
        registry_keywords=("windsurf", "devin desktop"),
        program_hints=(r"%LOCALAPPDATA%\Programs\Windsurf\Windsurf.exe",),
        config_mode="json_merge",
        config_rel_path=r"%USERPROFILE%\.codeium\windsurf\mcp_config.json",
        fallback_config_rel_path=r"%APPDATA%\devin\mcp_config.json",
        setup_note="Bản Windsurf/Devin Desktop mới ưu tiên %APPDATA%\\devin\\mcp_config.json nếu thư mục này tồn tại.",
    ),
    AIClientSpec(
        id="cline",
        name="Cline (VS Code)",
        short_desc="Tiện ích mở rộng AI coding agent trên VS Code có hỗ trợ MCP đầy đủ.",
        winget_id="Microsoft.VisualStudioCode",
        vscode_extension_id="saoudrizwan.claude-dev",
        registry_keywords=("visual studio code",),
        program_hints=(r"%LOCALAPPDATA%\Programs\Microsoft VS Code\Code.exe",),
        config_mode="json_merge",
        config_rel_path=r"%APPDATA%\Code\User\globalStorage\saoudrizwan.claude-dev\settings\cline_mcp_settings.json",
        setup_note="Cần cài VS Code và extension saoudrizwan.claude-dev. Mở panel Cline → MCP Servers để kiểm tra.",
    ),
    AIClientSpec(
        id="cherry_studio",
        name="Cherry Studio",
        short_desc="Ứng dụng chat đa mô hình LLM (OpenAI, Claude, DeepSeek, Gemini...).",
        winget_id="kangfenmao.CherryStudio",
        vscode_extension_id=None,
        registry_keywords=("cherry studio",),
        program_hints=(r"%LOCALAPPDATA%\Programs\cherry-studio\Cherry Studio.exe",),
        config_mode="export_only",
        config_rel_path=r"%USERPROFILE%\.aec-mcp\cherry_studio_mcp_import.json",
        setup_note="Cherry Studio nhập MCP qua giao diện: Cài đặt → MCP Servers → + Thêm → Nhập từ JSON (chọn file đã xuất).",
    ),
    AIClientSpec(
        id="continue",
        name="Continue (VS Code)",
        short_desc="Trợ lý AI mã nguồn mở trên VS Code, đọc cấu hình tại ~/.continue/mcpServers/.",
        winget_id="Microsoft.VisualStudioCode",
        vscode_extension_id="Continue.continue",
        registry_keywords=("visual studio code",),
        program_hints=(r"%LOCALAPPDATA%\Programs\Microsoft VS Code\Code.exe",),
        config_mode="json_merge",
        config_rel_path=r"%USERPROFILE%\.continue\mcpServers\aec_mcp.json",
        setup_note="Cần cài VS Code và extension Continue.continue. Continue hỗ trợ MCP ở chế độ Agent mode.",
    ),
)


AEC_GROUPS: tuple[AECGroupSpec, ...] = (
    AECGroupSpec(
        id="cad_2d_3d",
        title="CAD 2D / 3D",
        accent_color="#2563EB",
        proprietary_label="AutoCAD / AutoCAD LT",
        proprietary_keywords=("autocad",),
        proprietary_folder_patterns=(r"Autodesk\AutoCAD*",),
        oss_name="FreeCAD",
        oss_button_label="Cài FreeCAD",
        oss_winget_id="FreeCAD.FreeCAD",
        oss_keywords=("freecad",),
        oss_folder_patterns=(r"FreeCAD*",),
        oss_description="Phần mềm CAD tham số 2D/3D mã nguồn mở, miễn phí, hỗ trợ xuất/nhập DXF và IFC.",
        extra_note="Để kết nối AI trực tiếp với AutoCAD đang mở, hãy chọn AutoCAD MCP ở Bước 3.",
    ),
    AECGroupSpec(
        id="bim_3d",
        title="BIM 3D",
        accent_color="#0D9488",
        proprietary_label="Autodesk Revit (2021–2027)",
        proprietary_keywords=(
            "autodesk revit",
            "revit 2021",
            "revit 2022",
            "revit 2023",
            "revit 2024",
            "revit 2025",
            "revit 2026",
            "revit 2027",
        ),
        proprietary_folder_patterns=(r"Autodesk\Revit 202*",),
        oss_name="Blender + Bonsai",
        oss_button_label="Cài Blender",
        oss_winget_id="BlenderFoundation.Blender",
        oss_keywords=("blender",),
        oss_folder_patterns=(r"Blender Foundation\Blender*",),
        oss_description="Cài đặt Blender qua winget để dựng mô hình 3D và làm nền tảng cho tiện ích BIM mã nguồn mở Bonsai (IFC).",
        extra_note="Sau khi cài Blender xong, mở Edit → Preferences → Get Extensions và tìm 'Bonsai' để kích hoạt BIM IFC.",
    ),
    AECGroupSpec(
        id="modeling_3d",
        title="Dựng khối 3D",
        accent_color="#059669",
        proprietary_label="SketchUp Desktop",
        proprietary_keywords=("sketchup",),
        proprietary_folder_patterns=(r"SketchUp\SketchUp*", r"Trimble\SketchUp*"),
        oss_name="Sweet Home 3D",
        oss_button_label="Cài Sweet Home 3D",
        oss_winget_id="eTeks.SweetHome3D",
        oss_keywords=("sweet home 3d",),
        oss_folder_patterns=(r"Sweet Home 3D*",),
        oss_description="Giải pháp mã nguồn mở nhẹ để dựng nhanh mặt bằng kiến trúc, bố trí nội thất và xem phối cảnh 3D.",
        extra_note="Với khối hình học phức tạp hơn, bạn cũng có thể dùng Blender hoặc FreeCAD ở hai nhóm trên.",
    ),
    AECGroupSpec(
        id="infra_gis",
        title="Hạ tầng / GIS",
        accent_color="#D97706",
        proprietary_label="Civil 3D / Navisworks",
        proprietary_keywords=("civil 3d", "navisworks"),
        proprietary_folder_patterns=(r"Autodesk\Civil 3D*", r"Autodesk\AutoCAD Civil 3D*", r"Autodesk\Navisworks*"),
        oss_name="QGIS LTR",
        oss_button_label="Cài QGIS LTR",
        oss_winget_id="OSGeo.QGIS_LTR",
        oss_keywords=("qgis",),
        oss_folder_patterns=(r"QGIS*",),
        oss_description="Hệ thống GIS mã nguồn mở bản ổn định dài hạn (LTR), xử lý bản đồ, mô hình DEM và hệ tọa độ VN-2000.",
        extra_note="Hỗ trợ kết nối AI trực tiếp thông qua QGIS MCP và file cầu nối qgis_bridge_plugin.py.",
    ),
    AECGroupSpec(
        id="schedule",
        title="Tiến độ (Schedule)",
        accent_color="#4F46E5",
        proprietary_label="Microsoft Project",
        proprietary_keywords=("microsoft project", "project professional", "project standard"),
        proprietary_folder_patterns=(r"Microsoft Office\root\Office*\WINPROJ.EXE",),
        oss_name="GanttProject",
        oss_button_label="Cài GanttProject",
        oss_winget_id="GanttProject.GanttProject",
        oss_keywords=("ganttproject",),
        oss_folder_patterns=(r"GanttProject*",),
        oss_description="Quản lý tiến độ Gantt, PERT, phân bổ nhân lực và xuất/nhập định dạng tương thích MS Project miễn phí.",
        extra_note="Giải pháp thay thế khác trên winget: ProjectLibre.ProjectLibre.",
    ),
)


MCP_SERVERS: tuple[MCPServerSpec, ...] = (
    MCPServerSpec(
        id="autocad",
        config_key="aec-autocad",
        name="AutoCAD MCP Server (COM API)",
        description="Đọc thông tin bản vẽ đang mở, liệt kê layer và vẽ đoạn thẳng trực tiếp trong AutoCAD.",
        entry_script="autocad_mcp.py",
        requires_pywin32=True,
        linked_group_id="cad_2d_3d",
        setup_note="Yêu cầu mở sẵn AutoCAD và một file bản vẽ (.dwg) trước khi gọi công cụ từ AI.",
    ),
    MCPServerSpec(
        id="qgis",
        config_key="aec-qgis",
        name="QGIS MCP Server (Local Socket)",
        description="Đọc danh sách layer, phạm vi (extent) và thông tin hệ tọa độ (bao gồm nhận diện VN-2000) từ QGIS.",
        entry_script="qgis_mcp.py",
        helper_scripts=("qgis_bridge_plugin.py",),
        requires_pywin32=False,
        linked_group_id="infra_gis",
        setup_note="Chạy file qgis_bridge_plugin.py trong QGIS Python Console để mở cổng 127.0.0.1:9876.",
    ),
)


SAMPLE_PROMPTS: tuple[SamplePrompt, ...] = (
    SamplePrompt(
        title="Kiểm tra bản vẽ AutoCAD đang mở",
        target_mcp="AutoCAD MCP",
        prompt_text="Hãy gọi công cụ get_active_drawing của AutoCAD MCP để cho tôi biết tên bản vẽ đang mở, đường dẫn lưu file, số lượng đối tượng trong ModelSpace và layer hiện hành.",
    ),
    SamplePrompt(
        title="Liệt kê toàn bộ Layer trong AutoCAD",
        target_mcp="AutoCAD MCP",
        prompt_text="Dùng công cụ list_layers của AutoCAD MCP để lấy danh sách tất cả các layer hiện có, sau đó trình bày dạng bảng gồm: Tên layer, Màu sắc, Trạng thái Bật/Tắt, Khóa/Đóng băng.",
    ),
    SamplePrompt(
        title="Vẽ khung chữ nhật kích thước 5000 x 3000 mm",
        target_mcp="AutoCAD MCP",
        prompt_text="Hãy dùng công cụ draw_line của AutoCAD MCP để vẽ một hình chữ nhật kích thước 5000 x 3000 trên layer 'AEC_AI_DEMO' bắt đầu từ tọa độ (0, 0).",
    ),
    SamplePrompt(
        title="Kiểm tra hệ tọa độ dự án QGIS (VN-2000)",
        target_mcp="QGIS MCP",
        prompt_text="Gọi công cụ get_project_crs_info của QGIS MCP để kiểm tra xem dự án QGIS đang mở dùng hệ tọa độ nào, có phải hệ tọa độ VN-2000 hay không và hiển thị thông tin EPSG/Proj4.",
    ),
    SamplePrompt(
        title="Thống kê Layer & Phạm vi bản đồ trong QGIS",
        target_mcp="QGIS MCP",
        prompt_text="Dùng công cụ list_layers của QGIS MCP để liệt kê các lớp bản đồ đang có trong dự án, sau đó gọi get_layer_extent cho lớp đầu tiên để báo cáo phạm vi tọa độ xmin/ymin/xmax/ymax.",
    ),
)
