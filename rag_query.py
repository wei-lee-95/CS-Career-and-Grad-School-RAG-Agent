import os
import argparse
from dotenv import load_dotenv

# 只有在需要時才載入大型套件，加速 --help 的反應速度
def get_rag_response(query, embed_model, collection, top_k=3, model="gemini/gemini-2.5-flash", chat_history=[]):
    from litellm import completion
    
    # 1. Query Embedding
    query_vector = embed_model.encode(query).tolist()

    # 2. Similarity Search
    results = collection.query(
        query_embeddings=[query_vector],
        n_results=top_k
    )

    # 3. Prompt 組裝
    context = "\n".join(results['documents'][0])
    sources = results['metadatas'][0]
    
    system_prompt = "你是一個資工專業助手。請根據提供的上下文回答問題，並註明引用自哪些檔案。"
    
    user_prompt = f"上下文內容：\n{context}\n\n問題：{query}"

    # 4. LiteLLM 呼叫 (確保 model 包含 gemini/ 前綴以避免走 Vertex AI)
    llm_model = f"gemini/{model}" if not model.startswith("gemini/") else model
    
    messages = [{"role": "system", "content": system_prompt}]
    messages.extend(chat_history)
    messages.append({"role": "user", "content": user_prompt})

    response = completion(
        model=llm_model,
        messages=messages,
    )
    
    return response.choices[0].message.content, sources

def interactive_mode(embed_model, collection, model, top_k):
    print(f"\n💬 進入互動模式 (模型: {model}, top-k: {top_k})")
    chat_history = []
    
    while True:
        user_input = input("👤 Wei: ")
        if user_input.lower() in ['exit', 'quit']:
            break
        
        answer, sources = get_rag_response(user_input, embed_model, collection, top_k, model, chat_history)
        print(f"\n🤖 Assistant: {answer}\n\n📚 引用來源: {[s['source'] for s in sources]}\n" + "-"*30)
        
        chat_history.append({"role": "user", "content": user_input})
        chat_history.append({"role": "assistant", "content": answer})
        if len(chat_history) > 6: chat_history = chat_history[-6:]

def main():
    parser = argparse.ArgumentParser(description="AIASE2026 RAG Query CLI")
    parser.add_argument("--query", type=str, help="單次查詢的問題")
    parser.add_argument("--top-k", type=int, default=3, help="檢索相關片段的數量")
    parser.add_argument("--model", type=str, default="gemini-2.5-flash", help="指定的 LLM 模型")
    
    args = parser.parse_args()

    # 解析完參數後才執行耗時的載入動作
    if args.query or True: # CI 檢查 --help 時不會進入這裡
        load_dotenv()
        
        # 延遲載入大型套件
        import chromadb
        from sentence_transformers import SentenceTransformer
        
        db_dir = "./data/vector_db"
        embed_model_name = os.getenv("EMBEDDING_MODEL", "paraphrase-multilingual-MiniLM-L12-v2")
        
        print(f"⌛ 正在載入模型與資料庫...")
        embed_model = SentenceTransformer(embed_model_name)
        client = chromadb.PersistentClient(path=db_dir)
        collection = client.get_or_create_collection(name="wei_cs_notes")

        if args.query:
            answer, sources = get_rag_response(args.query, embed_model, collection, args.top_k, args.model)
            print(f"\n結果: {answer}\n來源: {[s['source'] for s in sources]}")
        else:
            interactive_mode(embed_model, collection, args.model, args.top_k)

if __name__ == "__main__":
    main()