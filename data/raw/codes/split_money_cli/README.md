[![Review Assignment Due Date](https://classroom.github.com/assets/deadline-readme-button-22041afd0340ce965d47ae6ef1cefeee28c7c493a6346c4f15d667ab976d596c.svg)](https://classroom.github.com/a/5PhkpLhw)
# HW2-Implementation-of-SDD-Specification-Optimization

## 1. 專案簡介

### v1.0 功能描述與設計動機

split-money-cli v1.0 的誕生是為了滿足旅行者最核心的需求：「如何用最少的轉帳次數結清團體欠款」。

動機：傳統平分工具難以處理「非對稱債務」（例如：有人點了比較貴的餐，或有人沒喝酒）。

核心功能：實作了 equal (平分)、ratio (比例)、fixed (固定金額) 三種分帳模式，並透過 Greedy Settlement Algorithm 最小化還款路徑。

### 從 v1.0 到 v2.0 的演化摘要

v2.0 將專案從「單一帳本工具」升級為「旅遊財務管理系統」：

- 專案制管理：支援多個旅行帳本切換。
- 深度統計：新增消費類別追蹤與資料視覺化（長條圖）。
- 還款追蹤：引入還款紀錄邏輯，讓預付或旅中還款能即時反映在結算中。
- 自動化匯出：支援 Markdown 與純文字格式的財務報告匯出。

## 2. v1.0 設計決策（Design Decisions）

在設計 v1.0 時，我預想了未來系統可能朝向「多使用者、多幣別、多專案」演進，因此做了以下預先考量：

- 選擇 click 框架而非 argparse：
click 的裝飾器模式允許我將指令「群組化」。 v2.0 需要實作多重子指令時，可以輕鬆擴充而不需重構整個解析邏輯。

- 資料存取邏輯封裝於 StorageManager：
雖然 v1.0 只有單一 JSON 檔案，但我將其獨立。使得 v2.0 要從「v1/ledger.json」遷移到「v2/projects/子目錄」時，只需修改 StorageManager 內部的路徑生成邏輯，完全不影響 main.py 的業務流程。

- 資料模型包含 ID 與 Metadata：
在 v1.0 中，每一筆支出都強行分配了唯一的 id。這項決策是為了 v2.0 的 update-expense 指令鋪路，確保我們可以精確定位資料，而非依賴不穩定的陣列索引。

- 分離計算引擎 (SplitEngine) 與餘額狀態：
我設計了一個 _recalculate_all_balances 的全量計算函式。這是一個**Idempotent**設計：無論增加多少新功能（如 v2.0 的還款抵銷），只要在該函式尾端加入處理邏輯，就能保證所有人的餘額永遠是正確的，避免了逐筆增量更新可能產生的計算漂移。

## 3. v2.0 實作說明

我將 Agent 提出的 v2.0 需求拆解為三個維度：儲存層（專案化）、邏輯層（還款與類別）、以及輸出層（報表與匯出）。並將這些需求精確地映射到 SDD 的「資料模型擴充」與「指令規格」中。

### 非顯而易見的實作選擇：
1. 雙重遷移策略 (Active & Passive Migration)：

    - 主動遷移：實作了 migrate.py 並支援 --name 參數，讓使用者能優雅地將舊版 ledger.json 轉換成具名專案。

    - 被動補血：在 StorageManager.load() 中實作了 Auto-patching。即使使用者手動移動舊檔案，程式也會在讀取時自動補齊缺失的 category 與 payments 欄位，確保不崩潰。

2. 結算邏輯的處理順序：
在 settle 時，我決定將 Payment（還款）與 Expense（支出）分開處理，但在計算最終餘額時合併。這讓「還款」不僅僅是抵銷債務，還能保留還款時間戳供審計使用。

## 4. 向下相容性實作細節

- 無痛指令升級：
v2.0 的 init 指令預設參數為 default。如果舊使用者直接執行 init 而不帶名稱，行為將與 v1.0 完全一致，降低了學習門檻。

- 適配器模式：
由於 v2.0 的支出模型新增了 category 欄位，我在資料載入層實作了適配邏輯：若舊資料中 category 不存在，自動補上「未分類」標籤。這讓 v2.0 的 report 與 list-expenses 指令能無縫處理 v1.0 的歷史紀錄。

## 5. 架構演化比較

| 面向 | v1.0 | v2.0 |
| :--- | :--- | :--- |
| **儲存架構** | 根目錄單一 `ledger.json` | `projects/*.json` 多帳本 + `config.json` |
| **CLI Library** | `click` (基礎指令群組) | `click` (多級子指令) |
| **資料模型** | Member, Expense | Member, Expense, **Payment (還款紀錄)** |
| **資料欄位** | ID, Amount, Payer, Item | **+Category (消費類別)**, **+Timestamp** |
| **模組數量** | 1 (`main.py`) | 2 (`main.py`, `migrate.py`) |
| **核心算法** | 基礎債務抵銷 | 債務抵銷 + **已還款項抵銷 (Payment Offset)** |
| **擴充功能** | 基礎分帳與結算 | **MD/TXT 報表匯出、消費類別長條圖統計** |

## 6. 環境需求與執行方式

### 環境需求
- Python 3.8+

- 相依套件：```pip install click```

執行方式

### v1.0 使用者遷移 (可選)

如果你有舊版的 ledger.json 並想將其轉換為特定專案：

```
cd v2/
python migrate.py --name "tokyo-trip"
```
### v2.0 全新啟動

```
# 初始化並切換到新旅行
python main.py init osaka-2026

# 新增成員與分類支出
python main.py add-person --name "v"
python main.py add-expense --amount 500 --payer v --item "咖啡" --category "餐飲" --members "v,小明"

# 查看狀態與匯出報告
python main.py status
python main.py export --format md
```

## 7. 已知限制與未來改進方向

### 目前限制
1. 資料併發：目前僅支援單機作業，若多人同時編輯同一個 JSON 檔案會產生衝突。

2. 匯率缺失：跨國旅行常有不同幣別混合，目前需手動轉換後輸入。

3. 缺乏「回覆上一步」機制：
目前所有的寫入操作（如 delete-expense 或 update-expense）都是直接覆蓋 JSON 檔案。一旦使用者誤刪重要帳目，系統無法提供復原功能，資料安全性完全依賴於使用者的手動備份。

4. 成員名稱的唯一性限制：
系統目前以 name 字串作為成員的唯一識別碼。這代表在同一個帳本中不能有兩位同名的成員，且一旦成員需要更名（例如修正錯字），所有與該名稱關聯的歷史支出紀錄將會發生錯誤，導致餘額計算錯誤。

### v3.0 設計展望
1. 儲存層轉型：引入 SQLite 取代 JSON，確保資料寫入的原子性，並支援更複雜的關聯查詢。

2. 雲端同步：實作 RESTful API 對接後端資料庫，讓團員能透過各自的手機即時記錄。

3. 匯率插件：整合 Open Exchange Rates API，讓使用者可以直接輸入 1000 JPY，系統自動依當日匯率轉為 TWD 結算。

4. 演算法升級：
從簡單的貪婪演算法升級為 Minimum Cost Maximum Flow 演算法，以處理更複雜的跨幣種、手續費最優化轉帳路徑。

5. OCR 整合：
引入 pytesseract 或 Google Cloud Vision API，讓使用者直接拍照上傳收據，自動解析金額與項目，告別手動輸入。

6. 異步通知 (Notification)：
整合 Telegram 或 Discord Bot API。當結算完成後，自動發送私訊給每位成員，提醒他們「該付錢給 v 了」。