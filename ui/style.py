"""全局样式：深色主题 QSS + 深色调色板（保证 spinbox 箭头等原生部件也协调）"""
from PySide6.QtGui import QColor, QPalette

APP_QSS = """
/* ───── 悬浮卡片 ───── */
#card {
    background-color: #D716181E;   /* rgba(22,24,30,215)：深色半透明毛玻璃质感 */
    border-radius: 16px;
    border: 1px solid #1AFFFFFF;   /* rgba(255,255,255,26)：细描边 */
}
#clockLabel {
    font-family: "Consolas", "Courier New", monospace;
    font-size: 30px;
    font-weight: 700;
    letter-spacing: 1px;
    color: #F2F4F8;
}
#incomeCaption { font-size: 10px; color: #78FFFFFF; }
#incomeLabel   { font-size: 18px; font-weight: 800; }
#countdownLabel { font-size: 11px; color: #5EC8F2; }
#monthLabel     { font-size: 11px; color: #D9B45B; }
#quoteLabel     { font-size: 10px; color: #96FFFFFF; }

/* ───── 右键菜单 / 托盘菜单 ───── */
QMenu {
    background-color: #F51E2026;
    color: #E8EAF0;
    border: 1px solid #2AFFFFFF;
    border-radius: 10px;
    padding: 6px;
}
QMenu::item { padding: 6px 24px 6px 14px; border-radius: 6px; }
QMenu::item:selected { background-color: #66FFC94D; color: #FFE9A8; }
QMenu::separator { height: 1px; background: #26FFFFFF; margin: 4px 8px; }

/* ───── 设置窗口 ───── */
QDialog { background-color: #1E2026; }
QDialog QLabel { color: #E8EAF0; font-size: 13px; }
#summaryLabel { color: #96FFFFFF; font-size: 12px; }

QLineEdit {
    background-color: #2A2D35;
    border: 1px solid #2AFFFFFF;
    border-radius: 8px;
    padding: 5px 10px;
    color: #F2F4F8;
    font-size: 13px;
    min-width: 130px;
    selection-background-color: #FFC94D;
    selection-color: #1E2026;
}
QLineEdit:focus {
    border: 1px solid #FFC94D;
}
#timeEdit, #stepField {
    font-weight: 700;
    letter-spacing: 1px;
}

/* ── 选择器的 ▲/▼ 按钮：金色大按钮，一眼可见 ── */
#stepUpButton, #stepDownButton {
    background-color: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #FFE9A8, stop:1 #F0A500);
    color: #241E05;
    font-size: 11px;
    font-weight: 800;
    border: none;
    border-radius: 6px;
    padding: 0px;
    min-width: 30px;
    max-width: 30px;
    min-height: 17px;
    max-height: 17px;
}
#stepUpButton:hover, #stepDownButton:hover {
    background-color: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #FFF3C9, stop:1 #FFC94D);
}
#stepUpButton:pressed, #stepDownButton:pressed {
    background-color: #F0A500;
}

QPushButton {
    border-radius: 8px;
    padding: 7px 20px;
    font-size: 13px;
    font-weight: 600;
}
#primaryButton {
    background-color: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #FFE9A8, stop:1 #F0A500);
    color: #241E05;
}
#primaryButton:hover {
    background-color: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #FFF3C9, stop:1 #FFC94D);
}
#ghostButton {
    background-color: transparent;
    border: 1px solid #33FFFFFF;
    color: #C9CFDA;
}
#ghostButton:hover { border-color: #FFC94D; color: #FFE9A8; }

QCheckBox { color: #E8EAF0; font-size: 13px; spacing: 8px; }
QCheckBox::indicator {
    width: 16px; height: 16px;
    border-radius: 4px;
    border: 1px solid #33FFFFFF;
    background-color: #2A2D35;
}
QCheckBox::indicator:checked { background-color: #FFC94D; border-color: #FFC94D; }

QMessageBox { background-color: #1E2026; }
QToolTip {
    background-color: #2A2D35;
    color: #F2F4F8;
    border: 1px solid #33FFFFFF;
    padding: 4px 8px;
    border-radius: 4px;
}
"""


def apply_dark_palette(app) -> None:
    """给应用设置深色调色板，让未被 QSS 覆盖的原生部件（箭头、提示框）也保持深色"""
    pal = app.palette()
    pal.setColor(QPalette.Window, QColor("#1E2026"))
    pal.setColor(QPalette.WindowText, QColor("#E8EAF0"))
    pal.setColor(QPalette.Base, QColor("#2A2D35"))
    pal.setColor(QPalette.Text, QColor("#F2F4F8"))
    pal.setColor(QPalette.Button, QColor("#2A2D35"))
    pal.setColor(QPalette.ButtonText, QColor("#F2F4F8"))
    pal.setColor(QPalette.Highlight, QColor("#FFC94D"))
    pal.setColor(QPalette.HighlightedText, QColor("#1E2026"))
    pal.setColor(QPalette.ToolTipBase, QColor("#2A2D35"))
    pal.setColor(QPalette.ToolTipText, QColor("#F2F4F8"))
    app.setPalette(pal)
