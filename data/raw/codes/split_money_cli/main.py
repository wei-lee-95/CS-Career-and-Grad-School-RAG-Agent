import json
import os
import sys
import click

# ==========================================
# 錯誤處理規格 (Error Handling Constants)
# ==========================================
ERROR_PAYER_NOT_FOUND = 1  # 付款人或成員不存在於資料庫
ERROR_NOT_INITIALIZED = 2  # 帳本尚未初始化
ERROR_PAYER_EXCLUDED = 3   # 分帳名單中未包含付款人
ERROR_INVALID_AMOUNT = 4   # 參數型別錯誤 (例如金額輸入文字)
ERROR_INVALID_FORMAT = 5   # 分帳格式錯誤 (如比例解析失敗或固定金額總和不符)
ERROR_CANNOT_WRITE = 6     # 報表路徑無法寫入
ERROR_TRIP_NOT_FOUND = 7   # 切換到不存在的旅行名稱

# ==========================================
# v2: 專案目錄與設定檔路徑
# ==========================================
PROJECTS_DIR = "projects"
CONFIG_FILE = "config.json"

# ==========================================
# 資料模型與儲存 (Storage Manager) — v2 多帳本版本
# ==========================================
class StorageManager:
    """負責處理 JSON 檔案的讀取與寫入（v2 多帳本架構）"""

    @staticmethod
    def _get_config():
        """讀取 config.json，取得目前啟用的帳本名稱"""
        if not os.path.exists(CONFIG_FILE):
            return None
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            return json.load(f)

    @staticmethod
    def _save_config(config):
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            json.dump(config, f, indent=4, ensure_ascii=False)

    @staticmethod
    def get_active_trip():
        """回傳目前啟用的帳本名稱；若未初始化則退出"""
        config = StorageManager._get_config()
        if not config or not config.get("active_trip"):
            click.echo("Error: Ledger not initialized. Run 'init' first.")
            sys.exit(ERROR_NOT_INITIALIZED)
        return config["active_trip"]

    @staticmethod
    def _trip_path(name):
        return os.path.join(PROJECTS_DIR, f"{name}.json")

    @staticmethod
    def load(trip_name=None):
        """載入指定帳本（預設為目前啟用帳本）"""
        if trip_name is None:
            trip_name = StorageManager.get_active_trip()
        path = StorageManager._trip_path(trip_name)
        if not os.path.exists(path):
            click.echo("Error: Ledger not initialized. Run 'init' first.")
            sys.exit(ERROR_NOT_INITIALIZED)
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        # 向下相容：補齊 v1.0 缺少的欄位
        data.setdefault("payments", [])
        for e in data.get("expenses", []):
            e.setdefault("category", "未分類")
        return data

    @staticmethod
    def save(data, trip_name=None):
        """儲存指定帳本（預設為目前啟用帳本）"""
        if trip_name is None:
            trip_name = StorageManager.get_active_trip()
        os.makedirs(PROJECTS_DIR, exist_ok=True)
        path = StorageManager._trip_path(trip_name)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=4, ensure_ascii=False)

    @staticmethod
    def list_trips():
        """列出所有已建立的帳本名稱與最後更新時間"""
        if not os.path.exists(PROJECTS_DIR):
            return []
        trips = []
        for fname in os.listdir(PROJECTS_DIR):
            if fname.endswith(".json"):
                name = fname[:-5]
                path = os.path.join(PROJECTS_DIR, fname)
                mtime = os.path.getmtime(path)
                trips.append((name, mtime))
        return sorted(trips, key=lambda x: x[1], reverse=True)

    @staticmethod
    def trip_exists(name):
        return os.path.exists(StorageManager._trip_path(name))

# ==========================================
# UI 裝飾與色彩定義 (ANSI Colors)
# ==========================================
class UI:
    """負責 CLI 的視覺裝飾"""
    BLUE = '\033[94m'
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    RED = '\033[91m'
    BOLD = '\033[1m'
    END = '\033[0m'

    @staticmethod
    def banner():
        """顯示專案橫幅"""
        art = f"""
        {UI.BLUE}┏━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┓
        ┃        💸 SPLIT-MONEY-CLI v2.0 💸        ┃
        ┃    Your Best Travel Debt Simplifier    ┃
        ┗━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━┛{UI.END}
        """
        click.echo(art)

# ==========================================
# 4. 核心引擎 (Split Engine & Algorithms)
# ==========================================
class SplitEngine:
    """負責執行債務抵銷演算法"""
    @staticmethod
    def settle_debts(members):
        """
        債務簡化演算法 (Greedy Settlement Algorithm)
        目的：透過貪婪策略，將成員間的轉帳次數降至最低。
        邏輯：
        1. 將成員分為「債務人」(餘額為負) 與「債權人」(餘額為正)。
        2. 每次讓欠錢最多的人還給該收錢最多的人。
        """
        # 篩選並排序：debtors (應付者) 與 creditors (應收者)
        debtors = sorted([(m['name'], m['balance']) for m in members if m['balance'] < -0.01], key=lambda x: x[1])
        creditors = sorted([(m['name'], m['balance']) for m in members if m['balance'] > 0.01], key=lambda x: x[1], reverse=True)

        results = []
        i, j = 0, 0

        while i < len(debtors) and j < len(creditors):
            d_name, d_bal = debtors[i]
            c_name, c_bal = creditors[j]

            amount = min(abs(d_bal), c_bal)
            results.append(f"{d_name} -> {c_name}: ${amount:.2f}")

            new_d_bal = d_bal + amount
            new_c_bal = c_bal - amount

            if abs(new_d_bal) < 0.01: i += 1
            else: debtors[i] = (d_name, new_d_bal)

            if abs(new_c_bal) < 0.01: j += 1
            else: creditors[j] = (c_name, new_c_bal)

        return results

def _recalculate_all_balances(data):
    """
    重新計算所有成員餘額（含已還款項抵銷）
    """
    # 1. 歸零
    for m in data['members']:
        m['balance'] = 0.0

    # 2. 遍歷所有支出
    for e in data['expenses']:
        payer_name = e['payer']
        shares = e['shares']
        for m in data['members']:
            if m['name'] == payer_name:
                m['balance'] += e['amount']
            if m['name'] in shares:
                m['balance'] -= shares[m['name']]

    # 3. v2 新增：扣除已還款項
    for p in data.get('payments', []):
        for m in data['members']:
            if m['name'] == p['from_member']:
                m['balance'] += p['amount']   # 還款人：減少欠款（餘額往正方向）
            if m['name'] == p['to']:
                m['balance'] -= p['amount']   # 收款人：減少應收（餘額往負方向）

# ==========================================
# CLI 指令規格實作 (Interface Specification)
# ==========================================
@click.group()
def cli():
    """split-money-cli: 一個專為旅行設計的非對稱債務抵銷分帳工具"""
    pass

# ----------------------------------------
# v2 新增：init 支援 [NAME] 參數
# ----------------------------------------
@cli.command()
@click.argument('name', default='default')
def init(name):
    """初始化一個新的旅遊帳本檔案"""
    UI.banner()

    if StorageManager.trip_exists(name):
        answer = click.prompt(f"Trip already exists. Do you want to switch to it? [y/N]", default='N')
        if answer.strip().lower() == 'y':
            config = StorageManager._get_config() or {}
            config['active_trip'] = name
            StorageManager._save_config(config)
            click.echo(f"Switched to existing trip: '{name}'.")
        sys.exit(8)

    data = {
        "members": [],
        "expenses": [],
        "payments": [],   # v2 新增
        "last_id": 0
    }
    os.makedirs(PROJECTS_DIR, exist_ok=True)
    StorageManager.save(data, name)

    config = StorageManager._get_config() or {}
    config['active_trip'] = name
    StorageManager._save_config(config)

    if name == 'default':
        click.echo(f"Initialized empty ledger: 'default' ({StorageManager._trip_path('default')})")
    else:
        click.echo(f"Created and switched to new trip: '{name}'.")

# ----------------------------------------
# v2 新增：switch
# ----------------------------------------
@cli.command()
@click.argument('name')
def switch(name):
    """切換當前操作的帳本"""
    if not StorageManager.trip_exists(name):
        click.echo(f"Error: Trip '{name}' not found. Use 'list-trips' to see available ones.")
        sys.exit(ERROR_TRIP_NOT_FOUND)
    config = StorageManager._get_config() or {}
    config['active_trip'] = name
    StorageManager._save_config(config)
    click.echo(f"Switched back to trip: '{name}'." if name == 'default' else f"Switched to trip: '{name}'.")

# ----------------------------------------
# v2 新增：list-trips
# ----------------------------------------
@cli.command()
def list_trips():
    """列出所有已建立的旅遊帳本及其最後更新時間"""
    trips = StorageManager.list_trips()
    if not trips:
        click.echo("No trips found. Run 'init' to create one.")
        return
    config = StorageManager._get_config() or {}
    active = config.get('active_trip', '')
    click.echo(f"{'Name':<20} | {'Last Updated':<25} | Status")
    click.echo("-" * 60)
    import datetime
    for name, mtime in trips:
        ts = datetime.datetime.fromtimestamp(mtime).strftime('%Y-%m-%d %H:%M:%S')
        flag = f"{UI.GREEN}(Active){UI.END}" if name == active else ""
        click.echo(f"{name:<20} | {ts:<25} | {flag}")

# ----------------------------------------
# 原有指令（最小化修改）
# ----------------------------------------
@cli.command()
@click.option('--name', required=True, help='成員姓名')
def add_person(name):
    """新增參與成員"""
    data = StorageManager.load()
    if any(m['name'] == name for m in data['members']):
        click.echo(f"Member {name} already exists.")
        return
    data['members'].append({"name": name, "balance": 0.0})
    StorageManager.save(data)
    click.echo(f"Added member: {name}")

# ----------------------------------------
# 內部輔助函式：分帳邏輯提取
# ----------------------------------------
def _calculate_shares(amount, members_str, method):
    """將分帳邏輯獨立出來，供 add 與 update 指令共用。"""
    shares = {}
    detail_msg = ""

    if method == 'equal':
        names = [n.strip() for n in members_str.split(',')]
        share = amount / len(names)
        shares = {name: share for name in names}
        detail_msg = f"({len(names)} people split, ${share:.2f} each)"

    elif method == 'ratio':
        parts = [p.split(':') for p in members_str.split(',')]
        total_ratios = sum(float(p[1]) for p in parts)
        for name, ratio in parts:
            shares[name.strip()] = amount * (float(ratio) / total_ratios)
        detail_msg = "(Ratio split)"

    elif method == 'fixed':
        parts = [p.split(':') for p in members_str.split(',')]
        current_sum = sum(float(p[1]) for p in parts)
        if abs(current_sum - amount) > 0.01:
            raise ValueError(f"Fixed amounts total (${current_sum}) must match total (${amount}).")
        for name, val in parts:
            shares[name.strip()] = float(val)
        detail_msg = "(Fixed split)"

    return shares, detail_msg

# ----------------------------------------
# add-expense：新增 --category 參數
# ----------------------------------------
@cli.command()
@click.option('--amount', type=float, required=True, help='總金額')
@click.option('--payer', required=True, help='支付者')
@click.option('--item', required=True, help='消費項目名稱')
@click.option('--members', required=True, help='參與名單。平分: "A,B"; 比例: "A:2,B:1"; 固定: "A:100,B:50"')
@click.option('--method', type=click.Choice(['equal', 'ratio', 'fixed']), default='equal', help='分帳方法')
@click.option('--category', default='未分類', help='消費類別（預設：未分類）')  # v2 新增
def add_expense(amount, payer, item, members, method, category):
    """新增一筆消費紀錄 (支援三種分帳邏輯)"""
    data = StorageManager.load()
    all_member_names = [m['name'] for m in data['members']]

    if payer not in all_member_names:
        click.echo(f"Error: Payer '{payer}' not found.")
        sys.exit(ERROR_PAYER_NOT_FOUND)

    try:
        shares, detail_msg = _calculate_shares(amount, members, method)
    except ValueError as e:
        click.echo(f"Error: {e}")
        sys.exit(ERROR_INVALID_FORMAT)
    except Exception as e:
        click.echo(f"Error parsing members format: {e}")
        sys.exit(ERROR_INVALID_FORMAT)

    for name in shares:
        if name not in all_member_names:
            click.echo(f"Error: Member '{name}' not found.")
            sys.exit(ERROR_PAYER_NOT_FOUND)

    if payer not in shares:
        click.echo(f"Error: Payer '{payer}' must be included in the split members.")
        sys.exit(ERROR_PAYER_EXCLUDED)

    new_id = data.get('last_id', 0) + 1
    new_expense = {
        "id": new_id,
        "amount": amount,
        "payer": payer,
        "item": item,
        "category": category,   # v2 新增
        "method": method,
        "participants": list(shares.keys()),
        "shares": shares
    }

    data['expenses'].append(new_expense)
    data['last_id'] = new_id

    _recalculate_all_balances(data)
    StorageManager.save(data)

    if category != '未分類':
        click.echo(f"Successfully recorded [ID: {new_id}] in category '{category}'")
    else:
        click.echo(f"Successfully recorded [ID: {new_id}]")
    click.echo(f"Detail: {payer} paid ${amount} for '{item}' {detail_msg}")

# ----------------------------------------
# update-expense：新增 --category 參數
# ----------------------------------------
@cli.command()
@click.option('--id', type=int, required=True, help='支出 ID')
@click.option('--amount', type=float, help='新的總金額')
@click.option('--item', help='新的消費項目名稱')
@click.option('--members', help='新的分帳名單/比例')
@click.option('--method', type=click.Choice(['equal', 'ratio', 'fixed']), help='新的分帳方法')
@click.option('--category', help='新的消費類別')  # v2 新增
def update_expense(id, amount, item, members, method, category):
    """根據 ID 修改消費內容，並自動重新計算分帳數據"""
    data = StorageManager.load()

    expense = next((e for e in data['expenses'] if e['id'] == id), None)
    if not expense:
        click.echo(f"Error: Expense ID {id} not found.")
        sys.exit(ERROR_PAYER_NOT_FOUND)

    # v2 新增：只改類別的快速路徑
    if category is not None and amount is None and item is None and members is None and method is None:
        expense['category'] = category
        _recalculate_all_balances(data)
        StorageManager.save(data)
        click.echo(f"Successfully updated category to '{category}'.")
        return

    if item is not None:
        expense['item'] = item

    if category is not None:  # v2 新增
        expense['category'] = category

    if members is not None or method is not None:
        new_method = method if method else expense['method']
        new_members = members if members else ",".join(expense['shares'].keys())
        new_amount = amount if amount is not None else expense['amount']

        try:
            shares, _ = _calculate_shares(new_amount, new_members, new_method)
            expense['shares'] = shares
            expense['method'] = new_method
            expense['participants'] = list(shares.keys())
            if amount is not None: expense['amount'] = amount
        except Exception as e:
            click.echo(f"Update failed: {e}")
            sys.exit(ERROR_INVALID_FORMAT)

    elif amount is not None:
        old_amount = expense['amount']
        expense['amount'] = amount

        if expense['method'] == 'equal':
            count = len(expense['shares'])
            expense['shares'] = {name: amount / count for name in expense['shares']}
        elif expense['method'] == 'ratio':
            scale = amount / old_amount
            expense['shares'] = {name: val * scale for name, val in expense['shares'].items()}
        elif expense['method'] == 'fixed':
            click.echo("Warning: Total amount updated in 'fixed' mode. Please check if individual amounts need adjustment.")

    _recalculate_all_balances(data)
    StorageManager.save(data)
    click.echo(f"Successfully updated expense ID {id} and recalculated all balances.")

@cli.command()
@click.option('--id', type=int, required=True, help='要刪除的支出 ID')
def delete_expense(id):
    """根據 ID 刪除該筆消費"""
    data = StorageManager.load()

    original_count = len(data['expenses'])
    data['expenses'] = [e for e in data['expenses'] if e['id'] != id]

    if len(data['expenses']) == original_count:
        click.echo(f"Error: Expense ID {id} not found.")
        sys.exit(ERROR_PAYER_NOT_FOUND)

    _recalculate_all_balances(data)
    StorageManager.save(data)
    click.echo(f"Deleted expense ID {id}. Balances recalculated.")

# ----------------------------------------
# list-expenses：新增 Category 欄位
# ----------------------------------------
@cli.command()
def list_expenses():
    """列出目前所有已記錄的支出明細"""
    data = StorageManager.load()
    if not data['expenses']:
        click.echo("No expenses recorded.")
        return

    click.echo(f"{'ID':<4} | {'Payer':<10} | {'Item':<15} | {'Amount':<10} | {'Category':<12} | {'Method'}")
    click.echo("-" * 72)
    for e in data['expenses']:
        cat = e.get('category', '未分類')
        click.echo(f"{e['id']:<4} | {e['payer']:<10} | {e['item']:<15} | {e['amount']:<10} | {cat:<12} | {e['method']}")

@cli.command()
def status():
    """顯示目前各成員的餘額（綠色應收，紅色應付）"""
    data = StorageManager.load()
    click.echo(f"{UI.BOLD}💰 目前餘額狀態：{UI.END}")
    for m in data['members']:
        if m['balance'] > 0.01:
            color = UI.GREEN
            tag = "(應收)"
        elif m['balance'] < -0.01:
            color = UI.RED
            tag = "(應付)"
        else:
            color = UI.END
            tag = "(結清)"
        click.echo(f"  {m['name']:<8}: {color}{m['balance']:+10.2f}{UI.END} {tag}")

# ----------------------------------------
# settle：payments 已在 _recalculate_all_balances 中扣除，無需額外修改
# ----------------------------------------
@cli.command()
def settle():
    """執行結算演算法，輸出轉帳建議"""
    data = StorageManager.load()
    results = SplitEngine.settle_debts(data['members'])

    if not results:
        click.echo("All debts are settled!")
    else:
        click.echo("Suggested Settlements (Minimize Transfers):")
        for line in results:
            click.echo(line)

# ----------------------------------------
# v2 新增：mark-paid
# ----------------------------------------
@cli.command()
@click.option('--from', 'from_member', required=True, help='還款者')
@click.option('--to', required=True, help='收款者')
@click.option('--amount', type=float, required=True, help='還款金額')
def mark_paid(from_member, to, amount):
    """紀錄還款歷史，此金額將在 settle 時被扣除"""
    import datetime
    data = StorageManager.load()
    all_names = [m['name'] for m in data['members']]

    if from_member not in all_names:
        click.echo(f"Error: Member '{from_member}' not found.")
        sys.exit(ERROR_PAYER_NOT_FOUND)
    if to not in all_names:
        click.echo(f"Error: Member '{to}' not found.")
        sys.exit(ERROR_PAYER_NOT_FOUND)

    # 警告：還款超過欠款金額
    debtor = next((m for m in data['members'] if m['name'] == from_member), None)
    if debtor and debtor['balance'] > -amount:
        click.echo(f"Warning: Amount exceeds current debt, but recorded anyway.")

    payment = {
        "from_member": from_member,
        "to": to,
        "amount": amount,
        "timestamp": datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    }
    data.setdefault('payments', []).append(payment)

    _recalculate_all_balances(data)
    StorageManager.save(data)
    click.echo(f"Payment recorded: {from_member} paid ${amount} to {to}.")

# ----------------------------------------
# report：新增消費類別分佈 + --all 旗標
# ----------------------------------------
@cli.command()
@click.option('--all', 'all_trips', is_flag=True, help='合併輸出所有帳本')
def report(all_trips):
    """生成精美的旅行財務總結報告"""
    UI.banner()

    if all_trips:
        trips = StorageManager.list_trips()
        if not trips:
            click.echo("No trips found.")
            return
        grand_total = 0.0
        for name, _ in trips:
            d = StorageManager.load(name)
            total = sum(e['amount'] for e in d['expenses'])
            grand_total += total
            click.echo(f"  {UI.BOLD}{name}{UI.END}: ${total:,.2f} ({len(d['expenses'])} 筆)")
        click.echo("-" * 40)
        click.echo(f"  {UI.BOLD}總計：${grand_total:,.2f}{UI.END}")
        return

    data = StorageManager.load()

    if not data['expenses']:
        click.echo(f"{UI.YELLOW}No records found. Start adding expenses!{UI.END}")
        return

    total_spent = sum(e['amount'] for e in data['expenses'])
    paid_totals = {m['name']: 0.0 for m in data['members']}
    for e in data['expenses']:
        paid_totals[e['payer']] += e['amount']

    top_spender = max(paid_totals, key=paid_totals.get)

    # v2 新增：消費類別統計
    category_totals = {}
    for e in data['expenses']:
        cat = e.get('category', '未分類')
        category_totals[cat] = category_totals.get(cat, 0.0) + e['amount']

    click.echo(f"{UI.BOLD}📊 旅行財務摘要 (Trip Summary){UI.END}")
    click.echo(f"  • 總開銷：{UI.GREEN}${total_spent:,.2f}{UI.END}")
    click.echo(f"  • 總項目：{len(data['expenses'])} 筆紀錄")
    click.echo(f"  • 參與人數：{len(data['members'])} 人")
    click.echo("-" * 40)

    click.echo(f"{UI.BOLD}🏆 支付貢獻度 (Contribution){UI.END}")
    for name, amt in sorted(paid_totals.items(), key=lambda x: x[1], reverse=True):
        bar = "█" * int((amt / (total_spent or 1)) * 20)
        click.echo(f"  {name:<6} | {UI.BLUE}{bar:<20}{UI.END} ${amt:>8.2f}")

    # v2 新增：類別分佈
    click.echo("-" * 40)
    click.echo(f"{UI.BOLD}🗂️  消費類別分佈 (Category Breakdown){UI.END}")
    for cat, amt in sorted(category_totals.items(), key=lambda x: x[1], reverse=True):
        pct = (amt / total_spent * 100) if total_spent else 0
        bar = "█" * int(pct / 5)
        click.echo(f"  {cat:<10} | {UI.YELLOW}{bar:<20}{UI.END} ${amt:>8.2f} ({pct:.1f}%)")

    click.echo("-" * 40)
    click.echo(f"💡 {UI.YELLOW}提示：{UI.END}這趟旅行的「大金主」是 {UI.BOLD}{top_spender}{UI.END}！")
    click.echo(f"執行 {UI.BOLD}'settle'{UI.END} 來查看最終轉帳建議。")

# ----------------------------------------
# v2 新增：export
# ----------------------------------------
@cli.command()
@click.option('--format', 'fmt', type=click.Choice(['md', 'txt']), default='md', help='輸出格式')
@click.option('--all', 'all_trips', is_flag=True, help='每個帳本各自產生一份獨立檔案')
def export(fmt, all_trips):
    """匯出當前帳本為易讀的 Markdown 或純文字檔"""
    trips_to_export = []

    if all_trips:
        trips_to_export = [name for name, _ in StorageManager.list_trips()]
    else:
        trips_to_export = [StorageManager.get_active_trip()]

    for trip_name in trips_to_export:
        data = StorageManager.load(trip_name)
        filename = f"{trip_name}_report.{fmt}"

        total_spent = sum(e['amount'] for e in data['expenses'])

        if fmt == 'md':
            lines = [
                f"# 旅行帳本報告：{trip_name}\n",
                f"**總開銷**：${total_spent:,.2f}  ",
                f"**成員**：{', '.join(m['name'] for m in data['members'])}\n",
                "## 支出明細\n",
                "| ID | Payer | Item | Amount | Category | Method |",
                "|---|---|---|---|---|---|",
            ]
            for e in data['expenses']:
                lines.append(f"| {e['id']} | {e['payer']} | {e['item']} | ${e['amount']} | {e.get('category','未分類')} | {e['method']} |")

            lines.append("\n## 餘額狀態\n")
            for m in data['members']:
                tag = "應收" if m['balance'] > 0.01 else ("應付" if m['balance'] < -0.01 else "結清")
                lines.append(f"- **{m['name']}**：{m['balance']:+.2f} ({tag})")

            if data.get('payments'):
                lines.append("\n## 還款紀錄\n")
                for p in data['payments']:
                    lines.append(f"- {p['from_member']} → {p['to']}：${p['amount']} ({p['timestamp']})")

            lines.append("\n## 結算建議\n")
            results = SplitEngine.settle_debts(data['members'])
            if results:
                for r in results:
                    lines.append(f"- {r}")
            else:
                lines.append("- 所有債務已結清！")

            content = "\n".join(lines) + "\n"

        else:  # txt
            lines = [
                f"旅行帳本報告：{trip_name}",
                f"總開銷：${total_spent:,.2f}",
                f"成員：{', '.join(m['name'] for m in data['members'])}",
                "",
                "【支出明細】",
            ]
            for e in data['expenses']:
                lines.append(f"  [{e['id']}] {e['payer']} 付了 ${e['amount']} for {e['item']} ({e.get('category','未分類')})")
            lines.append("")
            lines.append("【餘額狀態】")
            for m in data['members']:
                tag = "應收" if m['balance'] > 0.01 else ("應付" if m['balance'] < -0.01 else "結清")
                lines.append(f"  {m['name']}: {m['balance']:+.2f} ({tag})")
            lines.append("")
            lines.append("【結算建議】")
            results = SplitEngine.settle_debts(data['members'])
            if results:
                for r in results:
                    lines.append(f"  {r}")
            else:
                lines.append("  所有債務已結清！")

            content = "\n".join(lines) + "\n"

        try:
            with open(filename, "w", encoding="utf-8") as f:
                f.write(content)
            click.echo(f"Successfully exported ledger to '{filename}'")
        except OSError:
            click.echo(f"Error: Cannot write to file {filename}.")
            sys.exit(ERROR_CANNOT_WRITE)

if __name__ == '__main__':
    cli()