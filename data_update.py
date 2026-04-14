import argparse
import shutil
from pathlib import Path

# --- 1. 配置與初始化 ---
BASE_DIR = Path(__file__).parent
RAW_DIR = BASE_DIR / "data" / "raw"
PROCESSED_DIR = BASE_DIR / "data" / "processed"
DB_DIR = BASE_DIR / "data" / "vector_db"

# --- 2. 核心功能函式 ---

def clean_text(text):
    """移除 HTML 標籤、頁首頁尾(簡單處理)與多餘空白"""
    import re
    text = re.sub(r'<[^>]+>', '', text)
    text = re.sub(r'\s+', ' ', text)
    return text.strip()

def process_raw_file(file_path: Path):
    """根據格式讀取文字內容"""
    if file_path.suffix.lower() == ".pdf":
        import fitz  # 延遲載入 PyMuPDF
        text = []
        with fitz.open(str(file_path)) as doc:
            for page in doc:
                text.append(page.get_text())
        return "\n".join(text)
    else:
        return file_path.read_text(encoding="utf-8", errors="ignore")

def chunk_text(text, size=500, overlap=50):
    """固定長度 + Overlap 策略"""
    chunks = []
    if len(text) <= size:
        return [text]
    for i in range(0, len(text), size - overlap):
        chunk = text[i : i + size]
        if len(chunk) > 10: 
            chunks.append(chunk)
    return chunks

# --- 3. 主程序邏輯 ---

def run_pipeline(rebuild=False):
    # 延遲載入重型套件
    import chromadb
    from sentence_transformers import SentenceTransformer
    
    # A. 冪等性處理 (Rebuild)
    if rebuild:
        print("🔄 [Rebuild] 清除舊資料中...")
        if PROCESSED_DIR.exists(): shutil.rmtree(PROCESSED_DIR)
        if DB_DIR.exists(): shutil.rmtree(DB_DIR)
    
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    
    # 初始化 Vector DB
    client = chromadb.PersistentClient(path=str(DB_DIR))
    collection = client.get_or_create_collection(name="wei_cs_notes")

    # B. 遍歷檔案與清理
    valid_exts = {'.pdf', '.md', '.txt', '.java', '.py', '.puml'}
    
    if not RAW_DIR.exists():
        RAW_DIR.mkdir(parents=True, exist_ok=True)
        print(f"📁 建立了空的資料目錄: {RAW_DIR}")

    for file_path in RAW_DIR.rglob("*"):
        if file_path.suffix.lower() not in valid_exts:
            continue
            
        output_txt = PROCESSED_DIR / f"{file_path.stem}.txt"
        
        if not rebuild and output_txt.exists():
            if output_txt.stat().st_mtime >= file_path.stat().st_mtime:
                print(f"⏩ 跳過清理: {file_path.name}")
                continue

        print(f"🔨 正在清理: {file_path.name}")
        text = process_raw_file(file_path)
        output_txt.write_text(clean_text(text), encoding="utf-8")

    # C. Chunking & Embedding & DB 寫入
    print("\n🚀 開始向量化與寫入資料庫...")
    # 推薦模型：支援中英文 (只初始化一次)
    MODEL = SentenceTransformer("paraphrase-multilingual-MiniLM-L12-v2")

    for txt_path in PROCESSED_DIR.glob("*.txt"):
        content = txt_path.read_text(encoding="utf-8")
        if not content.strip(): continue
        
        chunks = chunk_text(content)
        ids = [f"{txt_path.stem}_{i}" for i in range(len(chunks))]
        metadatas = [{"source": txt_path.name, "chunk_index": i} for i in range(len(chunks))]
        
        embeddings = MODEL.encode(chunks).tolist()
        
        collection.upsert(
            ids=ids,
            embeddings=embeddings,
            documents=chunks,
            metadatas=metadatas
        )
        print(f"✅ {txt_path.name}: {len(chunks)} chunks 寫入完成")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="AIASE2026 Data Update CLI")
    parser.add_argument("--rebuild", action="store_true", help="清空並重建所有索引")
    args = parser.parse_args()
    
    # 只有在真正要執行 pipeline 時才進入 run_pipeline
    run_pipeline(rebuild=args.rebuild)