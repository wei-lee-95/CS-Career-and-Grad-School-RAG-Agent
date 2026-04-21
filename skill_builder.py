import os
import argparse
from datetime import datetime
from dotenv import load_dotenv

# 匯入你原本的 RAG 核心函式
from rag_query import get_rag_response

def main():
    parser = argparse.ArgumentParser(description="CS Career & Grad-School Skill Builder")
    parser.add_argument("--output", default="skill.md", help="Output skill file name")
    parser.add_argument("--model", default="gemini-2.5-flash", help="Model version")
    args = parser.parse_args()

    load_dotenv()
    
    # 延遲載入以加快 --help 反應
    import chromadb
    from sentence_transformers import SentenceTransformer
    
    db_dir = "./data/vector_db"
    embed_model_name = os.getenv("EMBEDDING_MODEL", "paraphrase-multilingual-MiniLM-L12-v2")
    
    print(f"⌛ 正在初始化 RAG 引擎以建構 Skill 文件...")
    embed_model = SentenceTransformer(embed_model_name)
    client = chromadb.PersistentClient(path=db_dir)
    collection = client.get_or_create_collection(name="wei_cs_notes")

    # --- 1. 獲取資料庫完整 Metadata (解決檔案數量顯示錯誤) ---
    print("📊 正在掃描資料庫完整檔案清單...")
    all_data = collection.get(include=['metadatas'])
    # 提取所有不重複的來源檔案名稱
    all_files = sorted(list(set([m['source'] for m in all_data['metadatas']])))
    file_list_str = "\n".join([f"- {f}" for f in all_files])
    num_files = len(all_files)

    # --- 2. 主題掃描 (Global Queries) ---
    scan_tasks = {
        "concepts": "這個知識庫涵蓋哪些關於資工考研（硬體、數學）與專案開發（Shopping Cart/Split-money）的主要概念與子主題？",
        "trends": "根據目前的資料，資工領域（考研趨勢或軟體開發）目前最重要的研究方向或趨勢為何？",
        "entities": "知識庫中提到的主要作者、機構、工具、框架（例如 Spring, Python, ChromaDB）有哪些？",
        "methods": "這個領域的核心方法論、設計模式或最佳實踐有哪些？（包含 SDD, UML, 測試驅動等）"
    }

    raw_insights = []

    print(f"🔎 正在對 {num_files} 份檔案執行多維度主題掃描...")
    for key, task in scan_tasks.items():
        print(f"  - 執行掃描任務：{key}")
        # 增加 top_k 到 25，確保廣度覆蓋所有 22 份檔案
        answer, _ = get_rag_response(
            query=task,
            embed_model=embed_model,
            collection=collection,
            top_k=25, 
            model=args.model
        )
        raw_insights.append(f"【{key} 維度掃描結果】:\n{answer}")

    # --- 3. 知識整合與 Skill.md 生成 ---
    print("🧠 正在進行跨領域知識整合並生成 Skill.md...")
    
    all_context = "\n\n".join(raw_insights)
    current_date = datetime.now().strftime("%Y-%m-%d")
    
    # 最終整合 Prompt，強制要求符合格式規範並注入完整檔案清單
    final_prompt = f"""
    你是一個專門生成 Agent Skill 文件的 AI 專家。
    當前知識庫包含以下 {num_files} 份檔案，請務必在 'Source References' 章節完整列出：
    {file_list_str}
    
    請根據以下「全域掃描」結果，將其整合為一份結構化的 'skill.md'。
    
    你需要嚴格遵守以下格式規範：
    
    # Skill: [請根據資料起一個主題名稱]
    
    ## Metadata
    - **知識領域**：[例如：資工考研與軟體系統開發]
    - **資料來源數量**：{num_files} 份文件
    - **最後更新時間**：{current_date}
    - **適用 Agent 類型**：[判斷適合的 Agent 類型]
    
    ## Overview（一段話摘要）
    [200字以內，說明核心知識範疇與邊界]
    
    ## Core Concepts（核心概念）
    [條列 5–15 個概念，附 1–2 句說明]
    
    ## Key Trends（最新趨勢）
    [條列 3–10 個發展方向]
    
    ## Key Entities（重要實體）
    [分類條列作者、工具、框架等]
    
    ## Methodology & Best Practices（方法論與最佳實踐）
    [說明領域內接受的方法、流程或原則]
    
    ## Knowledge Gaps & Limitations（知識邊界）
    [說明此 Skill 的侷限，例如未覆蓋的主題]
    
    ## Example Q&A（代表性問答）
    [3–5 組問題與答案]
    
    ## Source References（來源索引）
    [請分類列出這 {num_files} 份檔案名稱：{", ".join(all_files)}]
    
    掃描結果參考：
    {all_context}
    """

    # 調用 LLM 進行最後的格式化整合
    final_skill_md, _ = get_rag_response(
        query=final_prompt,
        embed_model=embed_model,
        collection=collection,
        top_k=1, # 僅需 LLM 的生成能力，不需額外檢索
        model=args.model
    )

    # 4. 儲存結果
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(final_skill_md)

    print(f"🎉 任務達成！升維技能文件已生成至：{args.output}")

if __name__ == "__main__":
    main()