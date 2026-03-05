import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from datetime import datetime, timedelta

# =============================================================================
# 設定（Streamlit in Snowflake 互換性のため埋め込み）
# =============================================================================

# アプリケーション設定
APP_TITLE = "Snowflake クレジット利用状況ダッシュボード"
APP_ICON = "❄️"
DEFAULT_DATE_RANGE_DAYS = 30

# データベース設定
BILLING_SCHEMA = "SNOWFLAKE.BILLING"
CACHE_TTL_SECONDS = 3600  # 1時間

# ビュー名
VIEWS = {
    "USAGE": "PARTNER_USAGE_IN_CURRENCY_DAILY",
    "BALANCE": "PARTNER_REMAINING_BALANCE_DAILY", 
    "CONTRACT": "PARTNER_CONTRACT_ITEMS",
    "RATES": "PARTNER_RATE_SHEET_DAILY"
}

# チャート設定
CHART_HEIGHT = 400
CHART_COLORS = {
    "primary": "#1f77b4",
    "secondary": "#ff7f0e",
    "success": "#2ca02c",
    "warning": "#d62728",
    "info": "#9467bd"
}

# 利用タイプの表示名マッピング
USAGE_TYPE_DISPLAY = {
    # コアサービス
    "compute": "💻 コンピュート",
    "storage": "💾 ストレージ",
    "data transfer": "🌐 データ転送",
    "cloud services": "☁️ クラウドサービス",
    # データパイプライン & ストリーミング
    "snowpipe": "🚰 Snowpipe",
    "streams": "🌊 Streams",
    "serverless tasks": "⚡ タスク",
    "dynamic tables": "🔄 Dynamic Tables",
    # アプリ & 開発者プラットフォーム
    "snowpark": "🐍 Snowpark",
    "streamlit": "📱 Streamlit",
    # 最適化
    "automatic clustering": "♻️ 自動クラスタリング",
    "materialized views": "📊 マテリアライズドビュー",
    "search optimization": "🔍 検索最適化",
    # AI / Cortex スイート
    "cortex": "🤖 Cortex AI Functions",
    "cortex analyst": "💬 Cortex Analyst",
    "cortex search": "🔎 Cortex Search",
    "cortex code": "💡 Cortex Code",
    "snowflake intelligence": "✨ Snowflake Intelligence",
    "ml functions": "🧠 ML Functions",
}

# 残高ソースの表示名
BALANCE_SOURCE_DISPLAY = {
    "capacity": "📦 キャパシティ",
    "rollover": "🔄 ロールオーバー", 
    "free usage": "🎁 無料利用",
    "overage": "⚠️ 超過",
    "rebate": "💰 リベート"
}

# エクスポートファイル名テンプレート
EXPORT_TEMPLATES = {
    "usage": "usage_data_{start_date}_{end_date}.csv",
    "balance": "balance_data_{start_date}_{end_date}.csv", 
    "contract": "contract_data.csv"
}

# UIメッセージ
MESSAGES = {
    "no_data": "選択した条件に該当するデータが見つかりません。",
    "loading": "データを読み込み中...",
    "connection_error": "Snowflake に接続できません。接続設定を確認してください。",
    "permission_error": "アクセスが拒否されました。BILLING スキーマへの権限を確認してください。",
    "data_refresh": "データは1時間ごとに更新されます。最新情報を取得するには、ページを更新してください。"
}

# クエリ設定
QUERY_LIMITS = {
    "max_rows": 100000,
    "timeout_seconds": 300
}

# 機能フラグ
FEATURES = {
    "export_enabled": True,
    "advanced_filters": False,
    "real_time_refresh": False,
    "email_reports": False
}

# デモモードフラグ - 環境変数で自動検出、Snowflake 外ではデフォルトで True
import os
USE_DEMO_DATA = os.environ.get("USE_DEMO_DATA", "true").lower() != "false"

# デモデータ設定 - さまざまな利用パターンを持つ5社の顧客
DEMO_CUSTOMERS = [
    {"name": "富士テクノロジーズ株式会社", "org": "富士テクノロジーズグループ", "contract": "FJT-2024-001", "tier": "enterprise", "usage_multiplier": 1.5, "industry": "製造業"},
    {"name": "桜データソリューションズ", "org": "桜データホールディングス", "contract": "SDK-2024-002", "tier": "standard", "usage_multiplier": 0.6, "industry": "テクノロジー"},
    {"name": "東京クラウドサービス株式会社", "org": "東京クラウドグループ", "contract": "TCS-2024-003", "tier": "enterprise", "usage_multiplier": 2.2, "industry": "データ分析"},
    {"name": "大和アナリティクス", "org": "大和アナリティクスグループ", "contract": "YAA-2024-004", "tier": "business_critical", "usage_multiplier": 3.0, "industry": "金融サービス"},
    {"name": "北斗システムズ株式会社", "org": "北斗システムズ", "contract": "HKS-2024-005", "tier": "standard", "usage_multiplier": 0.3, "industry": "小売業"},
]

# 各顧客は1つ以上の Snowflake アカウントを持てます。
# 各アカウントには固有の ACCOUNT_NAME、ACCOUNT_LOCATOR、固定の REGION があります。
# これは実際の SNOWFLAKE.BILLING スキーマで各行が特定のアカウントに紐づく構造を反映しています。
DEMO_ACCOUNTS = {
    "富士テクノロジーズ株式会社": [
        {"account_name": "fuji_tech_prod",  "account_locator": "FJT38291", "region": "AWS_AP_NORTHEAST_1"},
        {"account_name": "fuji_tech_us",    "account_locator": "FJT74512", "region": "AWS_US_EAST_1"},
    ],
    "桜データソリューションズ": [
        {"account_name": "sakura_data_main",  "account_locator": "SDK20483", "region": "AWS_AP_NORTHEAST_1"},
    ],
    "東京クラウドサービス株式会社": [
        {"account_name": "tokyo_cloud_jp",    "account_locator": "TCS51729", "region": "AWS_AP_NORTHEAST_1"},
        {"account_name": "tokyo_cloud_azure", "account_locator": "TCS83064", "region": "AZURE_EASTUS2"},
    ],
    "大和アナリティクス": [
        {"account_name": "yamato_analytics_prod", "account_locator": "YAA94271", "region": "AWS_AP_NORTHEAST_1"},
        {"account_name": "yamato_analytics_dev",  "account_locator": "YAA38156", "region": "AWS_US_WEST_2"},
        {"account_name": "yamato_analytics_eu",   "account_locator": "YAA62904", "region": "AWS_EU_WEST_1"},
    ],
    "北斗システムズ株式会社": [
        {"account_name": "hokuto_sys_main",   "account_locator": "HKS15738", "region": "AWS_AP_NORTHEAST_1"},
    ],
}

# デモ契約の日付と金額の単一ソース。
# generate_demo_contract_data と generate_demo_balance_data の両方がここから読み取るため、
# 2つのデータセットは常に整合性が保たれます。
DEMO_CONTRACT_INFO = {
    # 契約中盤、健全なペース
    '富士テクノロジーズ株式会社':     {'amount': 150000, 'days_ago': 180, 'duration': 365},
    # 初期段階、まだ立ち上げ中
    '桜データソリューションズ':       {'amount':  45000, 'days_ago':  90, 'duration': 365},
    # 契約終了間近 — 更新の会話が必要
    '東京クラウドサービス株式会社':  {'amount': 300000, 'days_ago': 270, 'duration': 365},
    # 新規 — 余裕あり
    '大和アナリティクス': {'amount': 600000, 'days_ago':  45, 'duration': 365},
    # 期限切れ間近 かつ 残高僅少 — 二重の緊急性
    '北斗システムズ株式会社':    {'amount':  15000, 'days_ago': 330, 'duration': 365},
}

# 機能ごとのアップセルユースケース — 機能活用状況タブで表示
FEATURE_USECASES = {
    "cortex":               "AIアプリの構築、ドキュメントの要約、データの分類、コンテンツの生成が可能 — ML の専門知識や外部ツールは不要",
    "ml functions":         "組み込みの予測・異常検知機能 — データサイエンスチームなしで、あらゆるデータセットのトレンドや異常値を発見",
    "snowpark":             "Python、Java、Scala による変換処理や ML ワークロードを Snowflake 内でネイティブに実行 — データ移動も Spark クラスターも不要",
    "search optimization":  "大規模テーブルのポイントルックアップクエリを劇的に高速化 — インタラクティブアプリ、ダッシュボード、API バックエンドに最適",
    "snowpipe":             "スケジュールバッチロードを継続的な自動データ取り込みに置き換え — データは必要な時に常に最新",
    "streams":              "テーブル上のすべての INSERT、UPDATE、DELETE を追跡し、Change Data Capture を使ってイベント駆動型のインクリメンタルパイプラインを構築",
    "serverless tasks":     "Snowflake で最も採用されている機能の一つ — コンピュートの管理なしで、データパイプラインをスケジュール実行・オーケストレーション",
    "dynamic tables":       "期待する結果を宣言するだけで、Snowflake がいつどのように更新するかを自動で判断 — 複雑な ETL パイプラインに代わるモダンな手法",
    "automatic clustering": "データ増加に伴う大規模テーブルのパフォーマンスを手動チューニングなしで維持 — クエリは自動的に高速なまま",
    "materialized views":   "高コストなクエリの結果を事前計算しキャッシュ — ダッシュボードや繰り返しの分析ワークロードをほぼ瞬時に読み込み",
    "streamlit":            "インタラクティブなデータアプリやダッシュボードを Snowflake 内でネイティブに構築・共有 — 外部ホスティングもデータコピーも不要",
    "cortex analyst":       "自然言語でデータに質問し、SQL ベースの回答を即座に取得 — 誰でも使えるセルフサービス分析",
    "cortex search":        "あらゆるアプリケーションにセマンティック検索を追加 — 正確なキーワードが一致しなくても関連する結果を返答",
    "cortex code":          "Snowflake 内での AI アシスト SQL・Python 生成 — コードの作成、説明、デバッグをより速く",
    "snowflake intelligence": "Snowflake の統合 AI レイヤー — 対話型分析、インテリジェント検索、自動エージェントを一か所に統合",
}

# =============================================================================
# デモデータ生成関数
# =============================================================================
import numpy as np
import random

def generate_demo_usage_data(start_date, end_date):
    """5社の顧客のリアルなデモ利用データを生成"""
    random.seed(42)
    np.random.seed(42)

    # ティアごとの機能セット — 上位ティアでは AI/ML や高度な機能が利用可能
    TIER_FEATURES = {
        'standard': {
            'compute': 0.45, 'storage': 0.25, 'data transfer': 0.15, 'cloud services': 0.10,
            'serverless tasks': 0.05,
        },
        'business_critical': {
            'compute': 0.35, 'storage': 0.17, 'data transfer': 0.09, 'cloud services': 0.07,
            'snowpipe': 0.05, 'serverless tasks': 0.05, 'dynamic tables': 0.04,
            'snowpark': 0.05, 'streams': 0.03, 'search optimization': 0.02,
            'streamlit': 0.02, 'cortex': 0.03, 'cortex analyst': 0.03,
        },
        'enterprise': {
            'compute': 0.30, 'storage': 0.12, 'data transfer': 0.08, 'cloud services': 0.06,
            'snowpipe': 0.05, 'serverless tasks': 0.04, 'automatic clustering': 0.03,
            'dynamic tables': 0.04, 'streams': 0.03, 'snowpark': 0.05,
            'streamlit': 0.02, 'search optimization': 0.01,
            'cortex': 0.04, 'ml functions': 0.03,
            'cortex analyst': 0.03, 'cortex search': 0.02, 'cortex code': 0.02,
            'snowflake intelligence': 0.03,
        },
    }

    balance_sources = ['capacity', 'rollover']

    data = []
    date_range = pd.date_range(start=start_date, end=end_date)

    for customer in DEMO_CUSTOMERS:
        accounts = DEMO_ACCOUNTS.get(customer['name'], [
            {"account_name": customer['name'].replace(' ', '_').lower() + "_main",
             "account_locator": f"UNK{abs(hash(customer['name'])) % 100000:05d}",
             "region": "AWS_US_EAST_1"}
        ])
        # 合計利用量を顧客のアカウント間で分割（最初のアカウントが最も多くの負荷を担当）
        account_weights = [0.6] + [0.4 / max(len(accounts) - 1, 1)] * (len(accounts) - 1) if len(accounts) > 1 else [1.0]
        base_daily_credits = 100 * customer['usage_multiplier']
        type_multipliers = TIER_FEATURES.get(customer['tier'], TIER_FEATURES['standard'])

        for date in date_range:
            day_factor = 0.4 if date.weekday() >= 5 else 1.0
            trend_factor = 1 + (date - date_range[0]).days * 0.002

            for acct, weight in zip(accounts, account_weights):
                random_factor = np.random.uniform(0.7, 1.3)
                for usage_type, multiplier in type_multipliers.items():
                    credits = base_daily_credits * weight * multiplier * day_factor * trend_factor * random_factor
                    credits = max(0, credits + np.random.normal(0, credits * 0.1))

                    if credits > 0.01:
                        cost = credits * 3.00  # 1クレジット = $3
                        data.append({
                            'SOLD_TO_ORGANIZATION_NAME': customer['org'],
                            'SOLD_TO_CUSTOMER_NAME': customer['name'],
                            'SOLD_TO_CONTRACT_NUMBER': customer['contract'],
                            'ACCOUNT_NAME': acct['account_name'],
                            'ACCOUNT_LOCATOR': acct['account_locator'],
                            'REGION': acct['region'],
                            'SERVICE_LEVEL': customer['tier'],
                            'USAGE_DATE': date.date(),
                            'USAGE_TYPE': usage_type,
                            'CURRENCY': 'USD',
                            'CREDITS_USED': round(credits, 4),
                            'USAGE_IN_CURRENCY': round(cost, 2),
                            'BALANCE_SOURCE': random.choice(balance_sources)
                        })
    
    df = pd.DataFrame(data)
    df['USAGE_DATE'] = pd.to_datetime(df['USAGE_DATE']).dt.date
    return df

def generate_demo_balance_data(start_date, end_date):
    """契約データと整合する残高データを生成。

    start_date 時点の開始残高 = 契約金額 - 契約開始日（today-180d）から
    start_date までに消費された分。これにより、残高枯渇日数と超過日数は
    同じ消費レートから導出されます。
    """
    random.seed(42)
    np.random.seed(42)

    # ロールオーバー = 契約額の5%、最初の90日以内に完全消費
    ROLLOVER_PCT   = 0.05
    ROLLOVER_DAYS  = 90

    today = datetime.now().date()

    # start_date を date オブジェクトに正規化
    if hasattr(start_date, 'date'):
        bal_start = start_date.date()
    else:
        bal_start = start_date

    data = []
    date_range = pd.date_range(start=start_date, end=end_date)

    for customer in DEMO_CUSTOMERS:
        info            = DEMO_CONTRACT_INFO.get(customer['name'], {'amount': 50000, 'days_ago': 180, 'duration': 365})
        contract_amount = info['amount']
        contract_start  = today - timedelta(days=info['days_ago'])
        daily_burn      = 100 * customer['usage_multiplier'] * 3.00  # 1クレジット = $3

        # この顧客の契約開始日から残高ウィンドウ開始日までの経過日数
        days_elapsed = max(0, (bal_start - contract_start).days)

        # bal_start 時点のキャパシティ残高
        capacity_bal = max(0.0, contract_amount - daily_burn * days_elapsed)

        # ロールオーバーは契約の最初の ROLLOVER_DAYS 日間で直線的に消費、その後はゼロ
        rollover_total = contract_amount * ROLLOVER_PCT
        rollover_bal   = max(0.0, rollover_total * (1.0 - days_elapsed / ROLLOVER_DAYS))

        # 無料利用分はロールオーバーより先に消費、bal_start 時点では使い切り済みと仮定
        free_bal = 0.0

        for date in date_range:
            # 消費順序: 無料 → ロールオーバー → キャパシティ
            remaining = daily_burn * np.random.uniform(0.8, 1.2)

            if free_bal > 0:
                consumed  = min(free_bal, remaining)
                free_bal -= consumed
                remaining -= consumed

            if rollover_bal > 0 and remaining > 0:
                consumed     = min(rollover_bal, remaining)
                rollover_bal -= consumed
                remaining    -= consumed

            if remaining > 0:
                capacity_bal = max(0.0, capacity_bal - remaining)

            data.append({
                'SOLD_TO_ORGANIZATION_NAME':  customer['org'],
                'SOLD_TO_CUSTOMER_NAME':      customer['name'],
                'SOLD_TO_CONTRACT_NUMBER':    customer['contract'],
                'BALANCE_DATE':               date.date(),
                'CURRENCY':                   'USD',
                'FREE_USAGE_BALANCE':         0.0,
                'CAPACITY_BALANCE':           round(capacity_bal,   2),
                'ON_DEMAND_CONSUMPTION_BALANCE': 0,
                'ROLLOVER_BALANCE':           round(rollover_bal,   2),
            })

    df = pd.DataFrame(data)
    df['BALANCE_DATE'] = pd.to_datetime(df['BALANCE_DATE']).dt.date
    return df

def generate_demo_contract_data():
    """5社の顧客のリアルなデモ契約データを生成"""
    data = []
    today = datetime.now().date()

    for customer in DEMO_CUSTOMERS:
        info  = DEMO_CONTRACT_INFO.get(customer['name'], {'amount': 50000, 'days_ago': 180, 'duration': 365})
        start = today - timedelta(days=info['days_ago'])
        end   = start + timedelta(days=info['duration'])

        data.append({
            'SOLD_TO_CUSTOMER_NAME':    customer['name'],
            'SOLD_TO_CONTRACT_NUMBER':  customer['contract'],
            'START_DATE':               start,
            'END_DATE':                 end,
            'AMOUNT':                   info['amount'],
            'CURRENCY':                 'USD',
            'CONTRACT_ITEM':            'Snowflake Credits',
        })

    return pd.DataFrame(data)

def generate_demo_customer_list():
    """デモ顧客リストを生成"""
    return ["全顧客"] + [c['name'] for c in DEMO_CUSTOMERS]

# =============================================================================
# ユーティリティ関数（Streamlit in Snowflake 互換性のため埋め込み）
# =============================================================================

def format_currency(amount, currency="USD"):
    """通貨を適切な記号とフォーマットで表示"""
    try:
        if pd.isna(amount) or amount == 0:
            return f"0.00 {currency}"
        
        formatted = f"{amount:,.2f}"
        
        currency_symbols = {
            "USD": "$",
            "EUR": "€", 
            "GBP": "£",
            "JPY": "¥"
        }
        
        symbol = currency_symbols.get(currency, currency)
        return f"{symbol}{formatted}" if symbol != currency else f"{formatted} {currency}"
        
    except Exception:
        return f"0.00 {currency}"

def format_credits(credits):
    """クレジット値を適切な数値フォーマットで表示"""
    try:
        if pd.isna(credits) or credits == 0:
            return "0.00"
        
        if credits >= 1000000:
            return f"{credits/1000000:.2f}M"
        elif credits >= 1000:
            return f"{credits/1000:.2f}K"
        else:
            return f"{credits:,.2f}"
            
    except Exception:
        return "0.00"

def get_date_range_options():
    """定義済みの日付範囲オプションを取得"""
    today = datetime.now().date()
    
    return {
        "過去7日間": (today - timedelta(days=7), today),
        "過去30日間": (today - timedelta(days=30), today),
        "過去90日間": (today - timedelta(days=90), today),
        "今月": (today.replace(day=1), today),
        "先月": get_last_month_range(),
        "カスタム": None
    }

def get_last_month_range():
    """先月の日付範囲を取得"""
    today = datetime.now().date()
    first_day_this_month = today.replace(day=1)
    last_day_last_month = first_day_this_month - timedelta(days=1)
    first_day_last_month = last_day_last_month.replace(day=1)
    
    return (first_day_last_month, last_day_last_month)

def validate_date_range(start_date, end_date):
    """日付範囲の入力を検証"""
    if start_date > end_date:
        st.error("開始日は終了日より前に設定してください。")
        return False
    
    if (end_date - start_date).days > 365:
        st.warning("日付範囲が1年を超えています。パフォーマンスが低下する可能性があります。")
    
    return True

def clean_usage_data(df):
    """利用データをクリーニング・準備"""
    if df.empty:
        return df
    
    date_columns = ['USAGE_DATE']
    for col in date_columns:
        if col in df.columns:
            df[col] = pd.to_datetime(df[col]).dt.date
    
    numeric_columns = ['CREDITS_USED', 'USAGE_IN_CURRENCY']
    for col in numeric_columns:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0)
    
    return df

def clean_balance_data(df):
    """残高データをクリーニング・準備"""
    if df.empty:
        return df
    
    if 'BALANCE_DATE' in df.columns:
        df['BALANCE_DATE'] = pd.to_datetime(df['BALANCE_DATE']).dt.date
    
    balance_columns = ['FREE_USAGE_BALANCE', 'CAPACITY_BALANCE', 'ON_DEMAND_CONSUMPTION_BALANCE', 'ROLLOVER_BALANCE']
    for col in balance_columns:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0)
    
    if all(col in df.columns for col in balance_columns):
        df['TOTAL_BALANCE'] = (
            df['FREE_USAGE_BALANCE'] + 
            df['CAPACITY_BALANCE'] + 
            df['ROLLOVER_BALANCE']
        )
    
    return df

def get_usage_summary(usage_df):
    """利用データの概要統計を計算"""
    if usage_df.empty:
        return {}
    
    total_credits = usage_df['CREDITS_USED'].sum()
    total_cost = usage_df['USAGE_IN_CURRENCY'].sum()
    avg_daily_credits = usage_df.groupby('USAGE_DATE')['CREDITS_USED'].sum().mean()
    
    return {
        'total_credits': total_credits,
        'total_cost': total_cost,
        'avg_daily_credits': avg_daily_credits,
    }

def get_balance_summary(balance_df):
    """残高データの概要を計算"""
    if balance_df.empty:
        return {}
    
    latest = balance_df.loc[balance_df.groupby('SOLD_TO_CUSTOMER_NAME')['BALANCE_DATE'].idxmax()]
    
    return {
        'total_free_usage': latest['FREE_USAGE_BALANCE'].sum(),
        'total_capacity': latest['CAPACITY_BALANCE'].sum(),
        'total_rollover': latest['ROLLOVER_BALANCE'].sum(),
    }

def calculate_growth_rate(df, value_col, date_col):
    """前週比の成長率を計算"""
    if df.empty:
        return 0
    
    daily = df.groupby(date_col)[value_col].sum().reset_index()
    daily = daily.sort_values(date_col)
    
    if len(daily) < 14:
        return 0
    
    recent_week = daily.tail(7)[value_col].sum()
    previous_week = daily.iloc[-14:-7][value_col].sum()
    
    if previous_week == 0:
        return 0
    
    return round((recent_week - previous_week) / previous_week * 100, 1)

def export_to_csv(df, name):
    """データフレームを CSV にエクスポート"""
    try:
        return df.to_csv(index=False).encode('utf-8')
    except Exception:
        return None

# =============================================================================
# データ読み込み関数
# =============================================================================

def get_snowflake_session():
    """Snowflake セッションを取得（Streamlit in Snowflake 用）"""
    try:
        from snowflake.snowpark.context import get_active_session
        return get_active_session()
    except ImportError:
        return None
    except Exception:
        return None

def load_customer_list(session):
    """顧客リストを動的に読み込み"""
    if USE_DEMO_DATA:
        return generate_demo_customer_list()
    
    try:
        query = f"""
        SELECT DISTINCT SOLD_TO_CUSTOMER_NAME 
        FROM {BILLING_SCHEMA}.{VIEWS['USAGE']}
        ORDER BY SOLD_TO_CUSTOMER_NAME
        """
        df = session.sql(query).to_pandas()
        customers = df['SOLD_TO_CUSTOMER_NAME'].tolist()
        return ["全顧客"] + customers
    except Exception:
        return ["全顧客"]

@st.cache_data(ttl=CACHE_TTL_SECONDS)
def load_usage_data(_session, start_date, end_date, customer_filter, usage_type_filter):
    """利用データを読み込み"""
    if USE_DEMO_DATA:
        df = generate_demo_usage_data(start_date, end_date)
        if customer_filter and customer_filter != "全顧客":
            df = df[df['SOLD_TO_CUSTOMER_NAME'] == customer_filter]
        return clean_usage_data(df)
    
    try:
        query = f"""
        SELECT 
            SOLD_TO_ORGANIZATION_NAME,
            SOLD_TO_CUSTOMER_NAME,
            SOLD_TO_CONTRACT_NUMBER,
            ACCOUNT_NAME,
            ACCOUNT_LOCATOR,
            REGION,
            SERVICE_LEVEL,
            USAGE_DATE,
            USAGE_TYPE,
            CURRENCY,
            CREDITS_USED,
            USAGE_IN_CURRENCY,
            BALANCE_SOURCE
        FROM {BILLING_SCHEMA}.{VIEWS['USAGE']}
        WHERE USAGE_DATE BETWEEN '{start_date}' AND '{end_date}'
        """
        
        if customer_filter and customer_filter != "全顧客":
            query += f" AND SOLD_TO_CUSTOMER_NAME = '{customer_filter}'"
        
        if usage_type_filter:
            query += f" AND USAGE_TYPE = '{usage_type_filter}'"
        
        query += " ORDER BY USAGE_DATE DESC"
        
        df = _session.sql(query).to_pandas()
        return clean_usage_data(df)
    except Exception as e:
        st.error(f"利用データの読み込み中にエラーが発生しました: {e}")
        return pd.DataFrame()

@st.cache_data(ttl=CACHE_TTL_SECONDS)
def load_balance_data(_session, start_date, end_date, customer_filter):
    """残高データを読み込み"""
    if USE_DEMO_DATA:
        df = generate_demo_balance_data(start_date, end_date)
        if customer_filter and customer_filter != "全顧客":
            df = df[df['SOLD_TO_CUSTOMER_NAME'] == customer_filter]
        return clean_balance_data(df)
    
    try:
        query = f"""
        SELECT 
            SOLD_TO_ORGANIZATION_NAME,
            SOLD_TO_CUSTOMER_NAME,
            SOLD_TO_CONTRACT_NUMBER,
            BALANCE_DATE,
            CURRENCY,
            FREE_USAGE_BALANCE,
            CAPACITY_BALANCE,
            ON_DEMAND_CONSUMPTION_BALANCE,
            ROLLOVER_BALANCE
        FROM {BILLING_SCHEMA}.{VIEWS['BALANCE']}
        WHERE BALANCE_DATE BETWEEN '{start_date}' AND '{end_date}'
        """
        
        if customer_filter and customer_filter != "全顧客":
            query += f" AND SOLD_TO_CUSTOMER_NAME = '{customer_filter}'"
        
        query += " ORDER BY BALANCE_DATE DESC"
        
        df = _session.sql(query).to_pandas()
        return clean_balance_data(df)
    except Exception as e:
        st.error(f"残高データの読み込み中にエラーが発生しました: {e}")
        return pd.DataFrame()

@st.cache_data(ttl=CACHE_TTL_SECONDS)
def load_contract_data(_session, customer_filter):
    """契約データを読み込み"""
    if USE_DEMO_DATA:
        df = generate_demo_contract_data()
        if customer_filter and customer_filter != "全顧客":
            df = df[df['SOLD_TO_CUSTOMER_NAME'] == customer_filter]
        return df
    
    try:
        query = f"""
        SELECT 
            SOLD_TO_CUSTOMER_NAME,
            SOLD_TO_CONTRACT_NUMBER,
            START_DATE,
            END_DATE,
            AMOUNT,
            CURRENCY,
            CONTRACT_ITEM
        FROM {BILLING_SCHEMA}.{VIEWS['CONTRACT']}
        WHERE END_DATE >= CURRENT_DATE()
        """
        
        if customer_filter and customer_filter != "全顧客":
            query += f" AND SOLD_TO_CUSTOMER_NAME = '{customer_filter}'"
        
        df = _session.sql(query).to_pandas()
        if 'START_DATE' in df.columns:
            df['START_DATE'] = pd.to_datetime(df['START_DATE']).dt.date
        if 'END_DATE' in df.columns:
            df['END_DATE'] = pd.to_datetime(df['END_DATE']).dt.date
        return df
    except Exception as e:
        st.error(f"契約データの読み込み中にエラーが発生しました: {e}")
        return pd.DataFrame()

# =============================================================================
# ランレート計算
# =============================================================================

def calculate_overall_run_rate(usage_df, balance_df, period_days=30):
    """全体のランレートと枯渇予測を計算"""
    if usage_df.empty:
        return None

    max_date = usage_df['USAGE_DATE'].max()
    cutoff = max_date - timedelta(days=period_days)
    recent = usage_df[usage_df['USAGE_DATE'] > cutoff]

    if recent.empty:
        return None

    actual_days = max((max_date - recent['USAGE_DATE'].min()).days + 1, 1)
    total_credits = recent['CREDITS_USED'].sum()
    total_cost = recent['USAGE_IN_CURRENCY'].sum()

    daily_credits = total_credits / actual_days
    daily_cost = total_cost / actual_days

    total_balance = 0
    days_until_depletion = None
    if not balance_df.empty:
        latest = balance_df.loc[balance_df.groupby('SOLD_TO_CUSTOMER_NAME')['BALANCE_DATE'].idxmax()]
        total_balance = (
            latest['FREE_USAGE_BALANCE'].sum() +
            latest['CAPACITY_BALANCE'].sum() +
            latest['ROLLOVER_BALANCE'].sum()
        )
        if daily_cost > 0 and total_balance > 0:
            days_until_depletion = total_balance / daily_cost
        elif total_balance <= 0:
            days_until_depletion = 0

    return {
        'daily_rate_credits': daily_credits,
        'daily_rate_cost': daily_cost,
        'weekly_rate_credits': daily_credits * 7,
        'weekly_rate_cost': daily_cost * 7,
        'monthly_rate_credits': daily_credits * 30,
        'monthly_rate_cost': daily_cost * 30,
        'total_balance': total_balance,
        'days_until_depletion': days_until_depletion,
        'period_days': actual_days,
    }

def calculate_run_rate_by_customer(usage_df, balance_df, period_days=30):
    """顧客別ランレートを計算"""
    if usage_df.empty:
        return pd.DataFrame()

    max_date = usage_df['USAGE_DATE'].max()
    cutoff = max_date - timedelta(days=period_days)
    recent = usage_df[usage_df['USAGE_DATE'] > cutoff]

    if recent.empty:
        return pd.DataFrame()

    actual_days = max((max_date - recent['USAGE_DATE'].min()).days + 1, 1)

    customer_agg = recent.groupby('SOLD_TO_CUSTOMER_NAME').agg(
        total_credits=('CREDITS_USED', 'sum'),
        total_cost=('USAGE_IN_CURRENCY', 'sum')
    ).reset_index()

    customer_agg['daily_credits'] = customer_agg['total_credits'] / actual_days
    customer_agg['daily_cost'] = customer_agg['total_cost'] / actual_days
    customer_agg['monthly_credits'] = customer_agg['daily_credits'] * 30
    customer_agg['monthly_cost'] = customer_agg['daily_cost'] * 30

    return customer_agg

def calculate_contract_usage_metrics(usage_df, contract_df, run_rate_days=30):
    """契約利用メトリクスを計算"""
    if usage_df.empty or contract_df.empty:
        return {}

    today = datetime.now().date()
    metrics = {}

    for _, contract in contract_df.iterrows():
        customer = contract['SOLD_TO_CUSTOMER_NAME']
        contract_start = contract['START_DATE']
        contract_end = contract['END_DATE']
        capacity = contract['AMOUNT']
        currency = contract['CURRENCY']

        customer_usage = usage_df[
            (usage_df['SOLD_TO_CUSTOMER_NAME'] == customer) &
            (usage_df['USAGE_DATE'] >= contract_start) &
            (usage_df['USAGE_DATE'] <= contract_end)
        ]

        total_used = customer_usage['USAGE_IN_CURRENCY'].sum() if not customer_usage.empty else 0
        used_percent = (total_used / capacity * 100) if capacity > 0 else 0
        overage = max(0, total_used - capacity)

        days_in_contract = (contract_end - contract_start).days
        days_elapsed = (today - contract_start).days
        days_remaining = max(0, (contract_end - today).days)

        # ランレート計算
        max_date = customer_usage['USAGE_DATE'].max() if not customer_usage.empty else today
        cutoff = max_date - timedelta(days=run_rate_days)
        recent = customer_usage[customer_usage['USAGE_DATE'] > cutoff] if not customer_usage.empty else pd.DataFrame()
        actual_period = max((max_date - recent['USAGE_DATE'].min()).days + 1, 1) if not recent.empty else run_rate_days

        if not recent.empty:
            daily_run_rate = recent['USAGE_IN_CURRENCY'].sum() / actual_period
        else:
            daily_run_rate = total_used / max(days_elapsed, 1)

        annual_run_rate = daily_run_rate * 365

        # 超過日数の計算
        remaining_capacity = capacity - total_used
        if remaining_capacity <= 0:
            days_until_overage = 0
            overage_date = today
        elif daily_run_rate > 0:
            days_until_overage = remaining_capacity / daily_run_rate
            overage_date = today + timedelta(days=int(days_until_overage))
        else:
            days_until_overage = None
            overage_date = None

        metrics[customer] = {
            'contract_id': contract['SOLD_TO_CONTRACT_NUMBER'],
            'contract_start': contract_start,
            'contract_end': contract_end,
            'capacity_purchased': capacity,
            'currency': currency,
            'total_used': total_used,
            'used_percent': used_percent,
            'overage': overage,
            'days_in_contract': days_in_contract,
            'days_elapsed': days_elapsed,
            'days_remaining': days_remaining,
            'daily_run_rate': daily_run_rate,
            'annual_run_rate': annual_run_rate,
            'days_until_overage': days_until_overage,
            'overage_date': overage_date,
            'run_rate_period': actual_period,
        }

    return metrics

# =============================================================================
# カスタム CSS スタイル
# =============================================================================

def apply_custom_css():
    """カスタム CSS スタイルを適用"""
    st.markdown("""
    <style>
    .main-header {
        font-size: 2rem;
        font-weight: bold;
        color: #1f77b4;
        text-align: center;
        padding: 0.5rem 0;
    }
    .alert-warning {
        padding: 0.75rem 1rem;
        border-radius: 8px;
        border-left: 4px solid #ffc107;
        background: #fff3cd;
        color: #333333;
        margin-bottom: 0.75rem;
        font-size: 0.95rem;
    }
    .alert-info {
        padding: 0.75rem 1rem;
        border-radius: 8px;
        border-left: 4px solid #17a2b8;
        background: #d1ecf1;
        color: #333333;
        margin-bottom: 0.75rem;
        font-size: 0.95rem;
    }
    .alert-success {
        padding: 0.75rem 1rem;
        border-radius: 8px;
        border-left: 4px solid #28a745;
        background: #d4edda;
        color: #333333;
        margin-bottom: 0.75rem;
        font-size: 0.95rem;
    }
    </style>
    """, unsafe_allow_html=True)

apply_custom_css()

# =============================================================================
# チャート作成関数
# =============================================================================

def create_enhanced_trend_chart(df):
    """利用量とコストのトレンドチャートを作成"""
    if df.empty:
        return None
    
    daily = df.groupby('USAGE_DATE').agg(
        CREDITS_USED=('CREDITS_USED', 'sum'),
        USAGE_IN_CURRENCY=('USAGE_IN_CURRENCY', 'sum')
    ).reset_index()
    
    fig = make_subplots(
        rows=2, cols=1,
        shared_xaxes=True,
        subplot_titles=('クレジット利用トレンド', 'コストトレンド'),
        vertical_spacing=0.12
    )
    
    fig.add_trace(
        go.Scatter(x=daily['USAGE_DATE'], y=daily['CREDITS_USED'],
                  mode='lines+markers', name='クレジット',
                  line=dict(color=CHART_COLORS['primary'])),
        row=1, col=1
    )
    
    fig.add_trace(
        go.Scatter(x=daily['USAGE_DATE'], y=daily['USAGE_IN_CURRENCY'],
                  mode='lines+markers', name='コスト',
                  line=dict(color=CHART_COLORS['secondary'])),
        row=2, col=1
    )
    
    fig.update_layout(
        title="利用量とコストのトレンド",
        height=500,
        showlegend=True,
        hovermode='x unified'
    )
    
    fig.update_yaxes(title_text="クレジット", row=1, col=1)
    fig.update_yaxes(title_text="コスト (USD)", row=2, col=1)
    
    return fig

def create_contract_usage_chart(usage_df, contract_metrics, selected_customer):
    """契約消費量の推移チャートを作成"""
    metrics = contract_metrics.get(selected_customer)
    if not metrics:
        return None

    customer_usage = usage_df[
        (usage_df['SOLD_TO_CUSTOMER_NAME'] == selected_customer) &
        (usage_df['USAGE_DATE'] >= metrics['contract_start']) &
        (usage_df['USAGE_DATE'] <= metrics['contract_end'])
    ]

    if customer_usage.empty:
        return None

    daily = customer_usage.groupby('USAGE_DATE')['USAGE_IN_CURRENCY'].sum().reset_index()
    daily = daily.sort_values('USAGE_DATE')
    daily['CUMULATIVE'] = daily['USAGE_IN_CURRENCY'].cumsum()

    fig = make_subplots(specs=[[{"secondary_y": True}]])

    fig.add_trace(
        go.Bar(x=daily['USAGE_DATE'], y=daily['USAGE_IN_CURRENCY'],
               name='実績', marker_color=CHART_COLORS['primary'], opacity=0.5),
        secondary_y=False
    )

    # ランレートに基づく将来予測
    today = datetime.now().date()
    daily_rate = metrics['daily_run_rate']
    if daily_rate > 0 and today < metrics['contract_end']:
        future_dates = pd.date_range(start=today, end=metrics['contract_end'])
        last_cum = daily['CUMULATIVE'].iloc[-1] if not daily.empty else 0
        future_cum = [last_cum + daily_rate * (i + 1) for i in range(len(future_dates))]
        fig.add_trace(
            go.Scatter(x=future_dates, y=future_cum,
                      mode='lines', name='予測',
                      line=dict(color=CHART_COLORS['warning'], dash='dash')),
            secondary_y=True
        )

    fig.add_trace(
        go.Scatter(x=daily['USAGE_DATE'], y=daily['CUMULATIVE'],
                  mode='lines', name='累積消費額',
                  line=dict(color=CHART_COLORS['success'], width=2)),
        secondary_y=True
    )

    # キャパシティライン
    fig.add_hline(
        y=metrics['capacity_purchased'],
        line_dash="dot",
        line_color="red",
        annotation_text=f"契約キャパシティ: {format_currency(metrics['capacity_purchased'], metrics['currency'])}",
        secondary_y=True
    )

    fig.update_layout(
        height=400,
        hovermode='x unified',
        legend=dict(orientation='h', y=-0.2),
        margin=dict(t=20, b=80)
    )
    fig.update_yaxes(title_text="消費額", secondary_y=False)
    fig.update_yaxes(title_text="累積消費額", secondary_y=True)

    return fig

def create_usage_type_chart(df):
    """利用タイプ別内訳チャートを作成"""
    if df.empty:
        return None
    
    usage_by_type = df.groupby('USAGE_TYPE').agg(
        CREDITS_USED=('CREDITS_USED', 'sum'),
        COST=('USAGE_IN_CURRENCY', 'sum')
    ).reset_index()
    
    usage_by_type['Feature'] = usage_by_type['USAGE_TYPE'].apply(
        lambda x: USAGE_TYPE_DISPLAY.get(x, x.title())
    )
    usage_by_type = usage_by_type.sort_values('CREDITS_USED', ascending=True)
    
    fig = go.Figure()
    fig.add_trace(go.Bar(
        y=usage_by_type['Feature'],
        x=usage_by_type['CREDITS_USED'],
        orientation='h',
        marker_color=CHART_COLORS['primary'],
        text=usage_by_type['CREDITS_USED'].apply(lambda x: f"{x:,.0f}"),
        textposition='outside'
    ))
    
    fig.update_layout(
        height=max(300, len(usage_by_type) * 35),
        yaxis=dict(
            title=dict(text='タイプ', side='left')
        ),
        margin=dict(t=20, b=80),
        xaxis_tickangle=-20,
        yaxis_tickformat='$,.0f'
    )
    return fig

def create_usage_heatmap(df):
    """曜日×週のクレジット利用パターンのヒートマップを作成"""
    if df.empty:
        return None

    df = df.copy()
    dates = pd.to_datetime(df['USAGE_DATE'])
    df['DAY_OF_WEEK'] = dates.dt.day_name()
    df['WEEK_START'] = (dates - pd.to_timedelta(dates.dt.dayofweek, unit='d')).dt.strftime('%b %-d')

    heatmap_data = df.groupby(['WEEK_START', 'DAY_OF_WEEK'])['CREDITS_USED'].sum().reset_index()

    week_order = (
        df.drop_duplicates('WEEK_START')
        .assign(SORT_DATE=pd.to_datetime(df.drop_duplicates('USAGE_DATE')
                .groupby(lambda _: True).first()['USAGE_DATE']))
    )
    df['_WEEK_MON'] = dates - pd.to_timedelta(dates.dt.dayofweek, unit='d')
    week_sort = (
        df[['WEEK_START', '_WEEK_MON']]
        .drop_duplicates()
        .sort_values('_WEEK_MON')['WEEK_START']
        .tolist()
    )

    heatmap_pivot = heatmap_data.pivot(
        index='WEEK_START', columns='DAY_OF_WEEK', values='CREDITS_USED'
    ).fillna(0)

    day_order = ['月', '火', '水', '木', '金', '土', '日']
    full_to_short = {
        'Monday': '月', 'Tuesday': '火', 'Wednesday': '水',
        'Thursday': '木', 'Friday': '金', 'Saturday': '土', 'Sunday': '日'
    }
    heatmap_pivot = heatmap_pivot.rename(columns=full_to_short)
    heatmap_pivot = heatmap_pivot.reindex(columns=day_order, fill_value=0)

    valid_weeks = [w for w in week_sort if w in heatmap_pivot.index]
    heatmap_pivot = heatmap_pivot.reindex(valid_weeks)

    fig = px.imshow(
        heatmap_pivot,
        color_continuous_scale="Blues",
        aspect="auto",
        labels=dict(x="", y="週", color="クレジット")
    )
    fig.update_layout(
        title="曜日別クレジット利用 — 週末は通常低め",
        xaxis_title="",
        yaxis_title="",
        height=min(480, max(220, len(heatmap_pivot) * 38 + 100)),
        coloraxis_colorbar=dict(title="クレジット", thickness=12, len=0.7),
        margin=dict(l=10, r=20, t=40, b=10)
    )
    fig.update_xaxes(side="top")
    return fig

def show_alerts_and_insights(usage_df, balance_df, contract_df=None):
    """インテリジェントなアラートとインサイトを表示"""
    st.subheader("🚨 アラート & インサイト")

    alerts = []
    today = datetime.now().date()
    ai_features = {'cortex', 'cortex analyst', 'cortex search', 'cortex code',
                   'ml functions', 'snowflake intelligence'}

    if not usage_df.empty:
        all_customers = set(usage_df['SOLD_TO_CUSTOMER_NAME'].unique())

        # 高利用量アラート
        avg_daily = usage_df.groupby('USAGE_DATE')['CREDITS_USED'].sum().mean()
        if avg_daily > 1000:
            alerts.append({'type': 'warning',
                'message': f"⚡ 日次クレジット利用量が多い: 平均 {avg_daily:,.0f} クレジット/日"})

        # 利用量増加アラート
        growth_rate = calculate_growth_rate(usage_df, 'CREDITS_USED', 'USAGE_DATE')
        if growth_rate > 50:
            alerts.append({'type': 'warning',
                'message': f"📈 利用量の増加が高い: 前週比 +{growth_rate}%"})

        # 過去7日間の利用ゼロ — 解約リスク
        cutoff_7 = usage_df['USAGE_DATE'].max() - timedelta(days=7)
        active_7d = set(usage_df[usage_df['USAGE_DATE'] > cutoff_7]['SOLD_TO_CUSTOMER_NAME'].unique())
        inactive = sorted(all_customers - active_7d)
        if inactive:
            names = ", ".join(inactive)
            alerts.append({'type': 'warning',
                'message': f"😶 過去7日間の利用なし: {names}"})

        # AI / Cortex 未使用 — アップセルシグナル
        ai_users = set(
            usage_df[usage_df['USAGE_TYPE'].str.lower().isin(ai_features)]['SOLD_TO_CUSTOMER_NAME'].unique()
        )
        non_ai = sorted(all_customers - ai_users)
        if non_ai:
            names = ", ".join(non_ai)
            alerts.append({'type': 'info',
                'message': f"🤖 AI/Cortex 機能を未使用（アップセル機会）: {names}"})

    if not balance_df.empty:
        latest_balances = balance_df.loc[
            balance_df.groupby('SOLD_TO_CUSTOMER_NAME')['BALANCE_DATE'].idxmax()
        ]
        # 残高枯渇
        depleted = latest_balances[latest_balances['TOTAL_BALANCE'] <= 0]
        if not depleted.empty:
            names = ", ".join(depleted['SOLD_TO_CUSTOMER_NAME'].tolist())
            alerts.append({'type': 'error',
                'message': f"🔴 残高が完全に枯渇 — 超過状態の顧客: {names}"})
        # 残高僅少
        low_bal = latest_balances[
            (latest_balances['TOTAL_BALANCE'] > 0) & (latest_balances['TOTAL_BALANCE'] < 1000)
        ]
        if not low_bal.empty:
            alerts.append({'type': 'warning',
                'message': f"⚠️ {len(low_bal)} 社の顧客の残高が非常に少ない（$1,000未満）"})

    if contract_df is not None and not contract_df.empty:
        for _, row in contract_df.iterrows():
            days_left = (row['END_DATE'] - today).days
            cname = row['SOLD_TO_CUSTOMER_NAME']
            # 契約満了間近
            if 0 < days_left <= 30:
                alerts.append({'type': 'error',
                    'message': f"🔔 **{cname}** の契約が {days_left} 日後に満了 — 今すぐ更新の会話が必要"})
            elif 0 < days_left <= 60:
                alerts.append({'type': 'warning',
                    'message': f"🔔 **{cname}** の契約が {days_left} 日後に満了 — 更新の議論を開始してください"})
            # 契約期限切れ
            elif days_left <= 0:
                alerts.append({'type': 'error',
                    'message': f"🚨 **{cname}** の契約が期限切れ（{abs(days_left)} 日前）"})

        # 超過チェック（利用量 > キャパシティ）
        if not usage_df.empty:
            for _, row in contract_df.iterrows():
                cname = row['SOLD_TO_CUSTOMER_NAME']
                cust_used = usage_df[
                    (usage_df['SOLD_TO_CUSTOMER_NAME'] == cname) &
                    (usage_df['USAGE_DATE'] >= row['START_DATE']) &
                    (usage_df['USAGE_DATE'] <= row['END_DATE'])
                ]['USAGE_IN_CURRENCY'].sum()
                if cust_used > row['AMOUNT'] and row['AMOUNT'] > 0:
                    pct = cust_used / row['AMOUNT'] * 100
                    alerts.append({'type': 'error',
                        'message': f"🔴 **{cname}** が超過状態 — 契約キャパシティの {pct:.0f}% を使用"})

    # 表示
    if alerts:
        order = {'error': 0, 'warning': 1, 'info': 2, 'success': 3}
        alerts.sort(key=lambda a: order.get(a['type'], 9))
        for alert in alerts:
            css = {'error': 'alert-warning', 'warning': 'alert-warning',
                   'info': 'alert-info', 'success': 'alert-success'}.get(alert['type'], 'alert-info')
            st.markdown(f'<div class="{css}">{alert["message"]}</div>', unsafe_allow_html=True)
    else:
        st.markdown('<div class="alert-success">✅ アラートは検出されませんでした。すべてのメトリクスが正常範囲内です。</div>',
                    unsafe_allow_html=True)

def display_enhanced_metrics(usage_df, balance_df):
    """強化されたメトリクスを表示"""
    if usage_df.empty:
        return
    
    summary = get_usage_summary(usage_df)
    currency = usage_df['CURRENCY'].iloc[0] if not usage_df.empty else "USD"
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        growth_rate = calculate_growth_rate(usage_df, 'CREDITS_USED', 'USAGE_DATE')
        st.metric(
            "クレジット使用合計",
            format_credits(summary['total_credits']),
            delta=f"{growth_rate:+.1f}% 前週比" if growth_rate != 0 else None
        )
    
    with col2:
        cost_growth = calculate_growth_rate(usage_df, 'USAGE_IN_CURRENCY', 'USAGE_DATE')
        st.metric(
            "合計コスト",
            format_currency(summary['total_cost'], currency),
            delta=f"{cost_growth:+.1f}% 前週比" if cost_growth != 0 else None
        )
    
    with col3:
        st.metric(
            "日平均クレジット",
            format_credits(summary['avg_daily_credits']),
            delta=None
        )
    
    # 残高メトリクス
    if not balance_df.empty:
        balance_summary = get_balance_summary(balance_df)
        
        st.markdown("### 💰 残高メトリクス")
        total_balance = (
            balance_summary['total_free_usage'] +
            balance_summary['total_capacity'] +
            balance_summary['total_rollover']
        )
        col1, _ = st.columns([1, 3])
        with col1:
            st.metric(
                "利用可能残高合計",
                format_currency(total_balance, currency),
                help="キャパシティ + ロールオーバー — オンデマンド課金が発生する前に利用可能なクレジットの合計"
            )

def show_portfolio_summary(usage_df, balance_df, contract_df):
    """全顧客ビューの顧客別ポートフォリオヘルステーブル"""
    st.subheader("📋 ポートフォリオ概要")
    today = datetime.now().date()
    ai_features = {'cortex', 'cortex analyst', 'cortex search', 'cortex code',
                   'ml functions', 'snowflake intelligence'}

    customers = sorted(usage_df['SOLD_TO_CUSTOMER_NAME'].unique())
    currency = usage_df['CURRENCY'].iloc[0] if not usage_df.empty else "USD"

    bal_lookup = {}
    if not balance_df.empty:
        latest = balance_df.loc[balance_df.groupby('SOLD_TO_CUSTOMER_NAME')['BALANCE_DATE'].idxmax()]
        bal_lookup = latest.set_index('SOLD_TO_CUSTOMER_NAME')['TOTAL_BALANCE'].to_dict()

    contract_lookup = {}
    if contract_df is not None and not contract_df.empty:
        for _, row in contract_df.iterrows():
            contract_lookup[row['SOLD_TO_CUSTOMER_NAME']] = {
                'capacity': row['AMOUNT'], 'end': row['END_DATE'], 'start': row['START_DATE']
            }

    rows = []
    for cust in customers:
        cdf = usage_df[usage_df['SOLD_TO_CUSTOMER_NAME'] == cust]
        credits = cdf['CREDITS_USED'].sum()
        cost = cdf['USAGE_IN_CURRENCY'].sum()

        max_date = cdf['USAGE_DATE'].max()
        cutoff = max_date - timedelta(days=30)
        recent = cdf[cdf['USAGE_DATE'] > cutoff]
        actual_days = max((max_date - recent['USAGE_DATE'].min()).days + 1, 1) if not recent.empty else 1
        daily_cost = recent['USAGE_IN_CURRENCY'].sum() / actual_days if not recent.empty else 0

        balance = bal_lookup.get(cust, 0)
        days_depletion = int(balance / daily_cost) if daily_cost > 0 and balance > 0 else None

        ci = contract_lookup.get(cust)
        used_pct = None
        days_overage = None
        if ci:
            contract_used = usage_df[
                (usage_df['SOLD_TO_CUSTOMER_NAME'] == cust) &
                (usage_df['USAGE_DATE'] >= ci['start']) &
                (usage_df['USAGE_DATE'] <= ci['end'])
            ]['USAGE_IN_CURRENCY'].sum()
            used_pct = contract_used / ci['capacity'] * 100 if ci['capacity'] > 0 else 0
            remaining_cap = ci['capacity'] - contract_used
            if remaining_cap <= 0:
                days_overage = 0
            elif daily_cost > 0:
                days_overage = int(remaining_cap / daily_cost)
            else:
                days_overage = (ci['end'] - today).days

        uses_ai = cdf['USAGE_TYPE'].str.lower().isin(ai_features).any()

        risk_factors = 0
        if days_depletion is not None and days_depletion < 30: risk_factors += 2
        elif days_depletion is not None and days_depletion < 90: risk_factors += 1
        if days_overage is not None and days_overage < 30: risk_factors += 2
        elif days_overage is not None and days_overage < 60: risk_factors += 1
        if ci and (ci['end'] - today).days < 60: risk_factors += 1
        risk = "🔴 危険" if risk_factors >= 3 else "🟡 注意" if risk_factors >= 1 else "🟢 良好"

        rows.append({
            '顧客': cust,
            'クレジット使用量': format_credits(credits),
            'コスト': format_currency(cost, currency),
            '残高': format_currency(balance, currency) if balance else '—',
            '残高枯渇日数': str(days_depletion) if days_depletion is not None else ('🔴 枯渇' if balance == 0 else '—'),
            '契約使用率': f"{used_pct:.1f}%" if used_pct is not None else '—',
            '超過まで日数': str(days_overage) if days_overage is not None else '—',
            'AI/ML': '✅' if uses_ai else '❌',
            'リスク': risk,
        })

    if rows:
        portfolio_df = pd.DataFrame(rows)
        st.dataframe(portfolio_df, use_container_width=True, hide_index=True)
        st.caption("リスク: 🔴 危険 = 枯渇/超過/満了間近 · 🟡 注意 = 制限に接近中 · 🟢 良好 · AI/ML = Cortex/ML 機能が利用中")
    st.markdown("---")


def main():
    # ヘッダー
    st.markdown(f'<h1 class="main-header">{APP_ICON} {APP_TITLE}</h1>', unsafe_allow_html=True)
    st.markdown("### Snowflake リセラー顧客のリアルタイムクレジット消費モニタリング")
    
    # デモモードバナー
    if USE_DEMO_DATA:
        st.info("🎭 **デモモード有効** - 5社の架空の顧客のサンプルデータを表示しています。ライブの BILLING スキーマデータを使用するには `USE_DEMO_DATA = False` に設定してください。")
    
    st.markdown("---")
    
    # Snowflake セッションを取得（デモモード時はスキップ）
    if USE_DEMO_DATA:
        session = None
    else:
        session = get_snowflake_session()
        if not session:
            if st.session_state.get('auth_expired', False):
                st.error("🔐 **認証トークンが期限切れです**")
                st.info("""
再接続するには、以下のいずれかをお試しください:
1. **ブラウザページを更新** — 再認証のプロンプトが表示されます
2. **ターミナルで実行**: `snow connection test` で接続を更新
3. **SSO で再認証**（フェデレーション認証使用時）
                """)
                if st.button("🔄 接続を再試行", type="primary"):
                    st.session_state['auth_expired'] = False
                    st.cache_data.clear()
                    st.rerun()
            st.stop()
    
    # サイドバー — フィルター設定
    st.sidebar.header("🎛️ ダッシュボード設定")
    
    # 期間選択
    date_range_options = get_date_range_options()
    selected_range = st.sidebar.selectbox(
        "📅 期間選択",
        options=list(date_range_options.keys()),
        index=1  # デフォルト: "過去30日間"
    )
    
    if selected_range == "カスタム":
        col1, col2 = st.sidebar.columns(2)
        with col1:
            start_date = st.date_input(
                "開始日",
                value=datetime.now() - timedelta(days=DEFAULT_DATE_RANGE_DAYS),
                max_value=datetime.now().date()
            )
        with col2:
            end_date = st.date_input(
                "終了日",
                value=datetime.now().date(),
                max_value=datetime.now().date()
            )
    else:
        start_date, end_date = date_range_options[selected_range]
    
    # 日付範囲の検証
    if not validate_date_range(start_date, end_date):
        st.stop()
    
    # 顧客リストを動的に読み込み
    with st.spinner("顧客データを読み込み中..."):
        customer_options = load_customer_list(session)
    
    # 顧客フィルター
    customer_filter = st.sidebar.selectbox(
        "👥 顧客選択",
        options=customer_options,
        index=0
    )

    st.sidebar.markdown("---")
    if st.sidebar.button("🔄 データ更新", help="キャッシュデータとセッション状態をクリアし、再読み込み", use_container_width=True):
        st.cache_data.clear()
        for key in list(st.session_state.keys()):
            del st.session_state[key]
        st.rerun()
    st.sidebar.caption("🕐 データは1時間ごとに更新されます。最新情報を取得するには、ページを更新してください。")

    usage_type_filter = None
    
    # データ読み込み
    with st.spinner(MESSAGES['loading']):
        progress_bar = st.progress(0)
        
        usage_df = load_usage_data(session, start_date, end_date, customer_filter, usage_type_filter)
        progress_bar.progress(25)
        
        balance_df = load_balance_data(session, start_date, end_date, customer_filter)
        progress_bar.progress(55)

        contract_df = load_contract_data(session, customer_filter)
        progress_bar.progress(100)
        progress_bar.empty()
    
    # データの確認
    if usage_df.empty:
        st.warning(MESSAGES['no_data'])
        st.info("💡 フィルターや日付範囲を調整して、利用可能なデータを探してください。")
        return
    
    # タブナビゲーション
    TAB_OPTIONS = ["📊 トレンド", "🎯 利用パターン", "💰 財務状況", "🔬 機能活用状況"]
    if 'active_tab' not in st.session_state:
        st.session_state['active_tab'] = TAB_OPTIONS[0]

    active_tab = st.radio(
        "ナビゲーション",
        options=TAB_OPTIONS,
        horizontal=True,
        label_visibility="collapsed",
        key="active_tab"
    )
    st.markdown("---")

    if active_tab == "📊 トレンド":
        st.subheader("📊 主要業績指標")
        display_enhanced_metrics(usage_df, balance_df)

        if customer_filter == "全顧客":
            show_portfolio_summary(usage_df, balance_df, contract_df)

        show_alerts_and_insights(usage_df, balance_df, contract_df)

        trend_chart = create_enhanced_trend_chart(usage_df)
        if trend_chart:
            st.plotly_chart(trend_chart, use_container_width=True)
        
        # 利用ヒートマップ
        if len(usage_df) > 7:
            heatmap_chart = create_usage_heatmap(usage_df)
            if heatmap_chart:
                st.plotly_chart(heatmap_chart, use_container_width=True)

        # 月次比較チャート
        mom_df = usage_df.copy()
        mom_df['Month'] = pd.to_datetime(mom_df['USAGE_DATE']).dt.to_period('M').dt.to_timestamp()
        if customer_filter == "全顧客":
            mom_agg = mom_df.groupby(['Month', 'SOLD_TO_CUSTOMER_NAME'])['USAGE_IN_CURRENCY'].sum().reset_index()
            mom_agg.columns = ['Month', 'Customer', 'Cost']
            if mom_agg['Month'].nunique() >= 2:
                fig_mom = px.bar(
                    mom_agg, x='Month', y='Cost', color='Customer',
                    title='顧客別月次支出',
                    labels={'Cost': 'コスト (USD)', 'Month': ''},
                    barmode='stack'
                )
                fig_mom.update_layout(height=360, legend=dict(orientation='h', y=-0.25),
                                      margin=dict(t=40, b=80))
                st.plotly_chart(fig_mom, use_container_width=True)
        else:
            mom_agg = mom_df.groupby('Month')['USAGE_IN_CURRENCY'].sum().reset_index()
            mom_agg.columns = ['Month', 'Cost']
            mom_agg['MoM %'] = mom_agg['Cost'].pct_change() * 100
            if mom_agg['Month'].nunique() >= 2:
                fig_mom = go.Figure()
                fig_mom.add_trace(go.Bar(
                    x=mom_agg['Month'], y=mom_agg['Cost'],
                    name='月次コスト', marker_color='#1f77b4',
                    text=mom_agg['Cost'].apply(lambda v: f"${v:,.0f}"),
                    textposition='outside'
                ))
                for _, row in mom_agg.dropna(subset=['MoM %']).iterrows():
                    color = '#2ca02c' if row['MoM %'] >= 0 else '#d62728'
                    sign = '+' if row['MoM %'] >= 0 else ''
                    fig_mom.add_annotation(
                        x=row['Month'], y=row['Cost'],
                        text=f"{sign}{row['MoM %']:.1f}%",
                        showarrow=False, yshift=30,
                        font=dict(color=color, size=11)
                    )
                fig_mom.update_layout(
                    title='月次支出と前月比変化率',
                    height=360, xaxis_title='', yaxis_title='コスト (USD)',
                    margin=dict(t=40, b=40)
                )
                st.plotly_chart(fig_mom, use_container_width=True)

        # 詳細データテーブル
        st.subheader("📋 詳細データ")
        with st.expander("💻 利用詳細", expanded=False):
            if not usage_df.empty:
                display_df = usage_df.copy()
                display_df['Credits'] = display_df['CREDITS_USED'].apply(format_credits)
                display_df['Cost'] = display_df.apply(
                    lambda row: format_currency(row['USAGE_IN_CURRENCY'], row['CURRENCY']), axis=1
                )
                display_df['Feature'] = display_df['USAGE_TYPE'].apply(
                    lambda x: USAGE_TYPE_DISPLAY.get(x, x.title())
                )
                cols = [c for c in [
                    'USAGE_DATE', 'SOLD_TO_CUSTOMER_NAME', 'ACCOUNT_NAME',
                    'ACCOUNT_LOCATOR', 'REGION', 'Feature', 'Credits', 'Cost'
                ] if c in display_df.columns]
                st.dataframe(
                    display_df[cols].sort_values('USAGE_DATE', ascending=False),
                    use_container_width=True,
                    height=400,
                    hide_index=True
                )
            else:
                st.info("利用データがありません。")

        # エクスポート機能
        if FEATURES['export_enabled']:
            st.subheader("📥 データエクスポート")
            col1, col2, col3 = st.columns(3)
            with col1:
                if not usage_df.empty:
                    csv_data = export_to_csv(usage_df, "usage_data")
                    if csv_data:
                        st.download_button(
                            label="📊 利用データをダウンロード",
                            data=csv_data,
                            file_name=EXPORT_TEMPLATES['usage'].format(
                                start_date=start_date, end_date=end_date
                            ),
                            mime="text/csv"
                        )
            with col2:
                if not balance_df.empty:
                    csv_data = export_to_csv(balance_df, "balance_data")
                    if csv_data:
                        st.download_button(
                            label="💰 残高データをダウンロード",
                            data=csv_data,
                            file_name=EXPORT_TEMPLATES['balance'].format(
                                start_date=start_date, end_date=end_date
                            ),
                            mime="text/csv"
                        )

    elif active_tab == "🎯 利用パターン":
        usage_by_type = usage_df.groupby('USAGE_TYPE').agg(
            CREDITS_USED=('CREDITS_USED', 'sum'),
            COST=('USAGE_IN_CURRENCY', 'sum')
        ).reset_index()
        usage_by_type['Feature'] = usage_by_type['USAGE_TYPE'].apply(
            lambda x: USAGE_TYPE_DISPLAY.get(x, x.title())
        )
        usage_by_type = usage_by_type.sort_values('CREDITS_USED', ascending=False)
        currency = usage_df['CURRENCY'].iloc[0] if not usage_df.empty else "USD"

        col1, col2 = st.columns([2, 3])

        with col1:
            fig_pie = px.pie(
                usage_by_type,
                values='CREDITS_USED',
                names='Feature',
                title='機能別クレジット割合',
                hole=0.35
            )
            fig_pie.update_traces(textposition='inside', textinfo='percent+label')
            fig_pie.update_layout(height=380, showlegend=False, margin=dict(t=40, b=10))
            st.plotly_chart(fig_pie, use_container_width=True)

        with col2:
            fig_bar = px.bar(
                usage_by_type,
                x='Feature',
                y='CREDITS_USED',
                color='Feature',
                title='機能ごとのクレジット消費量',
                labels={'CREDITS_USED': '合計クレジット', 'Feature': ''},
                text='CREDITS_USED'
            )
            fig_bar.update_traces(
                texttemplate='%{text:,.0f}',
                textposition='outside',
                showlegend=False
            )
            fig_bar.update_layout(
                height=380,
                xaxis_tickangle=-30,
                margin=dict(t=40, b=80),
                yaxis_title="クレジット"
            )
            st.plotly_chart(fig_bar, use_container_width=True)

        # サマリーテーブル
        display_type = usage_by_type.copy()
        display_type['Credits'] = display_type['CREDITS_USED'].apply(format_credits)
        display_type['Cost'] = display_type['COST'].apply(lambda v: format_currency(v, currency))
        display_type['Share'] = (display_type['CREDITS_USED'] / display_type['CREDITS_USED'].sum() * 100).apply(lambda x: f"{x:.1f}%")
        st.dataframe(
            display_type[['Feature', 'Credits', 'Cost', 'Share']],
            use_container_width=True, hide_index=True
        )

        # ── アカウント別内訳 ─────────────────────────────────────────────
        st.markdown("---")
        st.markdown("#### アカウント別内訳")

        account_usage = (
            usage_df.groupby(['SOLD_TO_CUSTOMER_NAME', 'ACCOUNT_NAME', 'ACCOUNT_LOCATOR', 'REGION'])
            .agg(Credits=('CREDITS_USED', 'sum'), Cost=('USAGE_IN_CURRENCY', 'sum'))
            .reset_index()
            .sort_values('Credits', ascending=False)
        )
        n_accounts = account_usage['ACCOUNT_NAME'].nunique()

        if n_accounts > 1:
            fig_acct = px.bar(
                account_usage,
                x='ACCOUNT_NAME',
                y='Credits',
                color='SOLD_TO_CUSTOMER_NAME' if customer_filter == "全顧客" else 'REGION',
                title='アカウント別クレジット消費量',
                labels={'ACCOUNT_NAME': 'アカウント', 'Credits': 'クレジット',
                        'SOLD_TO_CUSTOMER_NAME': '顧客', 'REGION': 'リージョン'},
                text='Credits'
            )
            fig_acct.update_traces(texttemplate='%{text:,.0f}', textposition='outside')
            fig_acct.update_layout(
                height=380, xaxis_tickangle=-25,
                margin=dict(t=40, b=80),
                legend=dict(orientation='h', y=-0.3)
            )
            st.plotly_chart(fig_acct, use_container_width=True)

        display_acct = account_usage.copy()
        display_acct['Credits'] = display_acct['Credits'].apply(format_credits)
        display_acct['Cost'] = display_acct['Cost'].apply(lambda v: format_currency(v, currency))
        display_acct.columns = ['顧客', 'アカウント', 'ロケーター', 'リージョン', 'クレジット', 'コスト']
        st.dataframe(display_acct, use_container_width=True, hide_index=True)

    elif active_tab == "💰 財務状況":
        currency = usage_df['CURRENCY'].iloc[0] if not usage_df.empty else "USD"

        # ── 予測ウィンドウ選択 ─────────────────────────────────
        if 'financial_run_rate_days' not in st.session_state:
            st.session_state['financial_run_rate_days'] = 30
        col_rr, _ = st.columns([1, 4])
        with col_rr:
            financial_run_rate_days = st.selectbox(
                "予測ウィンドウ",
                options=[7, 30, 60, 90],
                index=[7, 30, 60, 90].index(st.session_state['financial_run_rate_days']),
                format_func=lambda x: f"過去 {x} 日間",
                help="以下の両セクションのランレートと予測の計算に使用する直近の消費日数",
                key="financial_run_rate_days"
            )

        if not contract_df.empty:
            contract_data_start = contract_df['START_DATE'].min()
            if contract_data_start < start_date:
                with st.spinner("契約期間全体の履歴を読み込み中..."):
                    contract_usage_df = load_usage_data(
                        session, contract_data_start, end_date, customer_filter, None
                    )
            else:
                contract_usage_df = usage_df
        else:
            contract_usage_df = usage_df

        # ══════════════════════════════════════════════════════════════════════
        # セクション 1 — 残高 & ランレート
        # ══════════════════════════════════════════════════════════════════════
        st.markdown("#### 💰 残高 & ランレート")

        overall_run_rate = calculate_overall_run_rate(contract_usage_df, balance_df, financial_run_rate_days)
        customer_run_rates = calculate_run_rate_by_customer(contract_usage_df, balance_df, financial_run_rate_days)

        effective_days = overall_run_rate.get('period_days', financial_run_rate_days) if overall_run_rate else financial_run_rate_days
        if effective_days < financial_run_rate_days:
            st.caption(
                f"直近 **{effective_days} 日間** のデータを使用"
                f"（{effective_days} 日分のデータのみ利用可能 — {financial_run_rate_days} 日間のウィンドウを要求）"
            )
        else:
            st.caption(f"契約期間全体における直近 {financial_run_rate_days} 日間の消費に基づく")

        if overall_run_rate:
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric(
                    "日次ランレート",
                    format_credits(overall_run_rate['daily_rate_credits']),
                    delta=f"{format_currency(overall_run_rate['daily_rate_cost'], currency)}/日"
                )
            with col2:
                st.metric(
                    "週次予測",
                    format_credits(overall_run_rate['weekly_rate_credits']),
                    delta=f"{format_currency(overall_run_rate['weekly_rate_cost'], currency)}/週"
                )
            with col3:
                st.metric(
                    "月次予測",
                    format_credits(overall_run_rate['monthly_rate_credits']),
                    delta=f"{format_currency(overall_run_rate['monthly_rate_cost'], currency)}/月"
                )
            with col4:
                days_remaining = overall_run_rate.get('days_until_depletion')
                if days_remaining is not None and days_remaining > 0:
                    dep_icon = "🔴" if days_remaining < 30 else "🟡" if days_remaining < 60 else "🟢"
                    depletion_date = (datetime.now().date() + timedelta(days=int(days_remaining))).strftime('%-d %b %Y')
                    st.metric(
                        "残高枯渇まで",
                        f"{dep_icon} {days_remaining:.0f} 日",
                        delta=f"約 {depletion_date} · 残高: {format_currency(overall_run_rate['total_balance'], currency)}"
                    )
                elif days_remaining == 0:
                    st.metric("残高枯渇まで", "🔴 0 日", delta="残高は既に枯渇")
                else:
                    st.metric("残高枯渇まで", "N/A", delta="残高データなし")

        if not customer_run_rates.empty:
            csv_run_rate = export_to_csv(customer_run_rates, "run_rate_data")
            if csv_run_rate:
                st.download_button(
                    label="⬇️ ランレートデータをダウンロード",
                    data=csv_run_rate,
                    file_name=f"run_rate_{start_date}_{end_date}.csv",
                    mime="text/csv"
                )

        st.markdown("---")

        # ══════════════════════════════════════════════════════════════════════
        # セクション 2 — 契約ステータス
        # ══════════════════════════════════════════════════════════════════════
        st.markdown("#### 📋 契約ステータス")

        if contract_df.empty:
            st.info("選択した顧客のアクティブな契約が見つかりません。")
        else:
            contract_metrics = calculate_contract_usage_metrics(
                contract_usage_df, contract_df, financial_run_rate_days
            )

            if not contract_metrics:
                st.info("アクティブな契約の利用データがありません。")
            else:
                if customer_filter == "全顧客":
                    selected_customer = st.selectbox(
                        "表示する顧客を選択",
                        options=list(contract_metrics.keys()),
                        index=0,
                        key="contract_customer_select"
                    )
                else:
                    selected_customer = customer_filter

                metrics = contract_metrics.get(selected_customer)

                if metrics:
                    st.markdown(f"**{selected_customer}** — 契約番号 #{metrics['contract_id']}")

                    col1, col2, col3, col4 = st.columns(4)
                    with col1:
                        st.metric(
                            "購入キャパシティ",
                            format_currency(metrics['capacity_purchased'], metrics['currency']),
                            delta=f"開始: {metrics['contract_start'].strftime('%Y/%m/%d')}"
                        )
                    with col2:
                        st.metric(
                            "使用合計",
                            format_currency(metrics['total_used'], metrics['currency']),
                            delta=f"キャパシティの {metrics['used_percent']:.1f}%"
                        )
                    with col3:
                        overage_val = metrics['overage']
                        st.metric(
                            "超過額",
                            format_currency(overage_val, metrics['currency']) if overage_val > 0 else "$0.00",
                            delta=f"終了: {metrics['contract_end'].strftime('%Y/%m/%d')}"
                        )
                    with col4:
                        if metrics['days_until_overage'] is not None and metrics['days_until_overage'] >= 0:
                            ov_icon = "🔴" if metrics['days_until_overage'] < 30 else "🟡" if metrics['days_until_overage'] < 60 else "🟢"
                            if metrics['days_until_overage'] == 0 and metrics['overage'] > 0:
                                ov_delta = "既に超過状態"
                            elif metrics['overage_date']:
                                ov_delta = f"超過予測日: {metrics['overage_date'].strftime('%Y/%m/%d')}"
                            else:
                                ov_delta = "契約範囲内"
                            st.metric("超過まで", f"{ov_icon} {int(metrics['days_until_overage'])} 日", delta=ov_delta)
                        else:
                            st.metric("超過まで", "N/A", delta="十分なキャパシティ")

                    st.caption("使用率と超過日数はキャパシティ購入額に対して計算されます。ロールオーバーやその他の調整は Snowflake の請求ポータルと若干異なる場合があります。")

                    if metrics['days_until_overage'] is not None:
                        if metrics['days_until_overage'] == 0 and metrics['overage'] > 0:
                            st.markdown(
                                f'<div style="color: #dc3545; font-weight: bold; text-align: right; font-size: 1.1rem; margin-top: 0.25rem;">🔴 キャパシティが既に枯渇 — 顧客は超過状態</div>',
                                unsafe_allow_html=True
                            )
                        elif metrics['overage_date']:
                            st.markdown(
                                f'<div style="color: #dc3545; font-weight: bold; text-align: right; font-size: 1.1rem; margin-top: 0.25rem;">⚠️ {metrics["overage_date"].strftime("%Y/%m/%d")} までにキャパシティ枯渇の見込み</div>',
                                unsafe_allow_html=True
                            )

                    col_chart, col_aside = st.columns([3, 1])
                    with col_chart:
                        chart = create_contract_usage_chart(contract_usage_df, contract_metrics, selected_customer)
                        if chart:
                            st.plotly_chart(
                                chart,
                                use_container_width=True,
                                key=f"contract_chart_{selected_customer}_{financial_run_rate_days}"
                            )
                        else:
                            st.info("予測チャートを生成するのに十分なデータがありません。")
                    with col_aside:
                        st.markdown("**消費ランレート**")
                        st.markdown(f"### {format_currency(metrics['annual_run_rate'], metrics['currency'])}")
                        actual_period = metrics.get('run_rate_period', financial_run_rate_days)
                        if actual_period < financial_run_rate_days:
                            st.caption(f"日平均 × 365\n\n⚠️ {actual_period} 日分のデータのみ利用可能（{financial_run_rate_days} 日間を要求）")
                        else:
                            st.caption(f"日平均 × 365 · 直近 {actual_period} 日間に基づく")

                    with st.expander("📄 契約詳細", expanded=False):
                        col1, col2 = st.columns(2)
                        with col1:
                            st.markdown("**タイムライン**")
                            st.write(f"- 開始: {metrics['contract_start'].strftime('%Y年%m月%d日')}")
                            st.write(f"- 終了: {metrics['contract_end'].strftime('%Y年%m月%d日')}")
                            st.write(f"- 期間: {metrics['days_in_contract']} 日")
                            st.write(f"- 経過: {metrics['days_elapsed']} 日")
                            st.write(f"- 残り: {(metrics['contract_end'] - datetime.now().date()).days} 日")
                        with col2:
                            st.markdown("**予測**")
                            st.write(f"- 日次: {format_currency(metrics['daily_run_rate'], metrics['currency'])}/日")
                            st.write(f"- 週次: {format_currency(metrics['daily_run_rate'] * 7, metrics['currency'])}/週")
                            st.write(f"- 月次: {format_currency(metrics['daily_run_rate'] * 30, metrics['currency'])}/月")
                            st.write(f"- 年次: {format_currency(metrics['annual_run_rate'], metrics['currency'])}/年")
                            st.write(f"- ウィンドウ: 直近 {metrics['run_rate_period']} 日間")
    
    elif active_tab == "🔬 機能活用状況":
        st.markdown("### 🔬 機能活用状況")
        st.markdown("*顧客がどの Snowflake 機能を使用しているか — アップセル機会はどこか？*")

        if usage_df.empty:
            st.info("機能分析に利用できるデータがありません。")
        else:
            currency = usage_df['CURRENCY'].iloc[0] if not usage_df.empty else "USD"
            all_known_features = set(USAGE_TYPE_DISPLAY.keys())
            used_globally = set(usage_df['USAGE_TYPE'].str.lower().unique())

            # ── アダプションマトリクス（全顧客ビュー）─────────────────────
            if customer_filter == "全顧客":
                st.markdown("#### アダプションマトリクス")
                st.caption("顧客ごとの機能別クレジット消費量 — 空白 = この期間で未使用")

                pivot = (
                    usage_df.groupby(['SOLD_TO_CUSTOMER_NAME', 'USAGE_TYPE'])['CREDITS_USED']
                    .sum().reset_index()
                )
                pivot['Feature'] = pivot['USAGE_TYPE'].apply(
                    lambda x: USAGE_TYPE_DISPLAY.get(x, x.title())
                )
                matrix = pivot.pivot(
                    index='SOLD_TO_CUSTOMER_NAME', columns='Feature', values='CREDITS_USED'
                ).fillna(0)

                fig_matrix = px.imshow(
                    matrix,
                    labels=dict(x='機能', y='顧客', color='クレジット'),
                    color_continuous_scale='Blues',
                    aspect='auto',
                    text_auto='.0f'
                )
                fig_matrix.update_layout(
                    height=max(280, len(matrix) * 60),
                    margin=dict(t=20, b=60, l=160, r=20),
                    coloraxis_showscale=False,
                    xaxis=dict(tickangle=-35, side='bottom')
                )
                fig_matrix.update_traces(textfont_size=10)
                st.plotly_chart(fig_matrix, use_container_width=True)
                st.markdown("---")

            # ── 顧客別詳細 ────────────────────────────────────────────
            st.markdown("#### 顧客別機能内訳")

            if customer_filter == "全顧客":
                feature_customer = st.selectbox(
                    "顧客を選択",
                    options=sorted(usage_df['SOLD_TO_CUSTOMER_NAME'].unique()),
                    key="feature_customer_select"
                )
            else:
                feature_customer = customer_filter
                st.markdown(f"表示中: **{feature_customer}**")

            customer_feature_df = usage_df[usage_df['SOLD_TO_CUSTOMER_NAME'] == feature_customer]

            if not customer_feature_df.empty:
                cust_feature_summary = customer_feature_df.groupby('USAGE_TYPE').agg(
                    total_credits=('CREDITS_USED', 'sum'),
                    total_cost=('USAGE_IN_CURRENCY', 'sum'),
                    days_active=('USAGE_DATE', 'nunique'),
                    first_seen=('USAGE_DATE', 'min'),
                    last_seen=('USAGE_DATE', 'max')
                ).reset_index()
                total_cust_credits = cust_feature_summary['total_credits'].sum()
                cust_feature_summary['pct_total'] = (
                    cust_feature_summary['total_credits'] / total_cust_credits * 100
                ).round(1)
                cust_feature_summary = cust_feature_summary.sort_values('total_credits', ascending=False)

                col1, col2 = st.columns([3, 2])

                with col1:
                    feature_trend = (
                        customer_feature_df
                        .groupby(['USAGE_DATE', 'USAGE_TYPE'])['CREDITS_USED']
                        .sum()
                        .reset_index()
                    )
                    feature_trend['Feature'] = feature_trend['USAGE_TYPE'].apply(
                        lambda x: USAGE_TYPE_DISPLAY.get(x, x.title())
                    )
                    fig_trend = px.area(
                        feature_trend,
                        x='USAGE_DATE',
                        y='CREDITS_USED',
                        color='Feature',
                        title=f'機能別利用推移 — {feature_customer}',
                        labels={'CREDITS_USED': 'クレジット', 'USAGE_DATE': '日付'}
                    )
                    fig_trend.update_layout(height=340, hovermode='x unified',
                                            legend=dict(orientation='h', y=-0.25))
                    st.plotly_chart(fig_trend, use_container_width=True)

                with col2:
                    display_cust = cust_feature_summary.copy()
                    display_cust['Feature'] = display_cust['USAGE_TYPE'].apply(
                        lambda x: USAGE_TYPE_DISPLAY.get(x, x.title())
                    )
                    display_cust['Credits'] = display_cust['total_credits'].apply(format_credits)
                    display_cust['Cost'] = display_cust.apply(
                        lambda row: format_currency(row['total_cost'], currency), axis=1
                    )
                    display_cust['Share'] = display_cust['pct_total'].apply(lambda x: f"{x:.0f}%")
                    display_cust['稼働日数'] = display_cust['days_active']
                    st.dataframe(
                        display_cust[['Feature', 'Credits', 'Cost', 'Share', '稼働日数']],
                        use_container_width=True,
                        height=340,
                        hide_index=True
                    )

            st.markdown("---")

            # ── アップセル機会 ──────────────────────────────────────────
            st.markdown("**アップセル機会**")

            if customer_filter != "全顧客" and not customer_feature_df.empty:
                used_scope = set(customer_feature_df['USAGE_TYPE'].str.lower().unique())
                scope_label = f"この期間で **{customer_filter}** が未使用の機能 — アップセルの会話候補:"
            else:
                used_scope = used_globally
                scope_label = "この期間で **すべての顧客が未使用** の機能:"

            unused_features = sorted(all_known_features - used_scope)

            if unused_features:
                st.caption(scope_label)
                for row_start in range(0, len(unused_features), 2):
                    row_feats = unused_features[row_start:row_start + 2]
                    cols = st.columns(len(row_feats))
                    for col_idx, feat in enumerate(row_feats):
                        display_name  = USAGE_TYPE_DISPLAY.get(feat, feat.title())
                        use_case_text = FEATURE_USECASES.get(feat, "この機能について顧客と一緒に検討してみましょう。")
                        with cols[col_idx]:
                            st.markdown(
                                f'<div style="background:#fff3cd;padding:0.8rem 1rem;border-radius:8px;'
                                f'border-left:4px solid #ffc107;margin-bottom:0.75rem;">'
                                f'<strong style="color:#333333;font-size:1rem;">{display_name}</strong><br>'
                                f'<span style="color:#555555;font-size:0.85rem;line-height:1.4;">{use_case_text}</span>'
                                f'</div>',
                                unsafe_allow_html=True
                            )
            else:
                st.success("この期間で追跡対象のすべての機能が使用されています。")

            # ── データソース参照 ─────────────────────────────────────────
            with st.expander("ℹ️ データソース & スキーマ参照", expanded=False):
                st.markdown("""
### ソース: `SNOWFLAKE.BILLING.PARTNER_USAGE_IN_CURRENCY_DAILY`

これはリセラー向けの正式なビューです — 顧客アカウントごとの日次クレジット消費量を `USAGE_TYPE` 別に表示します。リセラーとして、**顧客の** 利用状況を直接確認できる唯一の Snowflake スキーマです。

| `USAGE_TYPE` | 機能 | クレジットタイプ |
|---|---|---|
| `compute` | 💻 コンピュート | 仮想ウェアハウスクレジット |
| `storage` | 💾 ストレージ | TB/月 |
| `data transfer` | 🌐 データ転送 | エグレスクレジット |
| `cloud services` | ☁️ クラウドサービス | メタデータ & API クレジット |
| `snowpipe` | 🚰 Snowpipe | サーバーレス取り込みクレジット |
| `serverless tasks` | ⚡ タスク | サーバーレスタスククレジット |
| `automatic clustering` | ♻️ 自動クラスタリング | クラスタリングクレジット |
| `materialized views` | 📊 マテリアライズドビュー | リフレッシュクレジット |
| `search optimization` | 🔍 検索最適化 | メンテナンスクレジット |
| `snowpark` | 🐍 Snowpark | コンピュートクレジット |
| `dynamic tables` | 🔄 Dynamic Tables | リフレッシュクレジット |
| `streams` | 🌊 Streams | 変更追跡クレジット |
| `streamlit` | 📱 Streamlit | アプリコンピュートクレジット |
| `cortex` | 🤖 Cortex AI Functions | トークンベースクレジット |
| `cortex analyst` | 💬 Cortex Analyst | クエリクレジット |
| `cortex search` | 🔎 Cortex Search | インデックス + 配信クレジット |
| `cortex code` | 💡 Cortex Code | トークンベースクレジット |
| `snowflake intelligence` | ✨ Snowflake Intelligence | 利用クレジット |
| `ml functions` | 🧠 ML Functions | コンピュートクレジット |

> **デモモード:** 合成データはこのスキーマに正確に一致します。SPN アカウントに接続して顧客の消費状況を確認してください。
                """)

    # フッター
    st.markdown("---")
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.markdown(f"*{MESSAGES['data_refresh']}*")
    
    with col2:
        st.markdown(f"*データ範囲: {start_date} 〜 {end_date}*")
    
    with col3:
        if not usage_df.empty:
            st.markdown(f"*合計レコード数: {len(usage_df):,}*")

if __name__ == "__main__":
    main()
