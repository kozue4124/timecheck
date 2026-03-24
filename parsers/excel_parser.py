import pandas as pd
import io
from .common import normalize_columns, parse_time_value

ATTENDANCE_COLS = {
    "name": ["従業員名", "氏名", "名前", "社員名", "スタッフ名", "name", "employee"],
    "date": ["日付", "勤務日", "date", "日"],
    "start": ["出勤時刻", "出勤", "開始時刻", "開始", "打刻（出勤）", "start", "clock_in", "in"],
    "end": ["退勤時刻", "退勤", "終了時刻", "終了", "打刻（退勤）", "end", "clock_out", "out"],
}

CONTRACT_COLS = {
    "name": ["従業員名", "氏名", "名前", "社員名", "スタッフ名", "name", "employee"],
    "start": ["契約出勤時刻", "契約開始", "所定開始", "開始時刻（契約）", "contract_start", "start"],
    "end": ["契約退勤時刻", "契約終了", "所定終了", "終了時刻（契約）", "contract_end", "end"],
}


def _read_excel(file_bytes: bytes) -> pd.DataFrame:
    for engine in ["openpyxl", "xlrd"]:
        try:
            return pd.read_excel(io.BytesIO(file_bytes), dtype=str, engine=engine)
        except Exception:
            continue
    raise ValueError("Excelファイルを読み込めませんでした。.xlsx または .xls 形式を使用してください。")


def parse_attendance_excel(file_bytes: bytes) -> pd.DataFrame:
    df = _read_excel(file_bytes)
    df = normalize_columns(df, ATTENDANCE_COLS)
    df["start"] = df["start"].apply(parse_time_value)
    df["end"] = df["end"].apply(parse_time_value)
    df["date"] = pd.to_datetime(df["date"], errors="coerce").dt.date
    return df[["name", "date", "start", "end"]].dropna(subset=["name", "date"])


def parse_contract_excel(file_bytes: bytes) -> pd.DataFrame:
    df = _read_excel(file_bytes)
    df = normalize_columns(df, CONTRACT_COLS)
    df["start"] = df["start"].apply(parse_time_value)
    df["end"] = df["end"].apply(parse_time_value)
    return df[["name", "start", "end"]].dropna(subset=["name"])
