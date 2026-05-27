# HW3 AI 評分回饋

> 本份回饋由 **Anthropic Claude Opus 4.7** 與 **OpenAI GPT-5.5** 兩個獨立模型，分別針對 Phase 1 與 Phase 2 程式碼與文件進行評分；最終加權分數為兩模型平均後，進行全班性的 Normalize，以及老師加分。

---

## 本次公布的兩個分數

本次 HW3 作業，每位同學會公布**兩個分數**，計算方式為下列三個候選值中**最高的兩個**：

| 候選 | 來源 | 計算 | 值 |
|---|---|---|---:|
| A | Max(Phase 1 兩模型評分) | max(Opus 82.5, GPT 80.3) | 82.50 |
| B | Max(Phase 2 兩模型評分) | max(Opus 81.2, GPT 85.5) | 85.50 |
| C | 最終加權分數 | 詳見下方加權計算 | 85.56 |

### 你的兩個分數

### **85.56**　／　**85.50**

_（C：最終加權分數 = 85.56；B：Max(Phase 2 兩模型評分) = 85.50）_

## 最終加權分數（候選 C）的計算

| 來源 | Phase 1 (40%) | Phase 2 (60%) | 加權平均 |
|---|---:|---:|---:|
| Anthropic Claude Opus 4.7 | 82.5 | 81.2 | 81.71 |
| OpenAI GPT-5.5 | 80.3 | 85.5 | 83.40 |
| **兩模型平均** | **81.4** | **83.3** | **82.56** |
| 老師加分 (professor_bonus) | | | +3 |
| **最終分數** | | | **85.56** |

## 計算公式

```
Phase 1 平均  = (Opus_P1 + GPT_P1) / 2
Phase 2 平均  = (Opus_P2 + GPT_P2) / 2
加權平均      = 0.4 × Phase 1 平均 + 0.6 × Phase 2 平均
Normalize 後  = 依全班分布做校準
最終分數      = min(100, Normalize 後 + 老師加分)
```

## 專案基本資料

- **github_id**：`wei-lee-95`
- **領域**（Haiku 抽取）：`cs_career_grad_school_rag`
- **領域分類**（taxonomy）：`personal_study_notes`
- **Phase 1 CI**：✓ 通過
- **Phase 2 CI**：✓ 通過

## Phase 1 分項評語（40% 權重）

| 面向 | Opus 分數 | Opus 評語 | GPT 分數 | GPT 評語 |
|---|---:|---|---:|---|
| 資料收集 | 78 | data/raw 有 19 份、processed 30 份，超過 5 份門檻；格式涵蓋 .md 為主與其他（PDF/java/python/puml）共多種類型，符合多樣性。資料來源聲明在 Phase 2 較完整，Phase 1 README 僅 227 字未具體列出來源與授權，扣分。整體量級貼近 personal_study_notes 高錨點下緣。 | 75 | data/raw 有 19 份、processed 30 份，達 Phase 1 合格且接近高分；格式顯示 .md 與 other，可能含程式/PDF。但 README 僅模板，幾乎無來源說明。 |
| RAG 系統完整度 | 82 | data_update.py 完整實作 PDF/文字讀取、clean_text、固定 500/overlap 50 chunking、SentenceTransformer embedding 與 chromadb upsert，流程正確。rag_query.py 具 top-k 檢索、context 組裝、LiteLLM completion 與來源 citation（印出 source 檔名），並支援互動模式與 chat_history。缺點：未做 reranking/hybrid，且 llm_model 前綴處理對 gemini-2.5-flash 會疊加成 gemini/gemini-2.5-flash 略顯冗餘。 | 84 | data_update.py 具清理、固定 500/50 chunk、MiniLM embedding、Chroma upsert；rag_query.py 有 top-k 檢索、LiteLLM 與來源列印。缺較細緻切分與檢索強化。 |
| 冪等性 | 88 | 明確支援 --rebuild 旗標清除 processed 與 vector_db；增量更新以 mtime 比對 output_txt 與原檔，符合 bonus 條件。但 vector DB 端使用 upsert 未對刪除檔案做清理，且 processed 階段 skip 後仍會在向量寫入階段重新 encode 全部 .txt，未真正做到 chunk 級增量，略有改進空間。 | 78 | 明確支援 --rebuild 清除 processed 與 vector_db；增量以 processed 檔 mtime 跳過清理。但向量化仍遍歷所有 processed，且無 hash/刪除舊 chunk 機制。 |

## Phase 2 分項評語（60% 權重）

| 面向 | Opus 分數 | Opus 評語 | GPT 分數 | GPT 評語 |
|---|---:|---|---:|---|
| 資料收集深度 | 78 | data/raw 18 份、processed 26 份達門檻，來源涵蓋台大考古題 PDF、個人手寫筆記、Java/Python 專案碼與 JD，多樣性佳。README §5 以表格列出授權（網路公開/個人著作），但考古題標「網路公開資訊（研究用途）」授權合規略模糊。手寫掃描以 Gemini 視覺 OCR 處理為加分。 | 80 | README §5 與 skill.md §Source References 列 26 份，含考古題、個人筆記、專案程式與 JD；來源多元。但 phase2 raw 僅 18、授權多寫「網路公開資訊/研究用途」，合規仍偏模糊。 |
| skill.md 品質 | 80 | 九大必要章節齊備，Core Concepts 列 10 條含具體名詞（虛擬記憶體、0/1 背包、債務簡化），Key Entities 分機構/工具/演算法且具體（Trend Micro、Spring Boot、DLRM DCN-V2），Example Q&A 4 組附 source。但 Key Trends 略泛談 LLM/雲端，與本知識庫考研主題連結較弱；作者欄坦承缺漏屬誠實但削弱實體密度。 | 85 | 章節齊全，§Core Concepts 有 10 條，§Key Entities 列出台大、Trend Micro、Nvidia、Spring 等具體實體，Q&A 有來源。缺點是趨勢與方法論部分較泛，考研概念整合深度有限。 |
| README 設計決策 | 85 | README §3 完整覆蓋 chunking/embedding/vectorDB/retrieval/prompt/idempotency/skill_builder 七大決策，每項均附理由（如 top_k 8 vs 25 的精準度 vs 廣度取捨、ChromaDB 對小規模的優勢）。額外揭露 PDF OCR 多模態策略與 §6 限制改進（Hybrid+Rerank）展現取捨思考，非單純功能列舉。 | 91 | README §3 完整回答 chunking、embedding、ChromaDB、retrieval、prompt、idempotency、skill_builder 與 OCR，理由具體且有取捨。小缺點是 mtime 冪等性較弱，文件數量敘述略不一致。 |
| skill_builder 品質 | 82 | skill_builder.py 採四維度全域掃描（concepts/trends/entities/methods）涵蓋 Overview/Trends/Entities，top_k=25 確保廣度；先用 collection.get 抽全檔案清單注入最終 prompt 強制 Source References 完整列出，整合非機械拼貼。略可惜最終 LLM 整合呼叫仍走 get_rag_response 而非純 generation，可能引入額外檢索雜訊。 | 86 | skill_builder.py 以 concepts/trends/entities/methods 四類全域問題掃描，top_k=25 後再彙整，能覆蓋 Overview/Trends/Entities。仍主要依賴 LLM 整理，未見去重、交叉驗證或真正 reranking。 |

## 整體評語

### 亮點

- 完整的設計決策說明，涵蓋 chunking、embedding、vector DB、retrieval 等技術選型
- 多模態 PDF 處理，利用 Gemini 視覺能力處理手寫掃描筆記
- 系統化的 skill_builder 設計，透過四維度掃描確保知識覆蓋度
- 詳細的資料來源聲明表，明確標註授權與合規依據
- 冪等性設計完善，支援增量更新與完全重建

### 改進建議

- 向量檢索易產生幻覺，對計算型問題精準度不足
- 手寫筆記 OCR 依賴外部 API，存在費用與速率限制
- 未實現 hybrid search 或 reranking，檢索精準度有限
- 知識邊界未涵蓋全面軟體工程方法論與設計模式細節
- Phase 1 README 極簡（227 字），設計決策說明集中在 Phase 2

---

_本份評分回饋由自動化評分管線（Anthropic + OpenAI 雙模型獨立評分 → 平均 → rescale → 老師加分）產出，僅作為個人學習參考。若對評分有疑問請於課堂或 office hour 提出。_
