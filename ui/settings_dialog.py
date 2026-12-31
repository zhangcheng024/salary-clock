"""设置窗口：月薪 / 工作天数 / 上下班时间 / 开机自启，含非法输入校验"""
import re

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox, QDialog, QFormLayout, QHBoxLayout, QLabel, QLineEdit,
    QMessageBox, QPushButton, QVBoxLayout, QWidget,
)

from core import autostart
from core.config import DEFAULT_CONFIG, save_config

# 严格校验 "HH:MM"（24 小时制，两位小时）
_TIME_RE = re.compile(r"^([01]\d|2[0-3]):([0-5]\d)$")


class TimePicker(QWidget):
    """时间选择器：可直接输入 HH:MM，右侧醒目的 ▲/▼ 按钮每次 ±15 分钟

    用两个大号金色按钮替代 QTimeEdit 原生小箭头，一眼就能看到、好点。
    """

    STEP = 15  # 每次点击调整的分钟数
    changed = Signal()  # 时间变化时通知外界刷新

    def __init__(self, text: str, parent=None):
        super().__init__(parent)
        self._minutes = self._parse(text)  # 始终保存合法值

        self.edit = QLineEdit(self.time_text())
        self.edit.setObjectName("timeEdit")
        self.edit.setMaxLength(5)
        self.edit.setAlignment(Qt.AlignCenter)
        self.edit.setToolTip("可以直接输入 HH:MM，或点右侧按钮调整")
        # 失焦时校验：非法输入回退到上一次的合法值
        self.edit.editingFinished.connect(self._on_editing_finished)

        # ▲ 加 15 分钟 / ▼ 减 15 分钟（跨 0 点自动回绕）
        self.btn_up = QPushButton("▲")
        self.btn_up.setObjectName("stepUpButton")
        self.btn_up.setToolTip("加 15 分钟")
        self.btn_up.clicked.connect(lambda: self._step(self.STEP))
        self.btn_down = QPushButton("▼")
        self.btn_down.setObjectName("stepDownButton")
        self.btn_down.setToolTip("减 15 分钟")
        self.btn_down.clicked.connect(lambda: self._step(-self.STEP))

        btns = QVBoxLayout()
        btns.setContentsMargins(0, 0, 0, 0)
        btns.setSpacing(2)
        btns.addWidget(self.btn_up)
        btns.addWidget(self.btn_down)

        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(6)
        row.addWidget(self.edit, 1)
        row.addLayout(btns)

    # ──────────────── 对外接口 ────────────────

    @staticmethod
    def _parse(text) -> int:
        """解析 'HH:MM' 为当天分钟数，非法回退 0 点"""
        m = _TIME_RE.match(str(text or "").strip())
        return int(m.group(1)) * 60 + int(m.group(2)) if m else 0

    def minutes(self) -> int:
        return self._minutes

    def time_text(self) -> str:
        return f"{self._minutes // 60:02d}:{self._minutes % 60:02d}"

    def set_time(self, text: str):
        self._minutes = self._parse(text)
        self.edit.setText(self.time_text())

    # ──────────────── 内部逻辑 ────────────────

    def _step(self, delta: int):
        self._minutes = (self._minutes + delta) % (24 * 60)
        self.edit.setText(self.time_text())
        self.changed.emit()

    def _on_editing_finished(self):
        text = self.edit.text().strip()
        if _TIME_RE.match(text):
            self._minutes = self._parse(text)
            self.changed.emit()
        else:
            # 非法格式（如 25:70、abc）：回退到上一次合法值
            self.edit.setText(self.time_text())


class NumberPicker(QWidget):
    """数字选择器：可直接输入整数，右侧醒目的金色 ▲/▼ 按钮每次 ±1

    和 TimePicker 同款样式，替代 QSpinBox 原生的小箭头。
    """

    changed = Signal()  # 数值变化时通知外界刷新

    def __init__(self, value: int, minimum: int = 1, maximum: int = 31, parent=None):
        super().__init__(parent)
        self.minimum = minimum
        self.maximum = maximum
        self._value = min(max(int(value), minimum), maximum)

        self.edit = QLineEdit(str(self._value))
        self.edit.setObjectName("stepField")
        self.edit.setAlignment(Qt.AlignCenter)
        self.edit.setToolTip("可以直接输入数字，或点右侧按钮调整")
        # 失焦时校验：非法 / 越界输入回退到上一次的合法值
        self.edit.editingFinished.connect(self._on_editing_finished)

        # ▲ 加 1 / ▼ 减 1（自动限制在范围内）
        self.btn_up = QPushButton("▲")
        self.btn_up.setObjectName("stepUpButton")
        self.btn_up.setToolTip("加 1")
        self.btn_up.clicked.connect(lambda: self._step(1))
        self.btn_down = QPushButton("▼")
        self.btn_down.setObjectName("stepDownButton")
        self.btn_down.setToolTip("减 1")
        self.btn_down.clicked.connect(lambda: self._step(-1))

        btns = QVBoxLayout()
        btns.setContentsMargins(0, 0, 0, 0)
        btns.setSpacing(2)
        btns.addWidget(self.btn_up)
        btns.addWidget(self.btn_down)

        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(6)
        row.addWidget(self.edit, 1)
        row.addLayout(btns)

    # ──────────────── 对外接口 ────────────────

    def value(self) -> int:
        return self._value

    def set_value(self, value: int):
        self._value = min(max(int(value), self.minimum), self.maximum)
        self.edit.setText(str(self._value))

    # ──────────────── 内部逻辑 ────────────────

    def _step(self, delta: int):
        self.set_value(self._value + delta)
        self.changed.emit()

    def _on_editing_finished(self):
        try:
            v = int(self.edit.text().strip())
        except ValueError:
            v = None
        if v is not None and self.minimum <= v <= self.maximum:
            self._value = v
            self.changed.emit()
        else:
            # 非法 / 越界：回退到上一次合法值
            self.edit.setText(str(self._value))


class SettingsDialog(QDialog):
    """所有修改在点击“保存”时生效；非法输入会提示并回退默认值"""

    def __init__(self, config: dict, parent=None):
        super().__init__(parent)
        self.config = config
        self.setWindowTitle("牛马时钟 · 设置")
        self.setFixedWidth(400)

        root = QVBoxLayout(self)
        root.setContentsMargins(24, 24, 24, 24)
        root.setSpacing(14)

        form = QFormLayout()
        form.setSpacing(12)

        # 月薪（税前）
        self.ed_salary = QLineEdit()
        self.ed_salary.setPlaceholderText("例如 10000（必须大于 0）")
        self.ed_salary.setText(f"{float(config.get('monthly_salary', 10000)):g}")
        form.addRow("月薪（税前，¥）", self.ed_salary)

        # 每月工作天数（金色 ▲/▼ 按钮每次 ±1，也可直接输入）
        self.days_picker = NumberPicker(config.get("work_days_per_month", 22), 1, 31)
        form.addRow("每月工作天数", self.days_picker)

        # 上班 / 下班时间（▲▼ 按钮每次 ±15 分钟，也可直接输入）
        self.start_picker = TimePicker(config.get("work_start", "09:00"))
        self.end_picker = TimePicker(config.get("work_end", "18:00"))
        form.addRow("上班时间", self.start_picker)
        form.addRow("下班时间", self.end_picker)
        root.addLayout(form)

        # 开机自启
        self.ck_auto = QCheckBox("开机自动启动牛马时钟")
        self.ck_auto.setChecked(bool(autostart.is_enabled() or config.get("autostart")))
        self.ck_auto.setToolTip("勾选后程序会复制到 %APPDATA%\\牛马时钟\\ 并写入注册表启动项")
        root.addWidget(self.ck_auto)

        # 实时换算摘要
        self.summary = QLabel("")
        self.summary.setObjectName("summaryLabel")
        self.summary.setWordWrap(True)
        root.addWidget(self.summary)
        root.addStretch(1)

        # 按钮区
        btns = QHBoxLayout()
        self.btn_save = QPushButton("保存")
        self.btn_save.setObjectName("primaryButton")
        self.btn_save.clicked.connect(self._on_save)
        self.btn_cancel = QPushButton("取消")
        self.btn_cancel.setObjectName("ghostButton")
        self.btn_cancel.clicked.connect(self.reject)
        btns.addStretch(1)
        btns.addWidget(self.btn_cancel)
        btns.addWidget(self.btn_save)
        root.addLayout(btns)

        # 输入变化时实时刷新换算摘要
        self.ed_salary.textChanged.connect(self._update_summary)
        self.days_picker.changed.connect(self._update_summary)
        self.start_picker.changed.connect(self._update_summary)
        self.end_picker.changed.connect(self._update_summary)
        self._update_summary()

    def _daily_seconds(self) -> float:
        """当前输入对应的每日计薪秒数 =（下班 - 上班）× 60"""
        return (self.end_picker.minutes() - self.start_picker.minutes()) * 60

    def _update_summary(self):
        """根据当前输入实时显示每秒 / 每分钟 / 每天的换算"""
        try:
            salary = float(self.ed_salary.text().strip())
        except ValueError:
            salary = 0.0
        daily_seconds = self._daily_seconds()
        if salary <= 0 or daily_seconds <= 0:
            self.summary.setText("输入合法月薪和上下班时间后，这里会显示每秒 / 每分钟 / 每天的换算。")
            return
        per_second = salary / (self.days_picker.value() * daily_seconds)
        per_day = per_second * daily_seconds
        self.summary.setText(
            f"换算：每秒 ≈ ¥{per_second:.4f}　每分钟 ≈ ¥{per_second * 60:.2f}"
            f"　每天 ≈ ¥{per_day:.2f}"
        )

    def _on_save(self):
        # ── 月薪校验：非法 / 0 / 负数时提示并回退默认值 ──
        try:
            salary = float(self.ed_salary.text().strip())
        except ValueError:
            salary = 0.0
        if salary <= 0:
            QMessageBox.warning(
                self, "输入有误",
                "月薪必须为大于 0 的数字，已回退默认值 10000，请确认后再保存。")
            self.ed_salary.setText(f"{DEFAULT_CONFIG['monthly_salary']:g}")
            return

        # ── 时间校验：下班必须晚于上班 ──
        if self.start_picker.minutes() >= self.end_picker.minutes():
            QMessageBox.warning(
                self, "时间有误",
                "下班时间必须晚于上班时间，已回退默认 18:00，请确认后再保存。")
            self.end_picker.set_time("18:00")
            self._update_summary()
            return

        new_cfg = {
            "monthly_salary": salary,
            "work_days_per_month": self.days_picker.value(),
            "work_start": self.start_picker.time_text(),
            "work_end": self.end_picker.time_text(),
            "always_on_top": bool(self.config.get("always_on_top", True)),
        }

        # ── 开机自启：操作注册表，失败时提示且不保存该状态 ──
        if self.ck_auto.isChecked() and not autostart.is_enabled():
            if not autostart.enable():
                QMessageBox.warning(
                    self, "开机自启失败",
                    "复制程序或写入注册表失败，请检查权限后重试。")
                self.ck_auto.setChecked(False)
        elif not self.ck_auto.isChecked() and autostart.is_enabled():
            autostart.disable()
        new_cfg["autostart"] = self.ck_auto.isChecked()

        self.config.update(new_cfg)
        save_config(self.config)
        self.accept()
