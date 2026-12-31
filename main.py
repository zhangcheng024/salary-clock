"""牛马时钟 · 程序入口"""
import sys

from PySide6.QtWidgets import QApplication

from core.config import load_config
from ui.main_window import MainWindow
from ui.style import APP_QSS, apply_dark_palette


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("牛马时钟")
    app.setOrganizationName("NiuMa Clock")
    app.setQuitOnLastWindowClosed(False)  # 窗口隐藏到托盘时不退出
    app.setStyleSheet(APP_QSS)
    apply_dark_palette(app)

    config, first_run = load_config()
    window = MainWindow(config)
    window.show()

    if first_run:
        # 首次启动（无 config.json）自动弹出设置窗口
        window.open_settings()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
