# ❄️ Snowflake リセラー請求ダッシュボード

**Streamlit in Snowflake** アプリケーション — `SNOWFLAKE.BILLING` スキーマを活用し、顧客のクレジット消費、契約状況、機能活用状況をモニタリングします。

[![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?style=for-the-badge&logo=Streamlit&logoColor=white)](https://streamlit.io/)
[![Snowflake](https://img.shields.io/badge/Snowflake-29B5E8?style=for-the-badge&logo=snowflake&logoColor=white)](https://www.snowflake.com/)

<img width="1902" height="815" alt="image" src="https://github.com/user-attachments/assets/c71c7e11-9861-40f0-bfb4-3f17876f03cf" />

---

## 2ステップでデプロイ

### 前提条件
- Streamlit in Snowflake が有効な Snowflake アカウント
- `SNOWFLAKE.BILLING` スキーマへのアクセス権（必要に応じて Snowflake サポートへ申請）
- `ACCOUNTADMIN` ロール

### ステップ 1 — Snowflake ワークシートで `deploy.sql` を実行

ワークシートを開き、ファイルの内容を貼り付けて実行します。ウェアハウス、ロール、Streamlit アプリが自動で作成されます。

### ステップ 2 — ユーザーにアクセス権を付与
```sql
GRANT ROLE BILLING_DASHBOARD_USER TO USER <username>;
```

以上です。アプリは **プロジェクト → Streamlit → `billing_dashboard`** から利用できます。

---

## ライブデータ vs. デモモード

アプリはモードを**自動検出**します — 設定は不要です。

- **BILLING スキーマにアクセス可能な場合**: ライブの顧客データが読み込まれ、バナーは表示されません
- **BILLING スキーマにアクセスできない場合**: デモデータにフォールバックし、情報バナーが表示されます

SPN アカウントにデプロイし、`BILLING_DASHBOARD_USER` ロールを付与すれば、初回起動時からライブデータがシームレスに読み込まれます。

任意のタイミングでデモモードを強制する場合（例: セールスデモ用）は、`streamlit_app.py` の先頭付近にあるフラグを変更してください:

```python
USE_DEMO_DATA = True  # 約107行目
```

---

## 機能概要

- 📊 **トレンド** — 顧客ごとの日次クレジット・コストの推移
- 🎯 **利用パターン** — 顧客の利用内訳と成長率の比較
- 💰 **財務状況** — 残高予測、ランレート、契約キャパシティ
- 🔬 **機能活用状況** — 顧客ごとの機能利用状況とアップセル機会

---

## データソース

- `PARTNER_USAGE_IN_CURRENCY_DAILY` — 顧客アカウントごとの日次クレジット利用量
- `PARTNER_REMAINING_BALANCE_DAILY` — 日次残高スナップショット
- `PARTNER_CONTRACT_ITEMS` — 契約条件とキャパシティ

---

## トラブルシューティング

- **`Object does not exist or not authorized`** — Snowflake サポートに `SNOWFLAKE.BILLING` へのアクセス権を申請してください
- **データが表示されない** — サイドバーの日付範囲フィルターを確認してください
- **データが古い** — サイドバーの **データ更新** ボタンをクリックしてください

```sql
-- BILLING アクセスの確認
SELECT COUNT(*) FROM SNOWFLAKE.BILLING.PARTNER_USAGE_IN_CURRENCY_DAILY;
```

---

*Snowflake リセラーパートナー向けに構築*
