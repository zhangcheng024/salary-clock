"""配置持久化：读写 config.json，并对非法配置做兜底校验，保证程序不崩溃"""
import json
import os
import re
import sys

# 打包成 exe 后，配置文件放在 exe 同目录；脚本模式放在项目根目录
if getattr(sys, "frozen", False):
    BASE_DIR = os.path.dirname(sys.executable)
else:
    BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

CONFIG_PATH = os.path.join(BASE_DIR, "config.json")

# 默认配置（所有非法输入最终都会回退到这里）
DEFAULT_CONFIG = {
    "monthly_salary": 10000.0,     # 月薪（税前）
    "work_days_per_month": 22,     # 每月工作天数
    "work_start": "09:00",          # 上班时间
    "work_end": "18:00",            # 下班时间
    "always_on_top": True,          # 窗口置顶
    "autostart": False,             # 开机自启
    "hide_salary": False,           # 隐藏薪资显示（眼睛开关）
}

# 严格校验 "HH:MM"（24 小时制，两位小时），保证字符串比较大小安全
_TIME_RE = re.compile(r"^([01]\d|2[0-3]):([0-5]\d)$")


def _valid_time(value) -> bool:
    """判断时间字符串是否为合法的 HH:MM"""
    return isinstance(value, str) and bool(_TIME_RE.match(value))


def sanitize(config: dict) -> dict:
    """逐项校验配置，任何非法值都回退默认值，永不抛异常"""
    clean = dict(DEFAULT_CONFIG)

    try:
        salary = float(config.get("monthly_salary"))
        if salary > 0:  # 0 / 负数视为非法
            clean["monthly_salary"] = salary
    except (TypeError, ValueError):
        pass

    try:
        days = int(config.get("work_days_per_month"))
        if 1 <= days <= 31:
            clean["work_days_per_month"] = days
    except (TypeError, ValueError):
        pass

    start = config.get("work_start")
    end = config.get("work_end")
    if _valid_time(start):
        clean["work_start"] = start
    if _valid_time(end):
        clean["work_end"] = end
    # 下班必须晚于上班，否则整组时间回退默认
    if clean["work_start"] >= clean["work_end"]:
        clean["work_start"] = DEFAULT_CONFIG["work_start"]
        clean["work_end"] = DEFAULT_CONFIG["work_end"]

    clean["always_on_top"] = bool(config.get("always_on_top", True))
    clean["autostart"] = bool(config.get("autostart", False))
    clean["hide_salary"] = bool(config.get("hide_salary", False))
    return clean


def load_config() -> tuple:
    """读取配置，返回 (config, 是否首次启动)"""
    if not os.path.exists(CONFIG_PATH):
        return dict(DEFAULT_CONFIG), True
    try:
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict):
            raise ValueError("配置必须是对象")
    except (OSError, json.JSONDecodeError, ValueError):
        # 配置文件损坏时不崩溃，使用默认值
        return dict(DEFAULT_CONFIG), False
    return sanitize(data), False


def save_config(config: dict) -> bool:
    """保存配置到 config.json"""
    try:
        with open(CONFIG_PATH, "w", encoding="utf-8") as f:
            json.dump(config, f, ensure_ascii=False, indent=2)
        return True
    except OSError:
        return False
