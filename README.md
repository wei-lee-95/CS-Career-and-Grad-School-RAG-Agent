# CS Career & Grad-School RAG Agent

本專案旨在建構一個「升維」的資工求職與考研自動化助理。透過 RAG (Retrieval-Augmented Generation) 技術，將**資工考研考古題**與**個人軟體專案 (Shopping Cart / Split-money)** 的開發文件深度整合，提供從學術複習到面試實戰的一站式知識服務。

## 1. 專案簡介
* **知識主題**：資工求職與考研知識庫。
* **選擇理由**：針對近年台灣資工研究所考試（台大）以及 Java 後端開發職位面試。本系統能直接幫我複習台大資工研究所入學考試，還能把你開發過的專案轉化為面試時能用的強大素材。
* **資料來源**：共 26 份文件，包含 PDF (考古題/筆記)、Markdown (筆記)、Java/Python (原始碼)、SDD (設計文件)。
* **技術選型**：
    * **LLM**: Gemini 2.5 Flash (透過 LiteLLM 呼叫)。
    * **Embedding**: `paraphrase-multilingual-MiniLM-L12-v2` (支援中英雙語本地模型)。
    * **Vector DB**: ChromaDB (輕量、持久化、不需額外伺服器)。

## 2. 系統架構說明
```mermaid
graph LR
    A[data/raw/] --> B[data_update.py]
    B --> C{Chunking<br/>Fixed Length + Overlap}
    C --> D[Sentence-Transformers<br/>本地 Embedding]
    D --> E[(ChromaDB)]
    E --> F[rag_query.py]
    F --> G[LiteLLM<br/>Gemini 2.5 Flash]
    G --> H[skill_builder.py]
    H --> I[skill.md]
```

## 3. 設計決策說明 (Design Decisions)
* **Chunking 策略**：採用 **固定長度 (500 tokens) + Overlap (50 tokens)**。
    * *理由*：資工考研筆記（如線代、計組）定義密集，固定長度能確保上下文不因段落切分而中斷；Overlap 則能防止核心公式或專案 Function 被切在邊界導致語意遺失。
* **Embedding 模型選擇**：`paraphrase-multilingual-MiniLM-L12-v2`。
    * *理由*：本專案包含大量中文考研筆記與英文程式碼/JD。此模型專為多國語言設計，且可在 MacBook M3 上本地運行，減少 API 呼叫成本並提升檢索速度。
* **Vector DB 選型**：**ChromaDB**。
    * *理由*：對於 20-100 份文件的規模，ChromaDB 提供極簡的 Python API 與本地持久化功能，不需像 pgvector 啟動 Docker 容器，最符合個人開發與作業繳交需求。
* **Retrieval 策略**：`top-k` 設定為 **8 (查詢)** 與 **25 (Skill 生成)**。
    * *理由*：一般查詢需要精準度；生成 Skill 文件則需要廣度，調高 `top_k` 可確保 31 份檔案中的學術與實務資訊都能被彙整。
* **Prompt Engineering**：採用「引導式角色扮演」。
    * *設計*：在 System Prompt 標註「你是一位資深資工導師」，並強制 LLM 在回答結尾必須從 `metadatas` 中提取 `source` 並註明引用來源。
* **Idempotency 設計**：
    * *設計*：`data_update.py` 會檢查 `data/processed/` 下對應 `.txt` 的最後修改時間。若原始檔案未更動，則跳過清理與 Embedding 流程；使用 `--rebuild` 參數可強制清空 `vector_db` 目錄重建。
* **skill_builder.py 問題設計**：設計了「全域維度掃描」。
    * *理由*：包含「核心概念」、「最新趨勢」、「重要實體」、「方法論」四大問題。這能系統性地強迫 RAG 遍歷所有 Chunk，而非僅回答單一問題。
* **PDF 解析與 OCR 策略**：針對「個人考研筆記」手寫掃描檔，捨棄傳統的文字提取工具（如 PyMuPDF 單純抓取文字層）。
    * *理由*：手寫掃描 PDF 內部不含數位文字。本專案利用 Gemini-1.5-Flash 的多模態視覺能力，將 PDF 頁面渲染為圖像後進行精準 OCR。
    * *成效*：成功提取了手寫筆記中的資工公式（如矩陣運算、Pipeline 推導）與複雜代碼結構，解決了掃描檔無法檢索的痛點。

## 4. 環境設定與執行方式

* **開發環境**：Python 3.11.9 (Apple Silicon M3)
* **最低要求**：Python >= 3.10

### 完整執行流程

```bash
# ① 確認 Python 版本
python3 --version        # 需顯示 >= 3.10.x (本專案開發環境為 3.11.9)

# ② 建立並啟動虛擬環境
python3 -m venv .venv
source .venv/bin/activate

# ③ 安裝套件
pip install -r requirements.txt

# ④ 設定環境變數
cp .env.example .env
# 請編輯 .env 並填入您的 GEMINI_API_KEY (或 LITELLM_API_KEY)

# ⑤ 全量重建索引 (包含手寫筆記 OCR 辨識與向量化，需花費較多時間與 API Token)
python data_update.py --rebuild

# ⑥ 測試 RAG 問答
python rag_query.py --query "請問 113台大資演考古題的第1題在考什麼？我的筆記裡有沒有提到相關的定理？"

# ⑦ 生成 Skill 文件
python skill_builder.py --output skill.md
```

## 5. 資料來源聲明 (Data Sources Statement)
| 來源名稱 | 類型 | 授權 / 合規依據 | 數量 |
| :--- | :--- | :--- | :--- |
| 111-113 台大資工所考古題 | PDF/Markdown | 網路公開資訊 (研究用途) | 12 份 |
| 個人考研精華筆記 | Markdown | 個人著作 | 4 份 |
| 個人考研筆記 | PDF | 個人著作 | 2 份 |
| 1131SAD / split-money-cli 原始碼 | Java/Python/Markdown | 個人著作 | 7 份 |
| 技術職缺 JD 描述 | Markdown | 網路公開資訊 | 1 份 |

## 6. 系統限制與未來改進
* **目前不足**：檢索僅基於向量相似度，對於「計算型」問題（如複雜演算法的時空複雜度推導）偶爾會產生幻覺。
* **改進方向**：
    1. 引入 **Hybrid Search** (向量檢索 + 關鍵字檢索)，提升專案變數名稱的搜索精準度。
    2. 增加 **Reranking** 步驟，利用交叉編碼器 (Cross-Encoder) 進一步篩選 `top_k` 片段。

* **目前不足**：由於手寫筆記 OCR 需調用外部 API，當資料量極大時會產生 API 費用與 Rate Limit 限制。。
* **改進方向**：未來可引入本地端輕量化 OCR 模型（如 PaddleOCR）進行初步過濾，僅針對高難度頁面調用 LLM 視覺能力。

---