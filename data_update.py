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
    if file_path.suffix.lower() == ".pdf":
        import fitz  # PyMuPDF
        from litellm import completion 
        import base64
        import time # 導入時間模組
        
        print(f"👁️ 正在使用 Gemini 視覺辨識讀取手寫筆記: {file_path.name}...")
        
        text_content = []
        with fitz.open(str(file_path)) as doc:
            for page_index, page in enumerate(doc):
                # 1. 渲染圖片
                pix = page.get_pixmap(matrix=fitz.Matrix(2, 2))
                img_data = pix.tobytes("png")
                encoded_image = base64.b64encode(img_data).decode('utf-8')
                
                # 2. 呼叫 Gemini
                try:
                    response = completion(
                        model="gemini/gemini-2.5-flash",
                        messages=[{
                            "role": "user",
                            "content": [
                                {"type": "text", "text": "你是一位資工考研專家。請精準辨識這張手寫筆記圖片中的所有文字內容，包含公式、代碼、設計圖的描述。請以結構化的 Markdown 格式輸出。"},
                                {
                                    "type": "image_url",
                                    "image_url": {"url": f"data:image/png;base64,{encoded_image}"}
                                }
                            ]
                        }]
                    )
                    page_text = response.choices[0].message.content
                    text_content.append(f"--- Page {page_index + 1} ---\n{page_text}")
                    print(f"  ✅ 已完成第 {page_index + 1} 頁辨識")
                    
                    # 💡 建議：每頁辨識完停 1 秒，保護你的 API 額度不被 Rate Limit
                    time.sleep(1) 
                    
                except Exception as e:
                    print(f"  ❌ 第 {page_index + 1} 頁辨識失敗: {e}")
                    text_content.append(f"--- Page {page_index + 1} --- [辨識失敗]")
                
        return "\n\n".join(text_content)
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