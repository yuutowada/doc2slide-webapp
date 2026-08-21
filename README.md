# Doc2Slide Web App

PDF / Word 文書（企画書・論文など）をアップロードすると、AI が内容を解析・要約し、PowerPoint スライドと発表用原稿を自動生成する Web アプリケーションです。

## 公開 URL

| サービス | 状態 | URL |
|----------|------|-----|
| GitHub リポジトリ | 作成済み・push 済み | https://github.com/yuutowada/doc2slide-webapp |
| Vercel フロントエンド | 公開中 | https://doc2slide-webapp-m1ililrig-yutowada.vercel.app |
| Render バックエンド | **要支払情報** | `https://doc2slide-api.onrender.com`（未作成） |

> Render サービスの作成にはクレジットカード登録が必要でした。Render ダッシュボードで支払情報を登録後、手動または Blueprint でバックエンドをデプロイしてください。デプロイ後は Vercel プロジェクトの `VITE_API_BASE_URL` を実際の Render URL に更新してください。

## 機能一覧

- **ファイルアップロード**: PDF (`.pdf`)、Word (`.docx`) に対応
- **ドキュメント解析**: テキスト、見出し構造、画像、表を抽出
- **AI 要約・構成抽出**: LLM（OpenAI / Anthropic）を使用してスライド構成を生成
- **PowerPoint 生成**: テーマ（ビジネス / アカデミック / シンプル）を選んで `.pptx` を生成
- **発表原稿生成**: スライド 1 枚あたりの話す内容を Markdown / テキストで生成
- **ダウンロード**: 生成した `.pptx` と原稿を個別にダウンロード
- **進捗表示**: アップロード → 解析 → 生成 → 完了の進捗を表示

## 技術構成

| レイヤー | 技術 |
|----------|------|
| フロントエンド | React + TypeScript + Vite + Tailwind CSS |
| バックエンド | Python + FastAPI |
| ドキュメント解析 | PyMuPDF / pdfplumber / python-docx |
| PPT 生成 | python-pptx |
| LLM | OpenAI GPT-4o / Claude 3.5 Sonnet |

## 必要条件

- Node.js 20+
- Python 3.11+
- （オプション）PostgreSQL / Redis（本番利用時）

## セットアップ手順

### 1. 環境変数の準備

```bash
cp .env.example .env
```

`.env` を編集し、必要な値を設定してください。API キーは未設定でも動作しますが、LLM 自動生成の代わりに文書構造からの簡易フォールバック生成になります。

### 2. バックエンドの起動

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

または用意した起動スクリプトを利用：

```bash
cd backend
./startup.sh
```

### 3. フロントエンドの起動

```bash
cd frontend
npm install
npm run dev
```

ブラウザで http://localhost:5173/ を開いてください。

## 開発用コマンド

### バックエンド

```bash
cd backend
source .venv/bin/activate

# 起動
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

# テスト
pytest -q

# ヘルスチェック
curl http://localhost:8000/health
```

### フロントエンド

```bash
cd frontend
npm run dev      # 開発サーバー起動
npm run build    # プロダクションビルド
npm run preview  # ビルド結果のプレビュー
npm run lint     # リンター
```

## API エンドポイント一覧

| メソッド | パス | 説明 |
|----------|------|------|
| GET | `/health` | ヘルスチェック |
| POST | `/api/jobs` | ファイルアップロードと生成処理 |
| GET | `/api/jobs/{job_id}` | ジョブ結果（プレビュー）取得 |
| GET | `/api/jobs/{job_id}/download/pptx` | PPTX ダウンロード |
| GET | `/api/jobs/{job_id}/download/script` | 原稿（Markdown）ダウンロード |

### POST `/api/jobs` リクエスト例

```bash
curl -X POST http://localhost:8000/api/jobs \
  -F "file=@backend/tests/samples/sample_proposal.docx" \
  -F "theme=business" \
  -F "total_minutes=5" \
  -F "slide_count=4"
```

### レスポンス例

```json
{
  "job_id": "a1b2c3d4...",
  "status": "completed",
  "preview": {
    "title": "企画書タイトル",
    "slides": [...],
    "total_seconds": 300,
    "total_minutes": 5
  }
}
```

## E2E フロー確認（curl）

```bash
# 1. アップロード
JOB_RESULT=$(curl -s -X POST http://localhost:8000/api/jobs \
  -F "file=@backend/tests/samples/sample_proposal.docx" \
  -F "theme=business")
JOB_ID=$(echo "$JOB_RESULT" | grep -o '"job_id":"[^"]*' | cut -d'"' -f4)

# 2. 結果確認
curl -s "http://localhost:8000/api/jobs/${JOB_ID}"

# 3. PPTX ダウンロード
curl -s -o output.pptx "http://localhost:8000/api/jobs/${JOB_ID}/download/pptx"

# 4. 原稿ダウンロード
curl -s -o output_script.md "http://localhost:8000/api/jobs/${JOB_ID}/download/script"
```

## デプロイ

詳細な手順は [DEPLOY.md](/Users/user/.verdent/verdent-projects/doc2slide-webapp/DEPLOY.md) を参照してください。

- フロントエンド: [Vercel](https://vercel.com/)（`frontend/`）
- バックエンド: [Render](https://render.com/)（`backend/`）
- 必要な設定ファイル（`render.yaml`、`vercel.json`、`.env.production.example` など）は既に用意されています

### 本番デプロイ時の注意点

- Render の無料版ではローカルファイルは再起動で失われます。ファイル保存には **Render Disk** または **S3/R2** などの永続ストレージを検討してください。
- Vercel から Render API を呼び出すため、Render 側の `CORS_ORIGINS` に Vercel のドメインを設定してください。
- LLM API キーが未設定の場合、簡易フォールバック生成になります。

## 環境変数一覧

| 変数名 | 必須 | デフォルト | 説明 |
|--------|------|------------|------|
| `VITE_API_BASE_URL` | - | `http://localhost:8000` | フロントエンドからの API ベース URL |
| `CORS_ORIGINS` | - | `*` | バックエンドの CORS 許可オリジン（カンマ区切り） |
| `UPLOAD_DIR` | - | `backend/uploads` | アップロードファイル保存先 |
| `OUTPUT_DIR` | - | `backend/outputs` | 生成物保存先 |
| `MAX_FILE_SIZE` | - | `20971520` | アップロードファイルサイズ上限（バイト） |
| `LLM_PROVIDER` | - | `openai` | 使用する LLM プロバイダー（`openai` / `anthropic`） |
| `OPENAI_API_KEY` | - | - | OpenAI API キー |
| `OPENAI_MODEL` | - | `gpt-4o` | OpenAI モデル名 |
| `ANTHROPIC_API_KEY` | - | - | Anthropic API キー |
| `ANTHROPIC_MODEL` | - | `claude-3-5-sonnet-20241022` | Anthropic モデル名 |
| `DATABASE_URL` | - | - | PostgreSQL 接続文字列 |
| `REDIS_URL` | - | - | Redis 接続文字列 |

## 検証

- バックエンド: `pytest -q` が全テスト通過
- フロントエンド: `npm run build` が成功
- E2E: サンプル PDF/Word を使い、アップロード → PPTX/原稿ダウンロードまでの流れが確認できる
