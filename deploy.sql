-- =============================================================================
-- 完全デプロイメント - Snowflake リセラー請求ダッシュボード
-- =============================================================================
-- このスクリプトはすべてを作成します: ウェアハウス、ロール、権限、Streamlit アプリ
-- BILLING スキーマへのアクセス権を持つ専用ロールをセットアップする場合に使用してください
--
-- 前提条件:
-- 1. ACCOUNTADMIN ロールまたは同等の権限
-- 2. SNOWFLAKE.BILLING スキーマへのアクセス権（Snowflake サポートによる有効化が必要）
-- 3. Streamlit in Snowflake 機能が有効であること
-- =============================================================================

-- =============================================================================
-- ステップ 1: 前提条件の確認
-- =============================================================================

-- BILLING スキーマへのアクセスをテスト（デプロイ前に確認する場合はコメントを外してください）
-- SELECT COUNT(*) FROM SNOWFLAKE.BILLING.PARTNER_USAGE_IN_CURRENCY_DAILY LIMIT 1;
-- SELECT COUNT(*) FROM SNOWFLAKE.BILLING.PARTNER_REMAINING_BALANCE_DAILY LIMIT 1;
-- SELECT COUNT(*) FROM SNOWFLAKE.BILLING.PARTNER_CONTRACT_ITEMS LIMIT 1;
-- SELECT COUNT(*) FROM SNOWFLAKE.BILLING.PARTNER_RATE_SHEET_DAILY LIMIT 1;

-- =============================================================================
-- ステップ 2: インフラストラクチャの作成
-- =============================================================================

-- アプリケーション用ウェアハウスの作成
CREATE WAREHOUSE IF NOT EXISTS BILLING_DASHBOARD_WH
    WITH 
    WAREHOUSE_SIZE = 'XSMALL'
    AUTO_SUSPEND = 60
    AUTO_RESUME = TRUE
    INITIALLY_SUSPENDED = TRUE
    COMMENT = '請求ダッシュボード Streamlit アプリ用ウェアハウス';

-- =============================================================================
-- ステップ 3: セキュリティ設定
-- =============================================================================
-- 注意: Streamlit アプリは閲覧ユーザーとして実行されます（サービスアカウントではありません）
-- ダッシュボード閲覧時に BILLING スキーマをクエリできるよう、
-- BILLING_DASHBOARD_USER ロールにこれらの権限を付与します

-- 請求ダッシュボードユーザー用の専用ロールを作成
CREATE ROLE IF NOT EXISTS BILLING_DASHBOARD_USER
    COMMENT = '請求ダッシュボードにアクセスするユーザー用ロール';

-- BILLING スキーマアクセスに必要な権限を付与
-- （アプリはログインユーザーとして BILLING ビューをクエリするため必要）
GRANT USAGE ON DATABASE SNOWFLAKE TO ROLE BILLING_DASHBOARD_USER;
GRANT USAGE ON SCHEMA SNOWFLAKE.BILLING TO ROLE BILLING_DASHBOARD_USER;
GRANT SELECT ON ALL VIEWS IN SCHEMA SNOWFLAKE.BILLING TO ROLE BILLING_DASHBOARD_USER;

-- ウェアハウスアクセスを付与
-- （アプリがクエリを実行するために必要）
GRANT USAGE ON WAREHOUSE BILLING_DASHBOARD_WH TO ROLE BILLING_DASHBOARD_USER;

-- =============================================================================
-- ステップ 4: Streamlit アプリケーションの作成
-- =============================================================================

-- Python コードを埋め込んだ Streamlit アプリケーションを作成
CREATE OR REPLACE STREAMLIT billing_dashboard
    QUERY_WAREHOUSE = 'BILLING_DASHBOARD_WH'
    COMMENT = 'リセラー顧客向け Snowflake クレジット利用状況ダッシュボード'
AS
$$
-- streamlit_app.py の内容をここに貼り付けてください --
-- Python コードはこの SQL 文に直接埋め込まれます
-- ファイルアップロードやステージは不要です！
$$;

-- Streamlit アプリの使用権限を付与
GRANT USAGE ON STREAMLIT billing_dashboard TO ROLE BILLING_DASHBOARD_USER;

-- =============================================================================
-- ステップ 5: ユーザー管理
-- =============================================================================

/*
特定のユーザーにロールを付与します（'username' を実際のユーザー名に置き換えてください）:

GRANT ROLE BILLING_DASHBOARD_USER TO USER username1;
GRANT ROLE BILLING_DASHBOARD_USER TO USER username2;

または、広範なアクセスのために PUBLIC に付与（開発・テスト用）:
GRANT ROLE BILLING_DASHBOARD_USER TO ROLE PUBLIC;
*/

-- =============================================================================
-- ステップ 6: 検証
-- =============================================================================

-- Streamlit アプリが作成されたことを確認
SHOW STREAMLIT APPS;

-- BILLING ビューへのアクセスをテスト
SELECT 'PARTNER_USAGE_IN_CURRENCY_DAILY' as view_name, COUNT(*) as row_count 
FROM SNOWFLAKE.BILLING.PARTNER_USAGE_IN_CURRENCY_DAILY
UNION ALL
SELECT 'PARTNER_REMAINING_BALANCE_DAILY' as view_name, COUNT(*) as row_count 
FROM SNOWFLAKE.BILLING.PARTNER_REMAINING_BALANCE_DAILY
UNION ALL
SELECT 'PARTNER_CONTRACT_ITEMS' as view_name, COUNT(*) as row_count 
FROM SNOWFLAKE.BILLING.PARTNER_CONTRACT_ITEMS
UNION ALL
SELECT 'PARTNER_RATE_SHEET_DAILY' as view_name, COUNT(*) as row_count 
FROM SNOWFLAKE.BILLING.PARTNER_RATE_SHEET_DAILY;

-- =============================================================================
-- デプロイ完了！
-- =============================================================================

SELECT 
    '✅ 請求ダッシュボードのデプロイが完了しました！' AS STATUS,
    '次のステップ:' AS ACTION_REQUIRED,
    '1. streamlit_app.py のコードを上記の CREATE STREAMLIT 文に貼り付けてください' AS STEP_1,
    '2. BILLING_DASHBOARD_USER ロールをユーザーに付与してください' AS STEP_2,
    '3. アプリへのアクセス: プロジェクト > Streamlit > billing_dashboard' AS STEP_3;

-- =============================================================================
-- メンテナンスコマンド
-- =============================================================================

/*
便利なコマンド:

-- アプリケーションコードの更新
ALTER STREAMLIT billing_dashboard SET MAIN_FILE = 'updated_code_here';

-- アプリの詳細を確認
DESC STREAMLIT billing_dashboard;

-- ウェアハウスの使用状況を監視
SELECT * FROM SNOWFLAKE.ACCOUNT_USAGE.WAREHOUSE_METERING_HISTORY 
WHERE WAREHOUSE_NAME = 'BILLING_DASHBOARD_WH' 
ORDER BY START_TIME DESC LIMIT 10;

-- アプリケーションの削除（必要な場合）
DROP STREAMLIT billing_dashboard;
DROP WAREHOUSE BILLING_DASHBOARD_WH;
*/
