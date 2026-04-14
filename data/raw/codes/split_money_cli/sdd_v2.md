# 1. 專案概覽（Project Overview）

- 程式名稱：split-money-cli
- 版本：v2.0
- 一句話描述（Elevator Pitch）：一個專為旅行設計的非對稱債務抵銷分帳工具
- 目標使用者：需要快速處理團體出遊開銷、且討厭複雜轉帳次數的旅行者
- 核心價值：透過「債務簡化演算法」自動抵銷重疊欠款，將轉帳次數降至最低
  

# 2. CLI 介面規格（Interface Specification）

## 指令規格

### `program <command> [options]`
| 指令 | 參數 | 說明 | 範例 |
|---|---|---|---|
| `init` | `[NAME]` | 初始化一個新的旅遊帳本檔案 | `split-money-cli init osaka-trip` |
| `switch` | `NAME` | 切換當前操作的帳本 | `split-money-cli switch tokyo-2026` |
| `list-trips` | `無` | 列出所有已建立的旅遊帳本及其最後更新時間 | `split-money-cli list-trips` |
| `add-person` | `--name TEXT` | 新增參與成員 | `split-money-cli add-person --name "wei"` |
| `list-expenses` | `無` | 列出目前所有已記錄的支出明細 | `split-money-cli list-expenses` |
| `status` | `無` | 顯示目前各成員的餘額（誰墊了多少，誰欠了多少） | `split-money-cli status` |
| `settle` | `無` | 執行債務簡化演算法，輸出最終「誰該給誰多少錢」的指令 | `split-money-cli settle` |
| `add-expense` | `--amount FLOAT --payer TEXT [--category TEXT] --item TEXT --members LIST [--method equal|ratio|fixed]` | 新增一筆消費紀錄（欠款計算方法：1. equal: 平分 (預設) 2. ratio: 按比例 (如 2:1；可選，預設為 equal)（類別選項若未提供則預設為「未分類」） 3. fixed: 指定金額）| `split-money-cli add-expense --amount 500 --payer wei --item "咖啡" --method ratio --members "wei:2,小明:1"` |
| `update-expense` | `--id INT [--amount FLOAT] [--category TEXT] [--item TEXT] [--members TEXT] [--method equal|ratio|fixed]` | 修改消費紀錄：若只改 amount，會依原模式自動重算，亦可直接修改分帳模式、名單或消費類別| `split-money-cli update-expense --id 1 --amount 600` |
| `delete-expense` | `--id INT` | 根據 ID 刪除該筆消費| `split-money-cli delete-expense --id 1"` |
| `mark-paid` | `--from TEXT --to TEXT --amount FLOAT` | 紀錄還款歷史，此金額將在 settle 時被扣除| `split-money-cli mark-paid --from 小明 --to wei --amount 200` |
| `report` | `[--all]` | 生成當前帳本的旅行財務摘要，包含總花費、貢獻排名、支出分佈與消費類別分佈的視覺化統計。--all：合併輸出所有帳本的總花費、各帳本分開列示，不包含 settle 建議| `split-money-cli report` |
| `export` | `[--format md|txt][--all]` | 匯出當前帳本為易讀的 Markdown 或純文字檔。--all：每個帳本各自產生一份獨立檔案，預設輸出檔名為 {trip_name}_report.md / .txt，若為 default 帳本則輸出為 default_report.md| `split-money-cli export --format md` |

# 3. 資料模型（Data Model）

## 資料模型

### Member (成員)
| 欄位 | 型別 | 說明 | 必填 |
|---|---|---|---|
| name | str | 成員姓名（唯一識別碼） | ✅ |
| balance | float | 目前淨額 (正數代表應收，負數代表應付) | ✅ |

### Expense（帳目）
| 欄位 | 型別 | 說明 | 必填 |
|---|---|---|---|
| id | int | 唯一識別碼 | ✅ |
| amount | float | 總金額 | ✅ |
| payer | str | 支付者 | ✅ |
| participants | list[str] | 參與分帳的成員名單 | ✅ |
| category | str | 消費類別（預設："未分類"） | ✅ |
| item | str | 消費項目名稱 | ✅ |

### Payment (還款紀錄)
| 欄位 | 型別 | 說明 | 必填 |
|---|---|---|---|
| from_member | str | 還款者（債務人）| ✅ |
| to | str | 收款者（債主）| ✅ |
| amount | float | 還款金額 | ✅ |
| timestamp | str | 紀錄時間 | ✅ |

# 4. 模組架構（Module Design）

```mermaid
graph TD
    %% 第一層：入口與路由
    subgraph "Interface Layer (CLI)"
        A[main.py] -- "解析指令" --> B[Command Handler]
    end

    %% 第二層：領域邏輯中心
    subgraph "Service Layer (Logic)"
        B --> C[TripManager]
        B --> D[SplitEngine]
        B --> DA[DebtSimplifier]
        B --> E[ReportGenerator]
        B --> F[ExportService]
    end

    %% 第三層：資料實體
    subgraph "Domain Models"
        D --> M1[Member Model]
        D --> M2[Expense Model]
        DA --> M1
        DA --> M3[Payment Model]
    end

    %% 第四層：持久化
    subgraph "Storage Layer"
        C & D & DA & F --> G[StorageManager]
        G -- "讀寫" --> H[(projects/*.json)]
        G -- "追蹤 active" --> I[(config.json)]
    end

    %% 關聯說明
    E -- "視覺化統計" --> D
    F -- "轉換為 MD/TXT" --> D
```

# 5. 錯誤處理規格（Error Handling）
| 情境 | 預期行為 | 退出碼 |
|---|---|---|
| 新增支出時付款人不存在 | 輸出 Error: Payer [Name] not found. | 1 |
| 未初始化直接執行指令 | 輸出 Error: Ledger not initialized. Run 'init' first. | 2 |
| 分帳排除名單包含付款人 | 輸出 Error: Payer cannot be excluded from their own payment. | 3 |
| 參數型別錯誤 (如金額輸入文字) | 輸出 Usage hint: --amount must be a number. | 4 |
| 分帳邏輯/格式錯誤 | 輸出Error: Fixed amounts total ($X) must match total ($Y). 或解析錯誤 | 5 |
| 報表路徑無法寫入 | 輸出 Error: Cannot write to file [path]. | 6 |
| 切換到不存在的旅行名稱 | 輸出 Error: Trip 'XXXX' not found. Use 'list-trips' to see available ones. | 7 |
| init 使用已存在的名稱 | 提示 Trip already exists. Do you want to switch to it? [y/N] | 8 |
| 還款金額超過欠款 | 輸出 Warning: Amount exceeds current debt, but recorded anyway. | 0 |

# 6. 測試案例（Test Cases）

| #  | 輸入指令 | 預期輸出 (stdout) | 通過條件 |
|---|---|---|---|
| 1  | `python main.py init` | `Initialized empty ledger: 'default' (projects/default.json)` | 產生 `projects/default.json` 且 `last_id` 為 0，且 `config.json` 的 `active_trip` 指向 `default` |
| 2  | `python main.py add-person --name "v"` | `Added member: v` | stdout 包含 "Added member: v" |
| 3  | `python main.py add-person --name "小明"` | `Added member: 小明` | stdout 包含 "Added member: 小明" |
| 4  | `python main.py add-expense --amount 300 --payer v --item 晚餐 --members "v,小明" --method equal` | `Successfully recorded [ID: 1]` | 退出碼 0，且預設類別為「未分類」 |
| 5  | `python main.py status` | `v : +150.00 (應收)` / `小明 : -150.00 (應付)` | 數值計算正確，包含顏色標籤 |
| 6  | `python main.py add-expense --amount 300 --payer v --item 燒肉 --members "v:2,小明:1" --method ratio` | `Successfully recorded [ID: 2]` | ID 自動遞增為 2，比例分帳正確 |
| 7  | `python main.py update-expense --id 1 --amount 600` | `Successfully updated expense ID 1` | 餘額自動重算，v 的應收變為 +400 |
| 8  | `python main.py settle` | `小明 -> v: $400.00` | 格式符合 `[Name] -> [Name]: $[Amount]` |
| 9  | `python main.py list-expenses` | 顯示表格，包含 ID, Payer, Item, Amount, Category | 列表顯示正常，舊資料類別顯示「未分類」 |
| 10 | `python main.py delete-expense --id 1` | `Deleted expense ID 1. Balances recalculated.` | 紀錄刪除成功，餘額即時更新 |
| 11 | `python main.py report` | 顯示總開銷、貢獻度與**「消費類別分佈」** | 類別佔比加總須為 100% |
| 12 | `python main.py add-expense --amount 500 --payer v --members "v:100" --method fixed` | `Error: Fixed amounts total ($100.0) must match total ($500.0).` | **退出碼 5** (分帳格式錯誤) |
| 13 | `python main.py add-expense --amount 100 --payer v --category 餐飲 --item 拉麵 --members "v,小明"` | `Successfully recorded [ID: 3] in category '餐飲'` | `projects/default.json` 中該筆支出包含 `category` 欄位且值為 `餐飲` |
| 14 | `python main.py update-expense --id 3 --category 交通` | `Successfully updated category to '交通'.` | 再次 list 時類別已更新 |
| 15 | `python main.py mark-paid --from 小明 --to v --amount 100` | `Payment recorded: 小明 paid $100.0 to v.` | `status` 餘額應即時反映扣除後的金額 |
| 16 | `python main.py settle` (還款後) | 輸出金額應自動扣除已紀錄的還款 | 若原欠 $150，執行 #15 後應顯示 `小明 -> v: $50.00` |
| 17 | `python main.py export --format md` | `Successfully exported ledger to 'default_report.md'` | 產生 Markdown 檔案且內容易讀 |
| 18 | `python main.py init tokyo-trip` | `Created and switched to new trip: 'tokyo-trip'.` | 建立獨立專案檔，不影響 default 數據 |
| 19 | `python main.py list-trips` | 列出所有帳本名稱，標註 `(Active)` | 顯示列表正確，包含不同旅行專案 |
| 20 | `python main.py switch default` | `Switched back to trip: 'default'.` | 成功切換上下文，讀取正確的 JSON 檔案 |
| 21 | (讀取 v1.0 檔案測試) | 執行 `report` 或 `list-expenses` | 程式不崩潰，自動將 missing category 視為「未分類」 |

# 7. Mermaid 流程圖

## 系統架構圖（Architecture Diagram）
```mermaid
graph TB
    subgraph "User Interface (CLI)"
        UI[main.py / CLI Entry]
        Parser[Argparse / Click Parser]
    end

    subgraph "Logic Service Layer"
        TM[TripManager<br/>管理專案切換與初始化]
        SE[SplitEngine<br/>處理 Equal/Ratio/Fixed 運算]
        DA[DebtSimplifier<br/>執行債務抵銷演算法]
        RG[ReportGenerator<br/>視覺化與統計分析]
        EX[ExportService<br/>Markdown/TXT 轉換]
    end

    subgraph "Domain Entities"
        M1[(Member Model)]
        M2[(Expense Model)]
        M3[(Payment Model)]
    end

    subgraph "Persistence Layer (Storage)"
        SM[StorageManager<br/>JSON Serialization]
        Config[(config.json<br/>Track Active Trip)]
        DataStore[(projects/*.json<br/>Trip Data)]
    end

    %% Flow
    UI --> Parser
    Parser --> TM & SE & DA & RG & EX  

    SE --> M1 & M2
    DA --> M1 & M3
    
    TM --> SM
    SE --> SM
    DA --> SM
    RG --> SE
    
    SM <--> Config
    SM <--> DataStore
```

## 核心功能流程圖（Sequence / Flowchart）
針對債務簡化結算 (settle)功能繪製

```mermaid
flowchart TD
    Start([執行 split-money-cli settle]) --> LoadData[讀取當前專案 JSON 資料]
    
    subgraph BC [Balance Calculation]
        Step1[計算所有 Expense: <br/>成員應付與已付的差額] --> Step2[累加所有 Payment: <br/>扣除已手動還款的金額]
        Step2 --> Step3{計算每人淨額 Balance}
    end

    Step3 --> Filter[移除 Balance = 0 的成員]
    
    subgraph SA [Simplification Algorithm - Greedy]
        Filter --> Split[區分為兩組: <br/>1. Debtors 欠錢組 <br/>2. Creditors 應收組]
        Split --> Sort[按金額由大到小排序]
        Sort --> Match[由最大的欠款者對應最大的收款者]
        Match --> Trans[產生一筆轉帳指令]
        Trans --> Update[更新兩者餘額並移除已清算者]
        Update --> Check{還有人沒清算?}
        Check -- Yes --> Match
    end

    Check -- No --> Output[輸出最終轉帳建議列表]
    Output --> End([結束指令])

    %% 修正後的 style 指令，使用 SA 這個 ID
    style SA fill:#f9f,stroke:#333,stroke-width:2px
```

# 8. 向下相容性設計（Backward Compatibility）

## 保留的 v1.0 介面

| v1.0 指令 | v2.0 行為 | 是否相容 |
|---|---|---|
| `init` | 從固定 `ledger.json` 改為支援可選專案名稱 `[NAME]` | ✅ 基本相容 |
| `add-person` | 核心功能不變，依然透過 `--name` 唯一識別碼新增成員 | ✅ 完全相容 |
| `list-expenses` | 輸出表格新增 `Category` 欄位，舊資料顯示「未分類」 | ✅ 向下相容 |
| `status` | 顯示各成員餘額與應收/應付狀態，邏輯維持一致 | ✅ 完全相容 |
| `settle` | 計算邏輯新增「已還款項（Payment）」之抵銷處理 | ✅ 向下相容 |
| `add-expense` | 新增選填參數 `--category`，且預設值為「未分類」 | ✅ 向下相容 |
| `update-expense` | 除原有的金額與名單外，額外支援修改消費類別 | ✅ 向下相容 |
| `delete-expense` | 依據 ID 刪除紀錄，行為與 v1.0 規格完全一致 | ✅ 完全相容 |
| `report` | 新增「消費類別分佈」統計，並支援 `--all` 跨帳本彙整 | ✅ 向下相容 |

## 破壞性變更（Breaking Changes）— Optional

### 存儲架構變更：

v1.0 使用單一的 ledger.json 檔案。
v2.0 改為專案制，資料存放於 projects/*.json 目錄下，並新增 config.json 用於追蹤當前啟用的帳本（active trip）。

### 資料模型擴充：

Expense 模型新增了 category（消費類別）欄位（預設為「未分類」）。
新增了 Payment（還款紀錄）資料模型，這會改變 settle 演算法的計算基準（需扣除已還款項）。

### 指令行為微調：

init 在 v2.0 中變為可接收 [NAME] 參數以建立特定名稱的帳本，若不帶參數則可能與舊版預設行為產生歧義。

## 遷移策略（Migration Strategy）— Optional
### 自動化遷移：

v1.0 的 ledger.json 資料將於首次執行 v2.0 程式時，自動偵測並遷移至新的專案目錄結構中。
程式在讀取舊版資料時，會自動將缺失的欄位補足（例如將沒有類別的支出自動標註為「未分類」）。

### 手動遷移腳本：

提供專用遷移工具：python v2/migrate.py，用於將舊版的單一 JSON 帳本轉換為 v2.0 支援的格式。

### 資料結構對應：

將原有的 ledger.json 內容映射至 projects/default.json。
在 config.json 中將 active_trip 指向該檔案。
