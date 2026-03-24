import pdfplumber
import pandas as pd
import io
import re
from .common import parse_time_value

# PDFから勤怠テーブルを抽出する。
# 一般的な縦型テーブル形式（行 = 1レコード）と横型（社員ごとに行）の両方を試みる。


def parse_attendance_pdf(file_bytes: bytes) -> pd.DataFrame:
    rows = []
    with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
        for page in pdf.pages:
            tables = page.extract_tables()
            for table in tables:
                rows.extend(table)

    if not rows:
        raise ValueError(
            "PDFからテーブルデータを抽出できませんでした。\n"
            "スキャン画像PDFは非対応です。テキストデータが含まれるPDFを使用してください。"
        )

    # ヘッダー行を探す
    header_idx = _find_header_row(rows)
    if header_idx is None:
        raise ValueError(
            "PDFのテーブルヘッダーを認識できませんでした。\n"
            "列名に「氏名」「日付」「出勤」「退勤」などが含まれているか確認してください。"
        )

    header = [str(c).strip() if c else "" for c in rows[header_idx]]
    data_rows = rows[header_idx + 1:]

    df = pd.DataFrame(data_rows, columns=header)
    df = df.replace("", None).dropna(how="all")

    # 列マッピング
    col_map = _map_columns(df.columns.tolist())
    if not all(k in col_map for k in ["name", "date", "start", "end"]):
        raise ValueError(
            f"PDF列マッピング失敗。検出された列: {df.columns.tolist()}\n"
            "列名に「氏名」「日付」「出勤時刻」「退勤時刻」が必要です。"
        )

    df = df.rename(columns=col_map)
    df["start"] = df["start"].apply(parse_time_value)
    df["end"] = df["end"].apply(parse_time_value)
    df["date"] = pd.to_datetime(df["date"].astype(str), errors="coerce").dt.date
    return df[["name", "date", "start", "end"]].dropna(subset=["name", "date"])


def _find_header_row(rows: list) -> int | None:
    keywords = ["氏名", "名前", "従業員", "社員", "日付", "出勤", "退勤", "name", "date"]
    for i, row in enumerate(rows):
        row_text = " ".join(str(c) for c in row if c)
        matches = sum(1 for kw in keywords if kw in row_text)
        if matches >= 2:
            return i
    return None


def _map_columns(cols: list) -> dict:
    name_kw = ["氏名", "名前", "従業員名", "社員名", "スタッフ", "name", "employee"]
    date_kw = ["日付", "勤務日", "date"]
    start_kw = ["出勤時刻", "出勤", "開始", "打刻（出勤）", "start", "in"]
    end_kw = ["退勤時刻", "退勤", "終了", "打刻（退勤）", "end", "out"]

    mapping = {}
    for col in cols:
        c = str(col).strip()
        if any(kw in c for kw in name_kw) and "name" not in mapping.values():
            mapping[col] = "name"
        elif any(kw in c for kw in date_kw) and "date" not in mapping.values():
            mapping[col] = "date"
        elif any(kw in c for kw in start_kw) and "start" not in mapping.values():
            mapping[col] = "start"
        elif any(kw in c for kw in end_kw) and "end" not in mapping.values():
            mapping[col] = "end"
    return mapping
