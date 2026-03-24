"""
サンプルファイル生成スクリプト
"""
import pandas as pd
import os

os.makedirs("samples", exist_ok=True)

# 勤怠データ（CSV）
attendance_data = {
    "従業員名": ["山田太郎", "山田太郎", "鈴木花子", "鈴木花子", "田中一郎", "田中一郎", "佐藤美咲", "佐藤美咲"],
    "日付":    ["2024/04/01", "2024/04/02", "2024/04/01", "2024/04/02", "2024/04/01", "2024/04/02", "2024/04/01", "2024/04/02"],
    "出勤時刻": ["08:45", "09:00", "09:05", "08:50", "09:00", "09:00", "08:30", "09:00"],
    "退勤時刻": ["18:30", "18:00", "18:00", "19:15", "18:00", "17:45", "18:00", "20:00"],
}
att_df = pd.DataFrame(attendance_data)
att_df.to_csv("samples/勤怠データ_サンプル.csv", index=False, encoding="utf-8-sig")

# 勤怠データ（Excel）
with pd.ExcelWriter("samples/勤怠データ_サンプル.xlsx", engine="openpyxl") as writer:
    att_df.to_excel(writer, index=False, sheet_name="勤怠")

# 契約時刻データ（CSV）
contract_data = {
    "従業員名":     ["山田太郎", "鈴木花子", "田中一郎", "佐藤美咲"],
    "契約出勤時刻": ["09:00", "09:00", "09:00", "09:00"],
    "契約退勤時刻": ["18:00", "18:00", "18:00", "18:00"],
}
con_df = pd.DataFrame(contract_data)
con_df.to_csv("samples/契約時刻_サンプル.csv", index=False, encoding="utf-8-sig")

# 契約時刻データ（Excel）
with pd.ExcelWriter("samples/契約時刻_サンプル.xlsx", engine="openpyxl") as writer:
    con_df.to_excel(writer, index=False, sheet_name="契約")

print("サンプルファイルを samples/ に生成しました。")
