"""Danh mục thông tin hỗ trợ, 10 AI Client, nhóm phần mềm AEC/Office, MCP Server và Prompt mẫu."""

from __future__ import annotations

from dataclasses import dataclass, field


APP_NAME = "Cài đặt 1 Click AI MCP"
APP_SHORT_NAME = "AEC MCP 1-Click Installer"
APP_VERSION = "1.3.0"
APP_RELEASE_DATE = "21/12/2026"

SUPPORT_NAME = "LÊ NGUYỄN KHÁNH TOÀN"
SUPPORT_ZALO = "0902822878"
SUPPORT_ZALO_URL = "https://zalo.me/0902822878"
SUPPORT_GITHUB_URL = "https://github.com/giaky1211986-cyber/Toan"
SUPPORT_RELEASES_URL = "https://github.com/giaky1211986-cyber/Toan/releases"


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
    config_mode: str  # "json_merge" | "toml_merge" | "yaml_merge" | "export_only"
    config_rel_path: str  # Dùng %APPDATA% hoặc %USERPROFILE%
    fallback_config_rel_path: str | None = None
    prefer_fallback: bool = False
    setup_note: str = ""
    group: str = "extra"  # "featured" (6 AI theo mẫu) | "extra" (bổ sung)
    download_url: str = ""
    download_button_label: str = "Mở trang tải"
    pypi_package: str | None = None
    cli_command: str | None = None
    config_hints: tuple[str, ...] = ()


@dataclass(frozen=True)
class AECGroupSpec:
    """Nhóm phần mềm chuyên ngành AEC / Văn phòng kèm gợi ý mã nguồn mở thay thế."""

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


# 6 AI chính theo mẫu giao diện mới + 4 AI bổ sung từ các phiên bản trước (tổng 10 AI)
AI_CLIENTS: tuple[AIClientSpec, ...] = (
    # ---- 6 AI NỔI BẬT (THEO MẪU) ----
    AIClientSpec(
        id="claude_desktop",
        name="Claude Desktop",
        short_desc="Ứng dụng desktop của Anthropic, hỗ trợ MCP trực tiếp qua file JSON.",
        winget_id="Anthropic.Claude",
        vscode_extension_id=None,
        registry_keywords=("claude",),
        program_hints=(
            r"%LOCALAPPDATA%\Programs\Claude\Claude.exe",
            r"%LOCALAPPDATA%\AnthropicClaude\claude.exe",
        ),
        config_mode="json_merge",
        config_rel_path=r"%APPDATA%\Claude\claude_desktop_config.json",
        setup_note="Khởi động lại hoàn toàn Claude Desktop (thoát cả dưới khay hệ thống) sau khi cấu hình.",
        group="featured",
        download_url="https://claude.com/download",
        download_button_label="Mở trang tải",
    ),
    AIClientSpec(
        id="antigravity",
        name="Antigravity",
        short_desc="Ứng dụng / IDE AI của Google (Antigravity), cấu hình MCP tại ~/.gemini/config/mcp_config.json.",
        winget_id=None,
        vscode_extension_id=None,
        registry_keywords=("antigravity",),
        program_hints=(
            r"%LOCALAPPDATA%\Programs\Antigravity\Antigravity.exe",
            r"%LOCALAPPDATA%\Antigravity\Antigravity.exe",
        ),
        config_mode="json_merge",
        config_rel_path=r"%USERPROFILE%\.gemini\config\mcp_config.json",
        fallback_config_rel_path=r"%USERPROFILE%\.gemini\antigravity\mcp_config.json",
        prefer_fallback=False,
        setup_note="Mở Antigravity → Plugins → Installed → MCP Servers (hoặc /mcp trong Antigravity CLI) để kiểm tra.",
        group="featured",
        download_url="https://antigravity.google/download/",
        download_button_label="Mở trang tải",
        cli_command="agy",
        config_hints=(
            r"%USERPROFILE%\.gemini\config\mcp_config.json",
            r"%USERPROFILE%\.gemini\antigravity",
        ),
    ),
    AIClientSpec(
        id="qwenpaw",
        name="QwenPaw",
        short_desc="Trợ lý AI cá nhân mã nguồn mở (AgentScope/Qwen), cài bằng bộ cài Windows hoặc pip install qwenpaw.",
        winget_id=None,
        vscode_extension_id=None,
        registry_keywords=("qwenpaw",),
        program_hints=(
            r"%LOCALAPPDATA%\Programs\QwenPaw\QwenPaw.exe",
            r"%LOCALAPPDATA%\QwenPaw\QwenPaw.exe",
            r"%USERPROFILE%\.qwenpaw\bin\qwenpaw.exe",
        ),
        config_mode="export_only",
        config_rel_path=r"%USERPROFILE%\.aec-mcp\qwenpaw_mcp_import.json",
        setup_note=(
            "Yêu cầu Python 3.11–3.13 nếu cài bằng pip. Chạy 'qwenpaw init --defaults' rồi 'qwenpaw app', "
            "mở http://127.0.0.1:8088/ để khai báo MCP từ file JSON đã xuất (tránh ghi đè cấu trúc YAML/JSON nội bộ)."
        ),
        group="featured",
        download_url="https://github.com/agentscope-ai/QwenPaw/releases",
        download_button_label="Tải và mở bộ cài",
        pypi_package="qwenpaw",
        cli_command="qwenpaw",
        config_hints=(r"%USERPROFILE%\.qwenpaw",),
    ),
    AIClientSpec(
        id="codex",
        name="Codex",
        short_desc="OpenAI Codex (ChatGPT Desktop / CLI / IDE), lưu cấu hình MCP tại ~/.codex/config.toml.",
        winget_id=None,
        vscode_extension_id=None,
        registry_keywords=("openai codex", "codex"),
        program_hints=(
            r"%LOCALAPPDATA%\OpenAI\Codex\Codex.exe",
            r"%LOCALAPPDATA%\Programs\Codex\Codex.exe",
        ),
        config_mode="toml_merge",
        config_rel_path=r"%USERPROFILE%\.codex\config.toml",
        setup_note="Ghi tự động vào mục [mcp_servers.*] của ~/.codex/config.toml (dùng chung cho Codex CLI, Desktop và IDE). Gõ /mcp để kiểm tra.",
        group="featured",
        download_url="https://openai.com/codex/",
        download_button_label="Mở trang tải",
        cli_command="codex",
        config_hints=(r"%USERPROFILE%\.codex",),
    ),
    AIClientSpec(
        id="hermes",
        name="Hermes",
        short_desc="Hermes Agent (Nous Research), hỗ trợ MCP qua ~/.hermes/config.yaml (mục mcp_servers).",
        winget_id=None,
        vscode_extension_id=None,
        registry_keywords=("hermes agent", "hermes desktop", "hermes"),
        program_hints=(
            r"%LOCALAPPDATA%\hermes\hermes.exe",
            r"%LOCALAPPDATA%\Programs\Hermes\Hermes.exe",
            r"%LOCALAPPDATA%\Programs\Hermes Desktop\Hermes.exe",
        ),
        config_mode="yaml_merge",
        config_rel_path=r"%USERPROFILE%\.hermes\config.yaml",
        setup_note="Ghi tự động vào mục mcp_servers trong ~/.hermes/config.yaml. Dùng lệnh /reload-mcp hoặc khởi động lại Hermes để nhận cấu hình.",
        group="featured",
        download_url="https://github.com/NousResearch/hermes-agent",
        download_button_label="Mở trang tải",
        cli_command="hermes",
        config_hints=(r"%USERPROFILE%\.hermes",),
    ),
    AIClientSpec(
        id="cline",
        name="Cline",
        short_desc="Tiện ích mở rộng AI coding agent trên VS Code (saoudrizwan.claude-dev), hỗ trợ MCP miễn phí với các mô hình Free.",
        winget_id="Microsoft.VisualStudioCode",
        vscode_extension_id="saoudrizwan.claude-dev",
        registry_keywords=("visual studio code",),
        program_hints=(r"%LOCALAPPDATA%\Programs\Microsoft VS Code\Code.exe",),
        config_mode="json_merge",
        config_rel_path=r"%APPDATA%\Code\User\globalStorage\saoudrizwan.claude-dev\settings\cline_mcp_settings.json",
        setup_note="Cần cài VS Code và extension saoudrizwan.claude-dev. Mở panel Cline → MCP Servers để kiểm tra.",
        group="featured",
        download_url="https://cline.bot/",
        download_button_label="Mở trang tải",
    ),
    # ---- 4 AI BỔ SUNG (GIỮ LẠI TỪ v1.2.0) ----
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
        group="extra",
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
        prefer_fallback=True,
        setup_note="Bản Windsurf/Devin Desktop mới ưu tiên %APPDATA%\\devin\\mcp_config.json nếu thư mục này tồn tại.",
        group="extra",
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
        group="extra",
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
        group="extra",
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
    AECGroupSpec(
        id="office_suite",
        title="Văn phòng (Office)",
        accent_color="#EA580C",
        proprietary_label="Microsoft Office (Word / Excel / PowerPoint) / WPS Office",
        proprietary_keywords=(
            "microsoft 365",
            "microsoft office",
            "microsoft word",
            "microsoft excel",
            "microsoft powerpoint",
            "wps office",
        ),
        proprietary_folder_patterns=(
            r"Microsoft Office\root\Office*\WINWORD.EXE",
            r"Microsoft Office\root\Office*\EXCEL.EXE",
            r"Microsoft Office\root\Office*\POWERPNT.EXE",
        ),
        oss_name="LibreOffice",
        oss_button_label="Cài LibreOffice",
        oss_winget_id="TheDocumentFoundation.LibreOffice",
        oss_keywords=("libreoffice",),
        oss_folder_patterns=(r"LibreOffice*",),
        oss_description="Bộ ứng dụng văn phòng mã nguồn mở (Writer, Calc, Impress) tương thích DOCX, XLSX, PPTX miễn phí.",
        extra_note="Để AI đọc/ghi trực tiếp Word, Excel, PowerPoint đang mở (hoặc WPS khi bật COM), hãy chọn Office MCP ở Bước 3.",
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
    MCPServerSpec(
        id="office",
        config_key="aec-office",
        name="Office MCP Server (Word / Excel / PowerPoint)",
        description="Kiểm tra file đang mở, đọc/chèn/tìm-thay Word, đọc/ghi bảng và công thức Excel, thêm slide PowerPoint (hỗ trợ WPS khi bật COM).",
        entry_script="office_mcp.py",
        requires_pywin32=True,
        linked_group_id="office_suite",
        setup_note="Yêu cầu mở sẵn Word, Excel hoặc PowerPoint (cùng tệp đang làm việc) trước khi gọi công cụ từ AI.",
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
    SamplePrompt(
        title="Kiểm tra ứng dụng Office đang mở",
        target_mcp="Office MCP",
        prompt_text="Hãy gọi công cụ get_office_status của Office MCP để cho biết Word, Excel, PowerPoint nào đang mở và tên tệp đang kích hoạt.",
    ),
    SamplePrompt(
        title="Đọc và tóm tắt tài liệu Word đang mở",
        target_mcp="Office MCP",
        prompt_text="Dùng công cụ word_read_text của Office MCP để đọc nội dung tài liệu Word đang mở, sau đó tóm tắt các ý chính và số liệu quan trọng dạng gạch đầu dòng.",
    ),
    SamplePrompt(
        title="Ghi bảng khối lượng & công thức vào Excel",
        target_mcp="Office MCP",
        prompt_text="Dùng công cụ excel_write_range của Office MCP để ghi từ ô A1 bảng 3 cột (Hạng mục, Khối lượng, Thành tiền) gồm 2 dòng mẫu và dòng Tổng cộng dùng hàm =SUM(C2:C3).",
    ),
    SamplePrompt(
        title="Thêm slide tổng kết vào PowerPoint",
        target_mcp="Office MCP",
        prompt_text="Hãy gọi công cụ ppt_add_slide của Office MCP để thêm một slide mới có tiêu đề 'Tổng hợp tiến độ & chi phí' và 3 gạch đầu dòng ngắn gọn vào bài thuyết trình đang mở.",
    ),
)
