import re
import pandas as pd
from datetime import time


def normalize_columns(df: pd.DataFrame, col_map: dict) -> pd.DataFrame:
    """列名を正規化してリネーム。col_map = {標準名: [候補リスト]}"""
    rename = {}
    df.columns = [str(c).strip() for c in df.columns]
    for std_name, candidates in col_map.items():
        for col in df.columns:
            if col in candidates or col.lower() in [c.lower() for c in candidates]:
                rename[col] = std_name
                break
    missing = [k for k in col_map if k not in rename.values()]
    if missing:
        raise ValueError(
            f"必要な列が見つかりませんでした: {missing}\n"
            f"ファイルの列名: {list(df.columns)}\n"
            "テンプレートファイルを参考に列名を確認してください。"
        )
    return df.rename(columns=rename)


def parse_time_value(val) -> time | None:
    """さまざまな形式の時刻文字列をtime型に変換"""
    if pd.isna(val) or str(val).strip() in ("", "nan", "-", "－"):
        return None
    s = str(val).strip()
    # HH:MM or HH:MM:SS
    m = re.match(r"^(\d{1,2})[:\uff1a](\d{2})(?:[:\uff1a]\d{2})?$", s)
    if m:
        return time(int(m.group(1)), int(m.group(2)))
    # HHMM (4-digit)
    m = re.match(r"^(\d{2})(\d{2})$", s)
    if m:
        return time(int(m.group(1)), int(m.group(2)))
    # Decimal hours like 9.5
    m = re.match(r"^(\d+)\.(\d+)$", s)
    if m:
        h = int(m.group(1))
        frac = float("0." + m.group(2))
        mins = round(frac * 60)
        return time(h, mins)
    return None
