import chromadb
from pathlib import Path

# 指向你 data_update.py 裡設定的資料庫路徑
DB_DIR = Path("data/vector_db")

def inspect():
    if not DB_DIR.exists():
        print("❌ 找不到資料庫目錄，請先執行 python data_update.py")
        return

    # 連接資料庫
    client = chromadb.PersistentClient(path=str(DB_DIR))
    
    # 取得 Collection (名稱要跟 data_update.py 一致)
    try:
        collection = client.get_collection(name="wei_cs_notes")
    except Exception:
        print("❌ 找不到名為 'wei_cs_notes' 的 Collection")
        return

    # 1. 檢查總數
    count = collection.count()
    print(f"📊 目前資料庫中總共有 {count} 個 Chunks")

    if count > 0:
        # 2. 撈出前 3 筆資料來看看 Chunk 成果
        results = collection.get(
            where={"source": "111台大數學.txt"},
            limit=1
        )
        print(results['documents'])

        print("\n🔍 --- 前 3 筆 Chunk 預覽 ---")
        for i in range(len(results['ids'])):
            print(f"ID: {results['ids'][i]}")
            print(f"來源: {results['metadatas'][i]['source']}")
            print(f"內容節錄: {results['documents'][i][:100]}...") # 只印前100字
            print("-" * 30)

    all_metadatas = collection.get(include=['metadatas'])['metadatas']
    distinct_sources = set([m['source'] for m in all_metadatas])
    print(f"📊 資料庫內實際存在的檔案數：{len(distinct_sources)}")
    print(f"📄 檔案清單：{distinct_sources}")

if __name__ == "__main__":
    inspect()