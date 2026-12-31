"""主悬浮窗：无边框 + 半透明圆角卡片 + 置顶 + 可拖动 + 系统托盘"""
import random
from datetime import datetime

from PySide6.QtCore import QPointF, QSize, Qt, QTimer
from PySide6.QtGui import (
    QBrush, QColor, QIcon, QLinearGradient, QPainter, QPainterPath, QPen,
    QPixmap,
)
from PySide6.QtWidgets import (
    QAbstractButton, QApplication, QDialog, QFrame, QGraphicsDropShadowEffect,
    QHBoxLayout, QLabel, QMenu, QMessageBox, QSystemTrayIcon, QVBoxLayout,
    QWidget,
)

from core import autostart
from core.config import save_config
from core.income import IncomeCalculator, now_minutes
from quotes import QUOTES
from ui.settings_dialog import SettingsDialog

WINDOW_W, WINDOW_H = 368, 172   # 外层透明窗口（含阴影留白）
CARD_W, CARD_H = 320, 130       # 可见的深色圆角卡片

QUOTE_INTERVAL_MS = 30 * 60 * 1000  # 语录每 30 分钟轮换一次


def create_app_icon() -> QIcon:
    """用代码画一个金色 ¥ 图标（托盘 / 窗口共用，免去外部图片资源）"""
    pixmap = QPixmap(64, 64)
    pixmap.fill(Qt.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.Antialiasing)
    painter.setPen(QPen(QColor("#FFC94D"), 3))
    painter.setBrush(QColor("#1E2026"))
    painter.drawRoundedRect(4, 4, 56, 56, 16, 16)
    font = painter.font()
    font.setBold(True)
    font.setPixelSize(34)
    painter.setFont(font)
    painter.setPen(QColor("#FFC94D"))
    painter.drawText(pixmap.rect(), int(Qt.AlignCenter), "¥")
    painter.end()
    return QIcon(pixmap)


class GradientLabel(QLabel):
    """带金色横向渐变的文字标签，用于显示收入金额"""

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.TextAntialiasing)
        gradient = QLinearGradient(0, 0, self.width(), 0)
        gradient.setColorAt(0.0, QColor("#FFE9A8"))
        gradient.setColorAt(0.5, QColor("#FFC94D"))
        gradient.setColorAt(1.0, QColor("#F09819"))
        painter.setPen(QPen(QBrush(gradient), 1))
        painter.setFont(self.font())
        painter.drawText(self.rect(), int(self.alignment()), self.text())


class EyeButton(QAbstractButton):
    """眼睛按钮：代码手绘图标，睁眼 = 显示薪资，闭眼 = 隐藏薪资

    悬停时图标变金色并显示淡金色圆形底，选中（隐藏）时呈闭眼 + 睫毛造型。
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setCheckable(True)
        self.setFixedSize(26, 26)
        self.setCursor(Qt.PointingHandCursor)

    def sizeHint(self):
        return QSize(26, 26)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        cx, cy = w / 2, h / 2

        # 悬停时给一个淡金色圆形底，更醒目、更精致
        hover = self.underMouse()
        if hover:
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(255, 201, 77, 46))
            p.drawEllipse(QPointF(cx, cy), 12, 12)

        color = QColor("#FFC94D") if hover else QColor("#AEB6C4")
        pen = QPen(color, 1.7)
        pen.setCapStyle(Qt.RoundCap)
        pen.setJoinStyle(Qt.RoundJoin)
        p.setPen(pen)

        if self.isChecked():
            # ── 闭眼（已隐藏）：下垂的弧线 + 三根小睫毛 ──
            path = QPainterPath()
            path.moveTo(cx - 6, cy - 1)
            path.quadTo(cx, cy + 4.5, cx + 6, cy - 1)
            p.drawPath(path)
            p.drawLine(QPointF(cx - 3.2, cy + 1.7), QPointF(cx - 4.6, cy + 3.9))
            p.drawLine(QPointF(cx, cy + 2.9), QPointF(cx, cy + 5.2))
            p.drawLine(QPointF(cx + 3.2, cy + 1.7), QPointF(cx + 4.6, cy + 3.9))
        else:
            # ── 睁眼（显示中）：杏仁形眼眶 + 瞳孔 + 高光 ──
            path = QPainterPath()
            path.moveTo(cx - 6.5, cy)
            path.quadTo(cx, cy - 6, cx + 6.5, cy)
            path.quadTo(cx, cy + 6, cx - 6.5, cy)
            p.drawPath(path)
            p.setBrush(color)
            p.drawEllipse(QPointF(cx, cy), 2.3, 2.3)
            p.setBrush(QColor("#FFFFFF"))
            p.drawEllipse(QPointF(cx + 0.9, cy - 0.9), 0.7, 0.7)


class MainWindow(QWidget):
    """主窗口：时钟卡片本体"""

    def __init__(self, config: dict):
        super().__init__()
        self.config = config
        self.calc = IncomeCalculator(config)
        self._drag_pos = None            # 拖动窗口时的按下位置
        self._tray_tip_shown = False     # “已最小化到托盘”只提示一次
        self._on_top = True
        self._quote_index = random.randrange(len(QUOTES))

        self._init_window()
        self._init_ui()
        self._init_tray()
        self._init_timers()
        self.apply_config()

    # ──────────────────── 初始化 ────────────────────

    def _init_window(self):
        self.setFixedSize(WINDOW_W, WINDOW_H)
        # 无边框 + 置顶 + 不占任务栏（Tool）+ 透明背景
        self.setWindowFlags(
            Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setWindowIcon(create_app_icon())
        # 默认停靠在主屏右上角
        geo = QApplication.primaryScreen().availableGeometry()
        self.move(geo.right() - WINDOW_W - 24, geo.top() + 24)

    def _init_ui(self):
        # 半透明圆角卡片（居中，四周留出阴影空间）
        card = QFrame(self)
        card.setObjectName("card")
        card.setFixedSize(CARD_W, CARD_H)
        card.move((WINDOW_W - CARD_W) // 2, (WINDOW_H - CARD_H) // 2)

        # 卡片外阴影，营造 macOS 小组件的悬浮感
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(22)
        shadow.setOffset(0, 6)
        shadow.setColor(QColor(0, 0, 0, 170))
        card.setGraphicsEffect(shadow)

        layout = QVBoxLayout(card)
        layout.setContentsMargins(18, 12, 18, 12)
        layout.setSpacing(5)

        # ── 第一行：大号等宽数字时钟 + 眼睛开关 + 渐变金色收入 ──
        row1 = QHBoxLayout()
        row1.setSpacing(8)
        self.clock_label = QLabel("00:00:00")
        self.clock_label.setObjectName("clockLabel")
        row1.addWidget(self.clock_label)
        row1.addStretch(1)

        # 眼睛按钮：切换薪资显示 / 隐藏（状态持久化到 config.json）
        self.eye_btn = EyeButton()
        self.eye_btn.setChecked(bool(self.config.get("hide_salary", False)))
        self.eye_btn.setToolTip("显示薪资" if self.eye_btn.isChecked() else "隐藏薪资")
        self.eye_btn.toggled.connect(self._on_toggle_salary)
        row1.addWidget(self.eye_btn, 0, Qt.AlignVCenter)

        right_box = QVBoxLayout()
        right_box.setSpacing(0)
        self.income_caption = QLabel("今日已赚")
        self.income_caption.setObjectName("incomeCaption")
        self.income_caption.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.income_label = GradientLabel("¥0.00")
        self.income_label.setObjectName("incomeLabel")
        self.income_label.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        right_box.addWidget(self.income_caption)
        right_box.addWidget(self.income_label)
        row1.addLayout(right_box)
        layout.addLayout(row1)

        # ── 第二行：下班倒计时 + 本月已赚 ──
        row2 = QHBoxLayout()
        self.countdown_label = QLabel("--:--:--")
        self.countdown_label.setObjectName("countdownLabel")
        self.month_label = QLabel("本月已赚 ¥0.00")
        self.month_label.setObjectName("monthLabel")
        row2.addWidget(self.countdown_label)
        row2.addStretch(1)
        row2.addWidget(self.month_label)
        layout.addLayout(row2)

        # ── 第三行：打工人语录 ──
        self.quote_label = QLabel("")
        self.quote_label.setObjectName("quoteLabel")
        self.quote_label.setToolTip("语录每 30 分钟自动轮换一条")
        layout.addWidget(self.quote_label)

    def _init_tray(self):
        self.tray = QSystemTrayIcon(create_app_icon(), self)
        self.tray.setToolTip("牛马时钟 · 时间就是金钱")
        self._tray_ok = QSystemTrayIcon.isSystemTrayAvailable()

        tray_menu = QMenu()
        act_show = tray_menu.addAction("显示 / 隐藏")
        act_show.triggered.connect(self._toggle_visibility)
        act_settings = tray_menu.addAction("设置…")
        act_settings.triggered.connect(self.open_settings)
        tray_menu.addSeparator()
        act_quit = tray_menu.addAction("退出")
        act_quit.triggered.connect(self._quit)
        self.tray.setContextMenu(tray_menu)
        # 双击托盘图标：显示 / 隐藏主窗口
        self.tray.activated.connect(self._on_tray_activated)

        if self._tray_ok:
            self.tray.show()

    def _init_timers(self):
        # 时钟 / 收入 / 倒计时刷新
        self.tick_timer = QTimer(self)
        self.tick_timer.timeout.connect(self._tick)
        self.tick_timer.start(500)
        # 语录轮换（30 分钟）
        self.quote_timer = QTimer(self)
        self.quote_timer.timeout.connect(self._next_quote)
        self.quote_timer.start(QUOTE_INTERVAL_MS)

    # ──────────────────── 界面刷新 ────────────────────

    def _tick(self):
        now = datetime.now()
        self.clock_label.setText(now.strftime("%H:%M:%S"))

        # 今日 / 本月已赚（受眼睛开关控制）
        self._refresh_income(now)

        # 上下班状态与倒计时
        if not self.calc.is_workday(now):
            self._set_status("休息中 · 周末愉快", "#8CE99A")
            return
        m = now_minutes(now)
        if m <= self.calc.work_start:
            self._set_status("休息中 · 未到上班时间", "#8CE99A")
        elif m >= self.calc.work_end:
            self._set_status("休息中 · 已下班", "#8CE99A")
        else:
            secs = int((self.calc.work_end - m) * 60)
            h, rest = divmod(secs, 3600)
            mi, s = divmod(rest, 60)
            self._set_status(f"距下班还剩 {h:02d}:{mi:02d}:{s:02d}", "#5EC8F2")

    def _refresh_income(self, now: datetime = None):
        """刷新今日 / 本月收入显示；眼睛闭着时金额打码、悬停不显示换算"""
        if now is None:
            now = datetime.now()
        if self.eye_btn.isChecked():
            self.income_label.setText("¥ ***.**")
            self.month_label.setText("本月已赚 ¥ ****")
            self.income_label.setToolTip("薪资已隐藏，点眼睛恢复显示")
        else:
            self.income_label.setText(f"¥{self.calc.today_earned(now):,.2f}")
            self.month_label.setText(f"本月已赚 ¥{self.calc.month_earned(now):,.2f}")
            self.income_label.setToolTip(
                f"每秒 ≈ ¥{self.calc.per_second:.4f}　"
                f"每分钟 ≈ ¥{self.calc.per_minute:.2f}　"
                f"每小时 ≈ ¥{self.calc.per_hour:.2f}")

    def _on_toggle_salary(self, hidden: bool):
        """眼睛开关：切换薪资显示 / 隐藏，并持久化到 config.json"""
        self.config["hide_salary"] = hidden
        save_config(self.config)
        self.eye_btn.setToolTip("显示薪资" if hidden else "隐藏薪资")
        self._refresh_income()

    def _set_status(self, text: str, color: str):
        self.countdown_label.setText(text)
        self.countdown_label.setStyleSheet(f"color: {color}; background: transparent;")

    def _next_quote(self):
        self._quote_index = (self._quote_index + 1) % len(QUOTES)
        self.quote_label.setText(f"「{QUOTES[self._quote_index]}」")

    # ──────────────────── 配置应用 ────────────────────

    def apply_config(self):
        """设置保存后调用：刷新收入计算与置顶状态"""
        self.calc.refresh(self.config)
        top = bool(self.config.get("always_on_top", True))
        if top != self._on_top:
            self._on_top = top
            self.setWindowFlag(Qt.WindowStaysOnTopHint, top)
            self.show()
        self._tick()
        self.quote_label.setText(f"「{QUOTES[self._quote_index]}」")

    def open_settings(self):
        dlg = SettingsDialog(self.config, self)
        if dlg.exec() == QDialog.Accepted:
            self.apply_config()

    # ──────────────────── 右键菜单 ────────────────────

    def contextMenuEvent(self, event):
        menu = QMenu(self)
        act_settings = menu.addAction("设置…")
        act_settings.triggered.connect(self.open_settings)

        act_top = menu.addAction("窗口置顶")
        act_top.setCheckable(True)
        act_top.setChecked(bool(self.config.get("always_on_top", True)))
        act_top.toggled.connect(self._toggle_on_top)

        act_auto = menu.addAction("开机自启")
        act_auto.setCheckable(True)
        act_auto.setChecked(bool(autostart.is_enabled() or self.config.get("autostart")))
        act_auto.toggled.connect(self._toggle_autostart)

        menu.addSeparator()
        if self._tray_ok:
            act_hide = menu.addAction("最小化到托盘")
            act_hide.triggered.connect(self.hide)
        act_quit = menu.addAction("退出")
        act_quit.triggered.connect(self._quit)
        menu.exec(event.globalPos())

    def _toggle_on_top(self, on: bool):
        self.config["always_on_top"] = on
        save_config(self.config)
        self.apply_config()

    def _toggle_autostart(self, on: bool):
        ok = autostart.enable() if on else autostart.disable()
        if ok:
            self.config["autostart"] = on
            save_config(self.config)
        else:
            QMessageBox.warning(self, "开机自启", "操作注册表失败，请检查权限。")

    # ──────────────────── 托盘 / 关闭 ────────────────────

    def _on_tray_activated(self, reason):
        if reason == QSystemTrayIcon.DoubleClick:
            self._toggle_visibility()

    def _toggle_visibility(self):
        if self.isVisible():
            self.hide()
        else:
            self.show()
            self.raise_()
            self.activateWindow()

    def closeEvent(self, event):
        """关闭 = 最小化到托盘；托盘不可用时才真正退出"""
        if self._tray_ok:
            event.ignore()
            self.hide()
            if not self._tray_tip_shown:
                self._tray_tip_shown = True
                self.tray.showMessage(
                    "牛马时钟",
                    "已最小化到托盘，双击托盘图标可恢复窗口。",
                    QSystemTrayIcon.Information, 3000)
        else:
            event.accept()

    def _quit(self):
        self.tray.hide()
        QApplication.quit()

    # ──────────────────── 拖动窗口 ────────────────────

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self._drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()

    def mouseMoveEvent(self, event):
        if self._drag_pos is not None and event.buttons() & Qt.LeftButton:
            self.move(event.globalPosition().toPoint() - self._drag_pos)

    def mouseReleaseEvent(self, event):
        self._drag_pos = None
