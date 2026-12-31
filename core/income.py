"""收入计算：把月薪按上下班时间差实时换算成每秒 / 每分钟 / 每天的收入"""
from datetime import date, datetime


def _hm_to_minutes(text: str) -> int:
    """'09:00' → 540（当天分钟数）"""
    h, m = text.split(":")
    return int(h) * 60 + int(m)


def now_minutes(now: datetime) -> float:
    """当前时刻的当天分钟数（含秒的小数）"""
    return now.hour * 60 + now.minute + now.second / 60


class IncomeCalculator:
    """根据配置实时计算收入，配置变化时调用 refresh() 即可"""

    def __init__(self, config: dict):
        self.refresh(config)

    def refresh(self, config: dict):
        self.monthly_salary = float(config.get("monthly_salary", 0) or 0)
        self.work_days_per_month = int(config.get("work_days_per_month", 22))
        self.work_start = _hm_to_minutes(config.get("work_start", "09:00"))
        self.work_end = _hm_to_minutes(config.get("work_end", "18:00"))

        # 每日计薪时长 = 下班时间 - 上班时间（含午休，简单直接）
        self.daily_seconds = (self.work_end - self.work_start) * 60
        # 每月计薪总秒数 = 工作天数 × 每日计薪秒数
        total_seconds = self.work_days_per_month * self.daily_seconds
        self.per_second = self.monthly_salary / total_seconds if total_seconds > 0 else 0.0
        self.per_minute = self.per_second * 60
        self.per_hour = self.per_second * 3600
        self.per_day = self.per_second * self.daily_seconds

    @staticmethod
    def is_workday(now: datetime) -> bool:
        """周一 ~ 周五视为工作日"""
        return now.weekday() < 5

    def work_seconds_today(self, now: datetime) -> float:
        """今天已过去的计薪秒数：周末为 0；不超过当日总时长"""
        if not self.is_workday(now):
            return 0.0
        m = now_minutes(now)
        if m <= self.work_start:
            return 0.0
        elapsed = (m - self.work_start) * 60
        return min(elapsed, self.daily_seconds)

    def today_earned(self, now: datetime) -> float:
        """今日已赚"""
        return self.work_seconds_today(now) * self.per_second

    def month_earned(self, now: datetime) -> float:
        """本月已赚 = 已过完的工作日 × 日薪 + 今日已赚"""
        completed = sum(
            1 for d in range(1, now.day)
            if date(now.year, now.month, d).weekday() < 5
        )
        return completed * self.per_day + self.today_earned(now)
