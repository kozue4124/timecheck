"""
勤務時間チェックシステム - メインアプリ
"""

import io
import os
import traceback

import pandas as pd
from flask import Flask, jsonify, render_template, request, send_file

from checker import check_violations, results_to_dataframe, summary_stats, violations_only
from parsers.csv_parser import parse_attendance_csv, parse_contract_csv
from parsers.excel_parser import parse_attendance_excel, parse_contract_excel
from parsers.pdf_parser import parse_attendance_pdf

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 16 * 1024 * 1024  # 16MB


def detect_and_parse_attendance(file_bytes: bytes, filename: str) -> pd.DataFrame:
    ext = os.path.splitext(filename)[1].lower()
    if ext == ".csv":
        return parse_attendance_csv(file_bytes)
    elif ext in (".xlsx", ".xls"):
        return parse_attendance_excel(file_bytes)
    elif ext == ".pdf":
        return parse_attendance_pdf(file_bytes)
    else:
        raise ValueError(f"非対応のファイル形式です: {ext}\nCSV、Excel（.xlsx/.xls）、PDFを使用してください。")


def detect_and_parse_contract(file_bytes: bytes, filename: str) -> pd.DataFrame:
    ext = os.path.splitext(filename)[1].lower()
    if ext == ".csv":
        return parse_contract_csv(file_bytes)
    elif ext in (".xlsx", ".xls"):
        return parse_contract_excel(file_bytes)
    else:
        raise ValueError(f"契約ファイルはCSVまたはExcel形式を使用してください: {ext}")


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/check", methods=["POST"])
def api_check():
    try:
        attendance_file = request.files.get("attendance")
        contract_file = request.files.get("contract")
        tolerance = int(request.form.get("tolerance", 0))
        show_all = request.form.get("show_all", "false").lower() == "true"

        if not attendance_file:
            return jsonify({"error": "勤怠ファイルがアップロードされていません。"}), 400
        if not contract_file:
            return jsonify({"error": "契約時刻ファイルがアップロードされていません。"}), 400

        att_bytes = attendance_file.read()
        con_bytes = contract_file.read()

        attendance_df = detect_and_parse_attendance(att_bytes, attendance_file.filename)
        contract_df = detect_and_parse_contract(con_bytes, contract_file.filename)

        if attendance_df.empty:
            return jsonify({"error": "勤怠ファイルにデータがありませんでした。"}), 400
        if contract_df.empty:
            return jsonify({"error": "契約ファイルにデータがありませんでした。"}), 400

        results = check_violations(attendance_df, contract_df, tolerance_minutes=tolerance)

        if not results:
            return jsonify({"error": "マッチする従業員データがありませんでした。\n勤怠ファイルと契約ファイルの従業員名が一致しているか確認してください。"}), 400

        display_results = results if show_all else violations_only(results)
        stats = summary_stats(results)

        rows = [v.to_dict() for v in display_results]

        return jsonify({
            "rows": rows,
            "stats": stats,
            "total_records": len(attendance_df),
        })

    except ValueError as e:
        return jsonify({"error": str(e)}), 400
    except Exception as e:
        app.logger.error(traceback.format_exc())
        return jsonify({"error": f"予期しないエラーが発生しました:\n{str(e)}"}), 500


@app.route("/api/export", methods=["POST"])
def api_export():
    try:
        attendance_file = request.files.get("attendance")
        contract_file = request.files.get("contract")
        tolerance = int(request.form.get("tolerance", 0))
        show_all = request.form.get("show_all", "false").lower() == "true"

        att_bytes = attendance_file.read()
        con_bytes = contract_file.read()

        attendance_df = detect_and_parse_attendance(att_bytes, attendance_file.filename)
        contract_df = detect_and_parse_contract(con_bytes, contract_file.filename)

        results = check_violations(attendance_df, contract_df, tolerance_minutes=tolerance)
        display_results = results if show_all else violations_only(results)

        df = results_to_dataframe(display_results)
        stats = summary_stats(results)

        output = io.BytesIO()
        with pd.ExcelWriter(output, engine="xlsxwriter") as writer:
            df.to_excel(writer, index=False, sheet_name="チェック結果")

            # サマリーシート
            summary_data = {
                "項目": ["チェック対象レコード数", "違反あり", "早出", "残業", "問題なし"],
                "件数": [
                    stats["total"],
                    stats["violation_count"],
                    stats["early_count"],
                    stats["overtime_count"],
                    stats["clean_count"],
                ],
            }
            pd.DataFrame(summary_data).to_excel(writer, index=False, sheet_name="サマリー")

            # 書式調整
            workbook = writer.book
            worksheet = writer.sheets["チェック結果"]
            header_fmt = workbook.add_format({"bold": True, "bg_color": "#4472C4", "font_color": "white", "border": 1})
            violation_fmt = workbook.add_format({"bg_color": "#FFE0E0"})
            ok_fmt = workbook.add_format({"bg_color": "#E8F5E9"})

            for col_num, col_name in enumerate(df.columns):
                worksheet.write(0, col_num, col_name, header_fmt)
                worksheet.set_column(col_num, col_num, max(12, len(col_name) * 2))

            for row_num, row in df.iterrows():
                fmt = violation_fmt if "違反" in str(row.get("ステータス", "")) else ok_fmt
                for col_num in range(len(df.columns)):
                    worksheet.write(row_num + 1, col_num, row.iloc[col_num], fmt)

        output.seek(0)
        return send_file(
            output,
            mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            as_attachment=True,
            download_name="勤務時間チェック結果.xlsx",
        )

    except Exception as e:
        app.logger.error(traceback.format_exc())
        return jsonify({"error": str(e)}), 500


@app.route("/api/template/<template_type>")
def download_template(template_type: str):
    if template_type == "attendance":
        data = {
            "従業員名": ["山田太郎", "鈴木花子", "田中一郎"],
            "日付": ["2024/04/01", "2024/04/01", "2024/04/01"],
            "出勤時刻": ["08:45", "09:05", "09:00"],
            "退勤時刻": ["18:30", "18:00", "19:15"],
        }
        filename = "勤怠データ_テンプレート.xlsx"
    elif template_type == "contract":
        data = {
            "従業員名": ["山田太郎", "鈴木花子", "田中一郎"],
            "契約出勤時刻": ["09:00", "09:00", "09:00"],
            "契約退勤時刻": ["18:00", "18:00", "18:00"],
        }
        filename = "契約時刻_テンプレート.xlsx"
    else:
        return jsonify({"error": "不明なテンプレートタイプです"}), 404

    df = pd.DataFrame(data)
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine="xlsxwriter") as writer:
        df.to_excel(writer, index=False, sheet_name="Sheet1")
        workbook = writer.book
        worksheet = writer.sheets["Sheet1"]
        header_fmt = workbook.add_format({"bold": True, "bg_color": "#4472C4", "font_color": "white"})
        for col_num, col_name in enumerate(df.columns):
            worksheet.write(0, col_num, col_name, header_fmt)
            worksheet.set_column(col_num, col_num, 20)

    output.seek(0)
    return send_file(
        output,
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        as_attachment=True,
        download_name=filename,
    )


if __name__ == "__main__":
    print("=" * 50)
    print("  勤務時間チェックシステム 起動中...")
    print("  ブラウザで http://localhost:5000 を開いてください")
    print("=" * 50)
    app.run(debug=False, host="0.0.0.0", port=5000)
