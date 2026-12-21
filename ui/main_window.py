"""Cửa sổ chính Wizard 5 bước của AEC MCP 1-Click Installer."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QCloseEvent, QDesktopServices, QGuiApplication
from PySide6.QtWidgets import (
    QCheckBox,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QStackedWidget,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from core.ai_configurator import ConfigApplyResult
from core.catalog import AEC_GROUPS, AI_CLIENTS, APP_NAME, APP_VERSION, MCP_SERVERS, SAMPLE_PROMPTS
from core.installer import InstallResult
from core.paths import expand_win_path, get_deploy_root, get_deployed_mcp_dir
from core.scanner import ScanReport
from ui.styles import MAIN_STYLESHEET
from ui.workers import ActivationWorker, ScanWorker, SingleInstallWorker


STEP_TITLES = (
    "Bản quyền & Hướng dẫn",
    "Chuẩn bị 6 AI & Nguồn mở",
    "Chọn ứng dụng & 6 AI",
    "Kích hoạt & Cài đặt",
    "Kết quả & Lệnh mẫu",
)


class StepperItem(QWidget):
    """Một nút hiển thị trạng thái bước trên thanh Wizard Stepper."""

    def __init__(self, number: int, title: str) -> None:
        super().__init__()
        self.number = number
        layout = QHBoxLayout(self)
        layout.setContentsMargins(6, 8, 6, 8)
        layout.setSpacing(8)

        self.badge = QLabel(str(number))
        self.badge.setFixedSize(26, 26)
        self.badge.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.label = QLabel(title)
        layout.addWidget(self.badge)
        layout.addWidget(self.label)
        self.set_state("pending")

    def set_state(self, state: str) -> None:
        if state == "done":
            self.badge.setText("✓")
            self.badge.setStyleSheet(
                "background:#059669; color:#FFFFFF; border-radius:13px; font-weight:700;"
            )
            self.label.setStyleSheet("color:#065F46; font-weight:600; font-size:12px;")
        elif state == "active":
            self.badge.setText(str(self.number))
            self.badge.setStyleSheet(
                "background:#1D4ED8; color:#FFFFFF; border-radius:13px; font-weight:700;"
            )
            self.label.setStyleSheet("color:#0B2E70; font-weight:700; font-size:12px;")
        else:
            self.badge.setText(str(self.number))
            self.badge.setStyleSheet(
                "background:#E2E8F0; color:#475569; border-radius:13px; font-weight:700;"
            )
            self.label.setStyleSheet("color:#64748B; font-weight:500; font-size:12px;")


class MainWindow(QMainWindow):
    """Cửa sổ chính quản lý 5 bước cài đặt MCP AEC."""

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle(f"{APP_NAME} v{APP_VERSION} — Bộ cài đặt Chuyên nghiệp (6 AI × Hãng & Nguồn mở)")
        self.resize(1120, 740)
        self.setMinimumSize(940, 640)
        self.setStyleSheet(MAIN_STYLESHEET)

        self.current_step = 0
        self.scan_report: ScanReport | None = None
        self.activation_results: list[ConfigApplyResult] = []
        self.scan_worker: ScanWorker | None = None
        self.install_worker: SingleInstallWorker | None = None
        self.activation_worker: ActivationWorker | None = None

        self.client_checkboxes: dict[str, QCheckBox] = {}
        self.server_checkboxes: dict[str, QCheckBox] = {}
        self.stepper_items: list[StepperItem] = []

        self._build_ui()
        self._go_to_step(0)
        self.trigger_scan()

    def closeEvent(self, event: QCloseEvent) -> None:
        """Dừng an toàn các luồng nền trước khi đóng cửa sổ."""
        for worker in (self.install_worker, self.activation_worker):
            if worker is not None and worker.isRunning():
                worker.cancel()
                worker.wait(1500)
        if self.scan_worker is not None and self.scan_worker.isRunning():
            self.scan_worker.wait(1500)
        event.accept()

    def _build_ui(self) -> None:
        root = QWidget()
        root.setObjectName("centralRoot")
        self.setCentralWidget(root)

        main_layout = QVBoxLayout(root)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        main_layout.addWidget(self._build_header())
        main_layout.addWidget(self._build_stepper())

        self.stack = QStackedWidget()
        self.stack.addWidget(self._build_step1_welcome())
        self.stack.addWidget(self._build_step2_prepare())
        self.stack.addWidget(self._build_step3_select())
        self.stack.addWidget(self._build_step4_activate())
        self.stack.addWidget(self._build_step5_results())
        main_layout.addWidget(self.stack, 1)

        main_layout.addWidget(self._build_footer())

    def _build_header(self) -> QFrame:
        header = QFrame()
        header.setObjectName("headerBar")
        layout = QHBoxLayout(header)
        layout.setContentsMargins(24, 14, 24, 14)

        left = QVBoxLayout()
        left.setSpacing(2)
        title = QLabel(f"AEC MCP v{APP_VERSION} — Bộ cài đặt 1 Click (6 AI)")
        title.setObjectName("headerTitle")
        subtitle = QLabel(
            "Bộ kết nối AI cho phần mềm AEC & Văn phòng (AutoCAD, Revit, SketchUp, Civil 3D, Office/WPS, MS Project) + Nguồn mở"
        )
        subtitle.setObjectName("headerSubtitle")
        left.addWidget(title)
        left.addWidget(subtitle)
        layout.addLayout(left, 1)

        badge = QLabel(f"BẢN MỞ • v{APP_VERSION}")
        badge.setObjectName("versionBadge")
        layout.addWidget(badge)

        guide_btn = QPushButton("★ Bản quyền & Hướng dẫn")
        guide_btn.setObjectName("headerActionBtn")
        guide_btn.clicked.connect(lambda: self._go_to_step(0))
        layout.addWidget(guide_btn)
        return header

    def _build_stepper(self) -> QFrame:
        bar = QFrame()
        bar.setObjectName("stepperBar")
        layout = QHBoxLayout(bar)
        layout.setContentsMargins(16, 4, 16, 4)
        layout.setSpacing(4)
        for idx, text in enumerate(STEP_TITLES, start=1):
            item = StepperItem(idx, text)
            self.stepper_items.append(item)
            layout.addWidget(item)
            if idx < len(STEP_TITLES):
                layout.addStretch(1)
        return bar

    def _build_footer(self) -> QFrame:
        footer = QFrame()
        footer.setObjectName("footerBar")
        layout = QHBoxLayout(footer)
        layout.setContentsMargins(24, 10, 24, 10)

        self.footer_info = QLabel("Sẵn sàng.")
        self.footer_info.setObjectName("mutedText")
        layout.addWidget(self.footer_info, 1)

        self.prev_btn = QPushButton("← Quay lại")
        self.prev_btn.setObjectName("secondaryBtn")
        self.prev_btn.clicked.connect(lambda: self._go_to_step(self.current_step - 1))
        layout.addWidget(self.prev_btn)

        self.next_btn = QPushButton("Tiếp tục →")
        self.next_btn.setObjectName("primaryBtn")
        self.next_btn.clicked.connect(self._on_next_clicked)
        layout.addWidget(self.next_btn)
        return footer

    def _build_step1_welcome(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(24, 20, 24, 16)
        layout.setSpacing(14)

        card_intro = QFrame()
        card_intro.setObjectName("cardFrame")
        l_intro = QVBoxLayout(card_intro)
        l_intro.setContentsMargins(20, 18, 20, 18)
        l_intro.setSpacing(8)

        heading = QLabel("Bước 1: Giới thiệu hệ thống & Kiểm tra môi trường")
        heading.setObjectName("pageTitle")
        l_intro.addWidget(heading)

        desc = QLabel(
            "Ứng dụng giúp bạn quét tự động phần mềm Kiến trúc – Kỹ thuật – Xây dựng (AEC) và "
            "6 ứng dụng AI phổ biến trên Windows, cài đặt nhanh phần mềm mã nguồn mở thay thế qua winget, "
            "và ghi cấu hình MCP Server an toàn (có sao lưu tự động trước khi chỉnh sửa)."
        )
        desc.setWordWrap(True)
        l_intro.addWidget(desc)

        arch = QLabel(
            "Kiến trúc kết nối:\n"
            "• AI Client (Claude Desktop / Cursor / Windsurf / Cline / Cherry Studio / Continue)\n"
            "• ↔ Giao thức MCP (FastMCP qua luồng stdio)\n"
            "• ↔ Cầu nối nội bộ (AutoCAD COM API / Office Word-Excel-PowerPoint COM API / QGIS TCP 127.0.0.1:9876)"
        )
        arch.setStyleSheet(
            "background:#EFF6FF; border:1px solid #BFDBFE; border-radius:8px; padding:12px; color:#1E3A8A;"
        )
        arch.setWordWrap(True)
        l_intro.addWidget(arch)
        layout.addWidget(card_intro)

        card_lic = QFrame()
        card_lic.setObjectName("cardFrame")
        l_lic = QVBoxLayout(card_lic)
        l_lic.setContentsMargins(20, 16, 20, 16)
        l_lic.setSpacing(10)

        lic_title = QLabel("Kiểm tra bản quyền & Thư mục triển khai")
        lic_title.setObjectName("sectionLabel")
        l_lic.addWidget(lic_title)

        key_row = QHBoxLayout()
        self.license_input = QLineEdit()
        self.license_input.setPlaceholderText("Để trống nếu dùng bản cộng đồng mã nguồn mở (hoặc nhập mã nội bộ)...")
        check_lic_btn = QPushButton("Xác thực mã")
        check_lic_btn.setObjectName("secondaryBtn")
        check_lic_btn.clicked.connect(self._check_license_key)
        key_row.addWidget(self.license_input, 1)
        key_row.addWidget(check_lic_btn)
        l_lic.addLayout(key_row)

        self.license_status_label = QLabel(
            "Trạng thái: Đang kích hoạt bản Cộng đồng Mã nguồn mở (đầy đủ chức năng cục bộ)."
        )
        self.license_status_label.setObjectName("statusOk")
        l_lic.addWidget(self.license_status_label)

        deploy_row = QHBoxLayout()
        deploy_label = QLabel(f"Thư mục lưu MCP & bản sao lưu: {get_deploy_root()}")
        deploy_label.setObjectName("mutedText")
        open_dir_btn = QPushButton("Mở thư mục dữ liệu")
        open_dir_btn.setObjectName("secondaryBtn")
        open_dir_btn.clicked.connect(lambda: self._open_path(get_deploy_root()))
        deploy_row.addWidget(deploy_label, 1)
        deploy_row.addWidget(open_dir_btn)
        l_lic.addLayout(deploy_row)
        layout.addWidget(card_lic)

        self.step1_env_label = QLabel("Đang quét thông tin máy tính...")
        self.step1_env_label.setObjectName("mutedText")
        self.step1_env_label.setWordWrap(True)
        layout.addWidget(self.step1_env_label)
        layout.addStretch(1)
        return page

    def _build_step2_prepare(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(24, 16, 24, 12)
        layout.setSpacing(10)

        top_bar = QHBoxLayout()
        heading = QLabel("Bước 2: Chuẩn bị 6 AI Client và Phần mềm Mã nguồn mở thay thế")
        heading.setObjectName("pageTitle")
        self.rescan_btn = QPushButton("Quét lại máy")
        self.rescan_btn.setObjectName("secondaryBtn")
        self.rescan_btn.clicked.connect(self.trigger_scan)
        top_bar.addWidget(heading, 1)
        top_bar.addWidget(self.rescan_btn)
        layout.addLayout(top_bar)

        self.step2_tabs = QTabWidget()

        tab_2a_scroll = QScrollArea()
        tab_2a_scroll.setWidgetResizable(True)
        tab_2a_scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.tab_2a_container = QWidget()
        self.tab_2a_layout = QVBoxLayout(self.tab_2a_container)
        self.tab_2a_layout.setContentsMargins(10, 10, 10, 10)
        self.tab_2a_layout.setSpacing(10)
        tab_2a_scroll.setWidget(self.tab_2a_container)
        self.step2_tabs.addTab(tab_2a_scroll, "Tab 2A — Cài đặt 6 ứng dụng AI")

        tab_2b_scroll = QScrollArea()
        tab_2b_scroll.setWidgetResizable(True)
        tab_2b_scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.tab_2b_container = QWidget()
        self.tab_2b_layout = QVBoxLayout(self.tab_2b_container)
        self.tab_2b_layout.setContentsMargins(10, 10, 10, 10)
        self.tab_2b_layout.setSpacing(10)
        tab_2b_scroll.setWidget(self.tab_2b_container)
        self.step2_tabs.addTab(tab_2b_scroll, "Tab 2B — Cài Phần mềm Mã nguồn mở thay thế (Gợi ý theo máy)")

        self.step2_tabs.setCurrentIndex(1)
        layout.addWidget(self.step2_tabs, 1)

        self.step2_log_label = QLabel("Nhấn nút cài đặt trên từng thẻ để cài ngầm qua winget.")
        self.step2_log_label.setObjectName("mutedText")
        layout.addWidget(self.step2_log_label)
        return page

    def _clear_layout(self, layout: QVBoxLayout) -> None:
        while layout.count():
            item = layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

    def _populate_step2_cards(self, report: ScanReport) -> None:
        self._clear_layout(self.tab_2a_layout)
        for spec in AI_CLIENTS:
            res = report.clients[spec.id]
            card = QFrame()
            card.setObjectName("cardFrame")
            accent = "#059669" if res.installed else "#2563EB"
            card.setStyleSheet(
                f"QFrame#cardFrame {{ background:#FFFFFF; border:1px solid #DCE4F0; "
                f"border-top:3px solid {accent}; border-radius:10px; }}"
            )
            row = QHBoxLayout(card)
            row.setContentsMargins(16, 12, 16, 12)
            row.setSpacing(12)

            info_col = QVBoxLayout()
            info_col.setSpacing(3)
            name_lbl = QLabel(spec.name)
            name_lbl.setObjectName("sectionLabel")
            info_col.addWidget(name_lbl)

            if res.installed:
                ver_txt = f" ({res.version})" if res.version else ""
                status_text = f"[ĐÃ CÀI ĐẶT{ver_txt}] {spec.short_desc}"
                status_color = "#065F46"
            elif spec.vscode_extension_id and res.vscode_installed:
                status_text = f"[ĐÃ CÓ VS CODE — CHƯA CÀI EXTENSION] {spec.short_desc}"
                status_color = "#B45309"
            else:
                status_text = f"[CHƯA CÀI] {spec.short_desc}"
                status_color = "#475569"

            desc_lbl = QLabel(status_text)
            desc_lbl.setStyleSheet(f"color:{status_color}; font-size:12px;")
            desc_lbl.setWordWrap(True)
            info_col.addWidget(desc_lbl)

            cfg_lbl = QLabel(f"Cấu hình MCP: {res.resolved_config_path}")
            cfg_lbl.setObjectName("mutedText")
            cfg_lbl.setWordWrap(True)
            info_col.addWidget(cfg_lbl)
            row.addLayout(info_col, 1)

            if res.installed:
                btn = QPushButton(f"{spec.name.split()[0]} (Đã có)")
                btn.setObjectName("installedBtn")
                btn.setEnabled(False)
            elif spec.vscode_extension_id:
                btn = QPushButton("Cài Extension" if res.vscode_installed else "Cài VS Code + Ext")
                btn.setObjectName("primaryBtn")
                btn.clicked.connect(
                    lambda _=False, s=spec, has_vs=res.vscode_installed: self._start_single_install(
                        task_id=f"client_{s.id}",
                        display_name=s.name,
                        winget_id=s.winget_id,
                        vscode_extension_id=s.vscode_extension_id,
                        install_vscode_first=not has_vs,
                    )
                )
            else:
                btn = QPushButton(f"Cài {spec.name.split()[0]}")
                btn.setObjectName("primaryBtn")
                btn.clicked.connect(
                    lambda _=False, s=spec: self._start_single_install(
                        task_id=f"client_{s.id}",
                        display_name=s.name,
                        winget_id=s.winget_id,
                    )
                )
            btn.setMinimumWidth(160)
            row.addWidget(btn)
            self.tab_2a_layout.addWidget(card)
        self.tab_2a_layout.addStretch(1)

        self._clear_layout(self.tab_2b_layout)
        for group in AEC_GROUPS:
            gres = report.groups[group.id]
            card = QFrame()
            card.setObjectName("cardFrame")
            card.setStyleSheet(
                f"QFrame#cardFrame {{ background:#FFFFFF; border:1px solid #DCE4F0; "
                f"border-top:3px solid {group.accent_color}; border-radius:10px; }}"
            )
            row = QHBoxLayout(card)
            row.setContentsMargins(16, 12, 16, 12)
            row.setSpacing(12)

            info_col = QVBoxLayout()
            info_col.setSpacing(4)
            title_lbl = QLabel(group.title)
            title_lbl.setObjectName("sectionLabel")
            info_col.addWidget(title_lbl)

            if gres.has_proprietary:
                detected_names = ", ".join(
                    f"{a.name} {a.version}".strip() for a in gres.proprietary_apps[:2]
                )
                msg = (
                    f"[ĐÃ CÓ PHẦN MỀM HÃNG: {detected_names}] "
                    f"Vẫn có thể cài thêm mã nguồn mở ({group.oss_name})."
                )
                msg_color = "#0F172A"
            else:
                msg = (
                    f"[GỢI Ý THAY THẾ] Máy chưa có {group.proprietary_label} — "
                    f"có thể cài {group.oss_name}: {group.oss_description}"
                )
                msg_color = "#475569"

            desc_lbl = QLabel(msg)
            desc_lbl.setStyleSheet(f"color:{msg_color}; font-size:12px;")
            desc_lbl.setWordWrap(True)
            info_col.addWidget(desc_lbl)

            if group.extra_note:
                note_lbl = QLabel(f"Ghi chú: {group.extra_note}")
                note_lbl.setObjectName("mutedText")
                note_lbl.setWordWrap(True)
                info_col.addWidget(note_lbl)

            row.addLayout(info_col, 1)

            actions = QHBoxLayout()
            actions.setSpacing(8)
            if gres.has_oss:
                oss_btn = QPushButton(f"{group.oss_name} (Đã có)")
                oss_btn.setObjectName("installedBtn")
                oss_btn.setEnabled(False)
            else:
                oss_btn = QPushButton(group.oss_button_label)
                oss_btn.setObjectName("primaryBtn")
                oss_btn.clicked.connect(
                    lambda _=False, g=group: self._start_single_install(
                        task_id=f"group_{g.id}",
                        display_name=g.oss_name,
                        winget_id=g.oss_winget_id,
                    )
                )
            oss_btn.setMinimumWidth(160)
            actions.addWidget(oss_btn)
            row.addLayout(actions)
            self.tab_2b_layout.addWidget(card)
        self.tab_2b_layout.addStretch(1)

    def _build_step3_select(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(24, 18, 24, 14)
        layout.setSpacing(12)

        heading = QLabel("Bước 3: Chọn MCP Server và AI Client muốn kết nối")
        heading.setObjectName("pageTitle")
        layout.addWidget(heading)

        cols = QHBoxLayout()
        cols.setSpacing(16)

        left_card = QFrame()
        left_card.setObjectName("cardFrame")
        left_layout = QVBoxLayout(left_card)
        left_layout.setContentsMargins(18, 16, 18, 16)
        left_layout.setSpacing(10)

        left_title = QLabel("1. Phần mềm / MCP Server tích hợp")
        left_title.setObjectName("sectionLabel")
        left_layout.addWidget(left_title)

        for spec in MCP_SERVERS:
            cb = QCheckBox(spec.name)
            cb.setChecked(True)
            cb.setStyleSheet("font-weight:600; color:#0F172A;")
            left_layout.addWidget(cb)
            desc = QLabel(f"   • {spec.description}\n   • {spec.setup_note}")
            desc.setObjectName("mutedText")
            desc.setWordWrap(True)
            left_layout.addWidget(desc)
            self.server_checkboxes[spec.id] = cb

        left_layout.addSpacing(8)
        self.install_deps_cb = QCheckBox("Tự động cài thư viện Python cần thiết (fastmcp, pywin32)")
        self.install_deps_cb.setChecked(True)
        self.install_deps_cb.setStyleSheet("font-weight:600; color:#1D4ED8;")
        left_layout.addWidget(self.install_deps_cb)
        left_layout.addStretch(1)
        left_scroll = QScrollArea()
        left_scroll.setWidgetResizable(True)
        left_scroll.setFrameShape(QFrame.Shape.NoFrame)
        left_scroll.setWidget(left_card)
        cols.addWidget(left_scroll, 1)

        right_card = QFrame()
        right_card.setObjectName("cardFrame")
        right_layout = QVBoxLayout(right_card)
        right_layout.setContentsMargins(18, 16, 18, 16)
        right_layout.setSpacing(8)

        right_title = QLabel("2. Ứng dụng AI Client sẽ ghi cấu hình JSON")
        right_title.setObjectName("sectionLabel")
        right_layout.addWidget(right_title)

        for spec in AI_CLIENTS:
            cb = QCheckBox(spec.name)
            cb.setStyleSheet("font-weight:600; color:#0F172A;")
            right_layout.addWidget(cb)
            note = QLabel(f"   → {spec.config_rel_path}")
            note.setObjectName("mutedText")
            note.setWordWrap(True)
            right_layout.addWidget(note)
            self.client_checkboxes[spec.id] = cb

        right_layout.addStretch(1)
        cols.addWidget(right_card, 1)

        layout.addLayout(cols, 1)
        return page

    def _build_step4_activate(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(24, 18, 24, 14)
        layout.setSpacing(12)

        heading = QLabel("Bước 4: Kích hoạt & Cài đặt 1-Click")
        heading.setObjectName("pageTitle")
        layout.addWidget(heading)

        card = QFrame()
        card.setObjectName("cardFrame")
        cl = QVBoxLayout(card)
        cl.setContentsMargins(18, 16, 18, 16)
        cl.setSpacing(10)

        btn_row = QHBoxLayout()
        self.start_activate_btn = QPushButton("Bắt đầu Kích hoạt & Cài đặt 1-Click")
        self.start_activate_btn.setObjectName("primaryBtn")
        self.start_activate_btn.clicked.connect(self._start_activation)

        self.cancel_activate_btn = QPushButton("Hủy")
        self.cancel_activate_btn.setObjectName("dangerBtn")
        self.cancel_activate_btn.setEnabled(False)
        self.cancel_activate_btn.clicked.connect(self._cancel_activation)

        btn_row.addWidget(self.start_activate_btn)
        btn_row.addWidget(self.cancel_activate_btn)
        btn_row.addStretch(1)
        cl.addLayout(btn_row)

        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        cl.addWidget(self.progress_bar)

        self.progress_status = QLabel("Nhấn 'Bắt đầu Kích hoạt & Cài đặt 1-Click' để tiến hành.")
        self.progress_status.setObjectName("mutedText")
        cl.addWidget(self.progress_status)

        self.log_console = QPlainTextEdit()
        self.log_console.setObjectName("logConsole")
        self.log_console.setReadOnly(True)
        self.log_console.setPlaceholderText("Nhật ký triển khai sẽ hiển thị trực tiếp tại đây...")
        cl.addWidget(self.log_console, 1)

        layout.addWidget(card, 1)
        return page

    def _build_step5_results(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(24, 18, 24, 14)
        layout.setSpacing(12)

        heading = QLabel("Bước 5: Kết quả cấu hình & Bộ câu lệnh (Prompt) mẫu kiểm thử")
        heading.setObjectName("pageTitle")
        layout.addWidget(heading)

        self.result_table = QTableWidget(0, 3)
        self.result_table.setHorizontalHeaderLabels(["AI Client", "Trạng thái", "Đường dẫn file / Ghi chú"])
        header = self.result_table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        self.result_table.setMaximumHeight(190)
        layout.addWidget(self.result_table)

        util_row = QHBoxLayout()
        open_mcp_btn = QPushButton("Mở thư mục MCP đã triển khai")
        open_mcp_btn.setObjectName("secondaryBtn")
        open_mcp_btn.clicked.connect(lambda: self._open_path(get_deployed_mcp_dir()))

        open_cherry_btn = QPushButton("Mở file Import Cherry Studio")
        open_cherry_btn.setObjectName("secondaryBtn")
        open_cherry_btn.clicked.connect(
            lambda: self._open_path(expand_win_path(r"%USERPROFILE%\.aec-mcp"))
        )

        copy_qgis_btn = QPushButton("Sao chép đường dẫn QGIS Bridge")
        copy_qgis_btn.setObjectName("secondaryBtn")
        copy_qgis_btn.clicked.connect(self._copy_qgis_bridge_path)

        util_row.addWidget(open_mcp_btn)
        util_row.addWidget(open_cherry_btn)
        util_row.addWidget(copy_qgis_btn)
        util_row.addStretch(1)
        layout.addLayout(util_row)

        prompt_heading = QLabel("Bộ câu lệnh (Prompt) mẫu để copy dán ngay vào AI Client:")
        prompt_heading.setObjectName("sectionLabel")
        layout.addWidget(prompt_heading)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        prompt_container = QWidget()
        pl = QVBoxLayout(prompt_container)
        pl.setContentsMargins(0, 0, 6, 0)
        pl.setSpacing(8)

        for sample in SAMPLE_PROMPTS:
            card = QFrame()
            card.setObjectName("cardFrame")
            crow = QHBoxLayout(card)
            crow.setContentsMargins(14, 10, 14, 10)
            crow.setSpacing(12)

            text_col = QVBoxLayout()
            t_lbl = QLabel(f"{sample.title}  [{sample.target_mcp}]")
            t_lbl.setStyleSheet("font-weight:700; color:#0B2E70;")
            p_lbl = QLabel(sample.prompt_text)
            p_lbl.setWordWrap(True)
            p_lbl.setStyleSheet("color:#334155;")
            text_col.addWidget(t_lbl)
            text_col.addWidget(p_lbl)
            crow.addLayout(text_col, 1)

            copy_btn = QPushButton("Sao chép")
            copy_btn.setObjectName("primaryBtn")
            copy_btn.clicked.connect(
                lambda _=False, txt=sample.prompt_text, title=sample.title: self._copy_text(txt, title)
            )
            crow.addWidget(copy_btn)
            pl.addWidget(card)

        pl.addStretch(1)
        scroll.setWidget(prompt_container)
        layout.addWidget(scroll, 1)
        return page

    def _go_to_step(self, step_idx: int) -> None:
        step_idx = max(0, min(len(STEP_TITLES) - 1, step_idx))
        self.current_step = step_idx
        self.stack.setCurrentIndex(step_idx)

        for idx, item in enumerate(self.stepper_items):
            if idx < step_idx:
                item.set_state("done")
            elif idx == step_idx:
                item.set_state("active")
            else:
                item.set_state("pending")

        self.prev_btn.setEnabled(step_idx > 0)
        if step_idx == len(STEP_TITLES) - 1:
            self.next_btn.setText("Hoàn tất")
        else:
            self.next_btn.setText("Tiếp tục →")

    def _on_next_clicked(self) -> None:
        if self.current_step == len(STEP_TITLES) - 1:
            self.close()
            return
        self._go_to_step(self.current_step + 1)

    def _check_license_key(self) -> None:
        key = self.license_input.text().strip()
        if not key:
            self.license_status_label.setText(
                "Trạng thái: Bản Cộng đồng Mã nguồn mở — không yêu cầu khóa bản quyền."
            )
            self.license_status_label.setObjectName("statusOk")
        elif key.upper().startswith("AEC-") and len(key) >= 10:
            self.license_status_label.setText(
                f"Trạng thái: Đã ghi nhận mã nội bộ hợp lệ ({key.upper()})."
            )
            self.license_status_label.setObjectName("statusOk")
        else:
            self.license_status_label.setText(
                "Mã nội bộ chưa đúng định dạng (ví dụ: AEC-PRO-2026). Vẫn có thể dùng đầy đủ bản Cộng đồng."
            )
            self.license_status_label.setObjectName("statusWarn")
        self.license_status_label.style().unpolish(self.license_status_label)
        self.license_status_label.style().polish(self.license_status_label)

    def trigger_scan(self) -> None:
        if self.scan_worker and self.scan_worker.isRunning():
            return
        self.rescan_btn.setEnabled(False)
        self.rescan_btn.setText("Đang quét...")
        self.footer_info.setText("Đang quét Windows Registry và Program Files...")
        self.scan_worker = ScanWorker()
        self.scan_worker.finished_scan.connect(self._on_scan_finished)
        self.scan_worker.start()

    def _on_scan_finished(self, report: ScanReport) -> None:
        self.scan_report = report
        self.rescan_btn.setEnabled(True)
        self.rescan_btn.setText("Quét lại máy")

        installed_clients = sum(1 for r in report.clients.values() if r.installed)
        found_aec = sum(1 for g in report.groups.values() if g.has_proprietary)
        summary_lines = [
            f"Kết quả quét máy: Phát hiện {installed_clients}/{len(AI_CLIENTS)} AI Client và {found_aec}/{len(AEC_GROUPS)} nhóm phần mềm hãng.",
            f"Python: {report.python_path or 'Chưa tìm thấy'}  |  "
            f"winget: {'Sẵn sàng' if report.winget_available else 'Chưa có'}  |  "
            f"uv: {'Sẵn sàng' if report.uv_available else 'Chưa có'}",
        ]
        if report.warnings:
            summary_lines.extend(f"⚠ {w}" for w in report.warnings)
        self.step1_env_label.setText("\n".join(summary_lines))
        self.footer_info.setText(
            f"Đã quét xong: {installed_clients}/{len(AI_CLIENTS)} AI Client, {found_aec}/{len(AEC_GROUPS)} nhóm phần mềm hãng."
        )

        self._populate_step2_cards(report)

        for client_id, cb in self.client_checkboxes.items():
            if client_id in report.clients:
                cb.setChecked(report.clients[client_id].installed)
        if installed_clients == 0 and "claude_desktop" in self.client_checkboxes:
            self.client_checkboxes["claude_desktop"].setChecked(True)

    def _start_single_install(
        self,
        task_id: str,
        display_name: str,
        winget_id: str | None = None,
        vscode_extension_id: str | None = None,
        install_vscode_first: bool = False,
    ) -> None:
        if self.install_worker and self.install_worker.isRunning():
            QMessageBox.information(
                self,
                "Đang có tiến trình cài đặt",
                "Vui lòng đợi tác vụ cài đặt hiện tại hoàn tất trước khi cài phần mềm khác.",
            )
            return
        self.step2_log_label.setText(f"Đang cài đặt {display_name}...")
        self.footer_info.setText(f"Đang cài ngầm {display_name} qua winget...")
        self.install_worker = SingleInstallWorker(
            task_id=task_id,
            display_name=display_name,
            winget_id=winget_id,
            vscode_extension_id=vscode_extension_id,
            install_vscode_first=install_vscode_first,
        )
        self.install_worker.log_signal.connect(self._on_single_install_log)
        self.install_worker.finished_install.connect(self._on_single_install_done)
        self.install_worker.start()

    def _on_single_install_log(self, line: str) -> None:
        short = line if len(line) <= 130 else line[:127] + "..."
        self.step2_log_label.setText(short)

    def _on_single_install_done(self, _task_id: str, result: InstallResult) -> None:
        self.step2_log_label.setText(result.message)
        self.footer_info.setText(result.message)
        if result.success:
            QMessageBox.information(self, "Hoàn tất", result.message)
            self.trigger_scan()
        else:
            QMessageBox.warning(self, "Thông báo cài đặt", result.message)

    def _start_activation(self) -> None:
        if self.activation_worker and self.activation_worker.isRunning():
            return

        selected_servers = [s for s in MCP_SERVERS if self.server_checkboxes[s.id].isChecked()]
        selected_clients = [c for c in AI_CLIENTS if self.client_checkboxes[c.id].isChecked()]

        if not selected_servers:
            QMessageBox.warning(self, "Thiếu lựa chọn", "Vui lòng chọn ít nhất 1 MCP Server ở Bước 3.")
            return
        if not selected_clients:
            QMessageBox.warning(self, "Thiếu lựa chọn", "Vui lòng chọn ít nhất 1 AI Client ở Bước 3.")
            return

        self.log_console.clear()
        self.progress_bar.setValue(0)
        self.start_activate_btn.setEnabled(False)
        self.cancel_activate_btn.setEnabled(True)
        self.footer_info.setText("Đang triển khai MCP Server và cấu hình AI Client...")

        self.activation_worker = ActivationWorker(
            selected_clients=selected_clients,
            selected_servers=selected_servers,
            install_python_deps=self.install_deps_cb.isChecked(),
        )
        self.activation_worker.progress_signal.connect(self._on_activation_progress)
        self.activation_worker.log_signal.connect(self.log_console.appendPlainText)
        self.activation_worker.finished_activation.connect(self._on_activation_finished)
        self.activation_worker.start()

    def _cancel_activation(self) -> None:
        if self.activation_worker and self.activation_worker.isRunning():
            self.activation_worker.cancel()
            self.cancel_activate_btn.setEnabled(False)

    def _on_activation_progress(self, pct: int, text: str) -> None:
        self.progress_bar.setValue(pct)
        self.progress_status.setText(text)

    def _on_activation_finished(self, results: list[ConfigApplyResult]) -> None:
        self.activation_results = results
        self.start_activate_btn.setEnabled(True)
        self.cancel_activate_btn.setEnabled(False)
        self._populate_results_table(results)

        ok_count = sum(1 for r in results if r.success)
        if results:
            self.footer_info.setText(f"Đã cấu hình thành công {ok_count}/{len(results)} AI Client.")
            if ok_count == len(results):
                QMessageBox.information(
                    self,
                    "Kích hoạt thành công",
                    f"Đã hoàn tất cấu hình cho {ok_count}/{len(results)} AI Client.\n"
                    "Chuyển sang Bước 5 để xem đường dẫn và sao chép Prompt mẫu!",
                )
                self._go_to_step(4)
        else:
            self.footer_info.setText("Chưa có AI Client nào được cấu hình. Vui lòng xem log lỗi.")

    def _populate_results_table(self, results: list[ConfigApplyResult]) -> None:
        self.result_table.setRowCount(len(results))
        for row_idx, res in enumerate(results):
            status_text = "Thành công" if res.success else "Thất bại"
            if res.success and res.mode == "export_only":
                status_text = "Đã xuất JSON"
            self.result_table.setItem(row_idx, 0, QTableWidgetItem(res.client_name))
            self.result_table.setItem(row_idx, 1, QTableWidgetItem(status_text))
            self.result_table.setItem(
                row_idx, 2, QTableWidgetItem(f"{res.config_path} — {res.message}")
            )

    def _copy_text(self, text: str, label: str) -> None:
        QGuiApplication.clipboard().setText(text)
        self.footer_info.setText(f"Đã sao chép vào bộ nhớ tạm: {label}")

    def _copy_qgis_bridge_path(self) -> None:
        path = get_deployed_mcp_dir() / "qgis_bridge_plugin.py"
        self._copy_text(str(path), "Đường dẫn qgis_bridge_plugin.py")

    def _open_path(self, path: Path) -> None:
        path.mkdir(parents=True, exist_ok=True)
        if os.name == "nt":
            subprocess.Popen(["explorer", str(path)])
        else:
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(path)))
