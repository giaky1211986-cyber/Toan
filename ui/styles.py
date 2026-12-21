"""Bảng kiểu QSS hiện đại nền sáng, header xanh dương đậm và thẻ bo góc."""

MAIN_STYLESHEET = """
QMainWindow, QWidget#centralRoot {
    background-color: #F3F6FB;
    color: #1E293B;
    font-family: "Segoe UI", "Roboto", Arial, sans-serif;
    font-size: 13px;
}

QFrame#headerBar {
    background: qlineargradient(
        x1: 0, y1: 0, x2: 1, y2: 0,
        stop: 0 #0B2E70,
        stop: 1 #1652B8
    );
    border: none;
}

QLabel#headerTitle {
    color: #FFFFFF;
    font-size: 20px;
    font-weight: 700;
}

QLabel#headerSubtitle {
    color: #DBEAFE;
    font-size: 12px;
}

QLabel#versionBadge {
    background-color: #0F766E;
    color: #FFFFFF;
    border: 1px solid #5EEAD4;
    border-radius: 6px;
    padding: 6px 14px;
    font-weight: 700;
    font-size: 12px;
}

QPushButton#headerActionBtn {
    background-color: #FBBF24;
    color: #1E293B;
    border: none;
    border-radius: 6px;
    padding: 7px 14px;
    font-weight: 700;
}

QPushButton#headerActionBtn:hover {
    background-color: #F59E0B;
}

QFrame#stepperBar {
    background-color: #FFFFFF;
    border-bottom: 1px solid #DCE4F0;
}

QFrame#cardFrame {
    background-color: #FFFFFF;
    border: 1px solid #DCE4F0;
    border-radius: 10px;
}

QLabel#pageTitle {
    color: #0F172A;
    font-size: 16px;
    font-weight: 700;
}

QLabel#sectionLabel {
    color: #0F172A;
    font-size: 14px;
    font-weight: 700;
}

QLabel#mutedText {
    color: #475569;
    font-size: 12px;
}

QLabel#statusOk {
    color: #0F766E;
    background-color: #CCFBF1;
    border: 1px solid #5EEAD4;
    border-radius: 6px;
    padding: 4px 10px;
    font-weight: 600;
    font-size: 12px;
}

QLabel#statusWarn {
    color: #B45309;
    background-color: #FEF3C7;
    border: 1px solid #FCD34D;
    border-radius: 6px;
    padding: 4px 10px;
    font-weight: 600;
    font-size: 12px;
}

QPushButton#primaryBtn {
    background-color: #1D4ED8;
    color: #FFFFFF;
    border: none;
    border-radius: 7px;
    padding: 8px 16px;
    font-weight: 600;
}

QPushButton#primaryBtn:hover {
    background-color: #1E40AF;
}

QPushButton#primaryBtn:disabled {
    background-color: #94A3B8;
    color: #F1F5F9;
}

QPushButton#secondaryBtn {
    background-color: #FFFFFF;
    color: #1D4ED8;
    border: 1px solid #BFDBFE;
    border-radius: 7px;
    padding: 8px 16px;
    font-weight: 600;
}

QPushButton#secondaryBtn:hover {
    background-color: #EFF6FF;
}

QPushButton#installedBtn {
    background-color: #FFFFFF;
    color: #0F766E;
    border: 1px solid #5EEAD4;
    border-radius: 7px;
    padding: 7px 14px;
    font-weight: 600;
}

QPushButton#dangerBtn {
    background-color: #DC2626;
    color: #FFFFFF;
    border: none;
    border-radius: 7px;
    padding: 8px 16px;
    font-weight: 600;
}

QPushButton#dangerBtn:disabled {
    background-color: #FCA5A5;
}

QTabWidget::pane {
    border: 1px solid #DCE4F0;
    border-radius: 8px;
    background-color: #F8FAFC;
    padding: 6px;
}

QTabBar::tab {
    background-color: #E2E8F0;
    color: #334155;
    padding: 9px 22px;
    margin-right: 6px;
    border-top-left-radius: 8px;
    border-top-right-radius: 8px;
    font-weight: 600;
}

QTabBar::tab:selected {
    background-color: #FFFFFF;
    color: #0B2E70;
    border: 1px solid #1D4ED8;
    border-bottom: none;
}

QProgressBar {
    border: 1px solid #CBD5E1;
    border-radius: 7px;
    text-align: center;
    background-color: #E2E8F0;
    height: 22px;
    font-weight: 600;
    color: #0F172A;
}

QProgressBar::chunk {
    background-color: #1D4ED8;
    border-radius: 6px;
}

QPlainTextEdit#logConsole {
    background-color: #0F172A;
    color: #E2E8F0;
    border-radius: 8px;
    border: 1px solid #334155;
    font-family: "Cascadia Code", "Consolas", monospace;
    font-size: 12px;
    padding: 8px;
}

QTableWidget {
    background-color: #FFFFFF;
    border: 1px solid #DCE4F0;
    border-radius: 8px;
    gridline-color: #E2E8F0;
}

QHeaderView::section {
    background-color: #EFF6FF;
    color: #0B2E70;
    padding: 8px;
    border: none;
    border-bottom: 1px solid #CBD5E1;
    font-weight: 700;
}

QFrame#footerBar {
    background-color: #FFFFFF;
    border-top: 1px solid #DCE4F0;
}
"""

MAIN_STYLESHEET += """
QFrame#heroCard {
    background-color: #EEF2FF;
    border: 1px solid #C7D2FE;
    border-radius: 10px;
}

QLabel#heroTitle {
    color: #0F172A;
    font-size: 16px;
    font-weight: 700;
}

QLabel#numBadge {
    background-color: #EFF6FF;
    color: #1D4ED8;
    border: 1px solid #BFDBFE;
    border-radius: 4px;
    font-weight: 700;
    font-size: 11px;
}

QPushButton#outlineBtn {
    background-color: #FFFFFF;
    color: #1E3A8A;
    border: 1px solid #CBD5E1;
    border-radius: 6px;
    padding: 5px 12px;
    font-weight: 600;
    font-size: 12px;
}

QPushButton#outlineBtn:hover {
    background-color: #EFF6FF;
    border-color: #60A5FA;
}

QPushButton#supportZaloBtn {
    background-color: #067647;
    color: #FFFFFF;
    border: none;
    border-radius: 6px;
    padding: 8px 10px;
    font-weight: 700;
}
QPushButton#supportZaloBtn:hover { background-color: #05603A; }

QPushButton#supportGithubBtn {
    background-color: #B42318;
    color: #FFFFFF;
    border: none;
    border-radius: 6px;
    padding: 8px 10px;
    font-weight: 700;
}
QPushButton#supportGithubBtn:hover { background-color: #912018; }

QPushButton#supportReleaseBtn {
    background-color: #026AA2;
    color: #FFFFFF;
    border: none;
    border-radius: 6px;
    padding: 8px 10px;
    font-weight: 700;
}
QPushButton#supportReleaseBtn:hover { background-color: #065986; }

QPushButton#supportCopyBtn {
    background-color: #0F172A;
    color: #FFFFFF;
    border: none;
    border-radius: 6px;
    padding: 8px 10px;
    font-weight: 700;
}
QPushButton#supportCopyBtn:hover { background-color: #334155; }
"""
