"""
勤務時間チェックロジック
契約時刻と実際の出退勤時刻を比較し、逸脱レコードを返す。
"""

from datetime import time, datetime, date
import pandas as pd
from dataclasses import dataclass, field


@dataclass
class Violation:
    name: str
    date: date
    contracted_start: time | None
    contracted_end: time | None
    actual_start: time | None
    actual_end: time | None
    violations: list[str] = field(default_factory=list)

    @property
    def has_violation(self) -> bool:
        return len(self.violations) > 0

    def to_dict(self) -> dict:
        def fmt(t):
            return t.strftime("%H:%M") if t else "―"

        return {
            "従業員名": self.name,
            "日付": self.date.strftime("%Y/%m/%d") if self.date else "―",
            "契約出勤時刻": fmt(self.contracted_start),
            "契約退勤時刻": fmt(self.contracted_end),
            "実際の出勤時刻": fmt(self.actual_start),
            "実際の退勤時刻": fmt(self.actual_end),
            "違反内容": " / ".join(self.violations) if self.violations else "問題なし",
            "ステータス": "⚠ 違反あり" if self.violations else "✓ 正常",
        }


def check_violations(
    attendance_df: pd.DataFrame,
    contract_df: pd.DataFrame,
    tolerance_minutes: int = 0,
) -> list[Violation]:
    """
    attendance_df: columns = [name, date, start, end]
    contract_df:   columns = [name, start, end]
    tolerance_minutes: 許容誤差（分）
    """
    # 契約をdictに変換 {name: (start, end)}
    contracts = {}
    for _, row in contract_df.iterrows():
        name = str(row["name"]).strip()
        contracts[name] = (row["start"], row["end"])

    results = []
    for _, row in attendance_df.iterrows():
        name = str(row["name"]).strip()
        actual_start = row.get("start")
        actual_end = row.get("end")
        rec_date = row.get("date")

        if name not in contracts:
            # 契約データなし → スキップ（未登録従業員）
            continue

        c_start, c_end = contracts[name]

        v = Violation(
            name=name,
            date=rec_date,
            contracted_start=c_start,
            contracted_end=c_end,
            actual_start=actual_start,
            actual_end=actual_end,
        )

        tol = tolerance_minutes

        # 出勤時刻チェック
        if actual_start and c_start:
            if _time_diff_minutes(actual_start, c_start) < -tol:
                diff = abs(_time_diff_minutes(actual_start, c_start))
                v.violations.append(f"早出（{diff}分前出勤）")

        # 退勤時刻チェック
        if actual_end and c_end:
            if _time_diff_minutes(actual_end, c_end) > tol:
                diff = _time_diff_minutes(actual_end, c_end)
                v.violations.append(f"残業（{diff}分超過）")

        results.append(v)

    return results


def _time_diff_minutes(t1: time, t2: time) -> int:
    """t1 - t2 の差を分で返す（正 = t1が後、負 = t1が前）"""
    m1 = t1.hour * 60 + t1.minute
    m2 = t2.hour * 60 + t2.minute
    return m1 - m2


def results_to_dataframe(results: list[Violation]) -> pd.DataFrame:
    return pd.DataFrame([v.to_dict() for v in results])


def violations_only(results: list[Violation]) -> list[Violation]:
    return [v for v in results if v.has_violation]


def summary_stats(results: list[Violation]) -> dict:
    total = len(results)
    violation_count = sum(1 for v in results if v.has_violation)
    early_count = sum(1 for v in results if any("早出" in x for x in v.violations))
    overtime_count = sum(1 for v in results if any("残業" in x for x in v.violations))

    return {
        "total": total,
        "violation_count": violation_count,
        "early_count": early_count,
        "overtime_count": overtime_count,
        "clean_count": total - violation_count,
    }
