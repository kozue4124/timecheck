#!/bin/bash
# 勤務時間チェックシステム 起動スクリプト

echo "======================================"
echo "  勤務時間チェックシステム"
echo "======================================"
echo ""

# 依存パッケージのインストール確認
if ! python3 -c "import flask" 2>/dev/null; then
  echo "必要なパッケージをインストールします..."
  pip install -r requirements.txt
  echo ""
fi

echo "ブラウザで http://localhost:5000 を開いてください"
echo "終了するには Ctrl+C を押してください"
echo ""

python3 app.py
