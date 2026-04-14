#!/bin/bash
echo "🚀 開始本地模擬 CI 測試..."

# 1. 檢查檔案存在
echo "檢查必要檔案..."
test -f data_update.py || echo "❌ 缺少 data_update.py"
test -f rag_query.py || echo "❌ 缺少 rag_query.py"
test -f requirements.txt || echo "❌ 缺少 requirements.txt"
test -f .env.example || echo "❌ 缺少 .env.example"

# 2. 檢查資料夾檔案數
echo "檢查 data/ 目錄檔案數..."
if [ -d data ]; then
    count=$(find data -type f | wc -l)
    if [ $count -ge 5 ]; then
        echo "✅ data/ 目錄有 $count 個檔案"
    else
        echo "❌ data/ 檔案不足 5 個 (目前: $count)"
    fi
else
    echo "❌ 找不到 data/ 目錄"
fi

# 3. 檢查 .env.example 安全性
echo "檢查 .env.example 是否包含疑似 API Key..."
if grep -qE "[A-Za-z0-9]{40,}" .env.example; then
    echo "❌ .env.example 包含過長的字串，可能會被扣分！"
else
    echo "✅ .env.example 看起來很安全"
fi

# 4. 模擬 3.10 環境安裝測試 (選做，需有 python3.10)
python3.10 -m venv test_env && source test_env/bin/activate && pip install -r requirements.txt

# 5. 測試 --help 指令
echo "測試 CLI --help 回應速度與正確性..."
time python data_update.py --help > /dev/null
if [ $? -eq 0 ]; then echo "✅ data_update.py --help 成功"; fi

time python rag_query.py --help > /dev/null
if [ $? -eq 0 ]; then echo "✅ rag_query.py --help 成功"; fi

echo "🏁 測試結束！"