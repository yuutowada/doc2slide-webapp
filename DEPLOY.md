# Doc2Slide デプロイ手順書

このドキュメントでは、Doc2Slide Web アプリを **Vercel（フロントエンド）** と **Render（バックエンド）** にデプロイする方法を説明します。

実際のクラウドサービスへのログイン・git push・デプロイ実行は、各自でこの手順に従って行ってください。

---

## 目次

1. [必要なアカウント](#必要なアカウント)
2. [リポジトリの準備](#リポジトリの準備)
3. [バックエンド（Render）のデプロイ](#バックエンドrenderのデプロイ)
4. [フロントエンド（Vercel）のデプロイ](#フロントエンドvercelのデプロイ)
5. [デプロイ後の動作確認](#デプロイ後の動作確認)
6. [トラブルシューティング](#トラブルシューティング)

---

## 実際のデプロイ結果（自動デプロイ履歴）

| サービス | 状態 | URL |
|----------|------|-----|
| GitHub リポジトリ | 作成済み・push 済み | https://github.com/yuutowada/doc2slide-webapp |
| Render バックエンド | **要支払情報** | `https://doc2slide-api.onrender.com`（未作成） |
| Vercel フロントエンド | デプロイ済み・公開中 | https://doc2slide-webapp-m1ililrig-yutowada.vercel.app |

### 動作確認結果

- フロントエンド URL: HTTP 200（SSO 保護を無効化して公開済み）
- バックエンド `/api/health`: Render サービス未作成のため確認不可

### Render デプロイがブロックされた理由

Render API で `doc2slide-api` サービスを作成しようとしたところ、**「Payment information is required to complete this request」** エラーが返されました。Render の無料 Web Service を作成するにも、現在はクレジットカード等の支払情報登録が必要です。Render ダッシュボードの [Billing](https://dashboard.render.com/billing) から支払情報を登録後、以下のいずれかでデプロイを完了できます。

1. Render ダッシュボードから手動で Web Service を作成する（本ドキュメントの手順に従う）
2. 支払情報登録後、再度 API または Blueprint からサービスを作成する

Render サービス作成後は、Vercel 側の `VITE_API_BASE_URL` 環境変数を実際の Render URL に更新し、再デプロイしてください。

---

## 必要なアカウント

- [GitHub](https://github.com/)
- [Render](https://render.com/)
- [Vercel](https://vercel.com/)

---

## リポジトリの準備

1. このプロジェクトを GitHub リポジトリとして公開（またはプライベート）にする。
2. 以下のデプロイ用ファイルがリポジトリに含まれていることを確認する。

   | ファイル | 用途 |
   |----------|------|
   | `render.yaml` | Render Blueprint（バックエンド） |
   | `backend/Procfile` | Render 用起動コマンド |
   | `backend/runtime.txt` | Python ランタイムバージョン |
   | `backend/.renderignore` | ビルドに不要なファイルの除外 |
   | `frontend/vercel.json` | Vercel ビルド・SPA 設定 |
   | `frontend/.env.production.example` | 本番環境変数の例 |

3. `.env` などの秘密情報が **コミットされていない** ことを確認する。

---

## バックエンド（Render）のデプロイ

### 1. Render で Web サービスを作成

**方法 A: Blueprint 経由（推奨）**

1. Render ダッシュボードで **Blueprints** → **New Blueprint Instance** を選択
2. 本リポジトリを接続
3. `render.yaml` の内容が自動的に読み込まれる
4. サービス名などを確認して作成

**方法 B: 手動で作成**

1. Render ダッシュボードで **New** → **Web Service** を選択
2. 本リポジトリを選択
3. 以下を設定:

   | 項目 | 設定値 |
   |------|--------|
   | Name | `doc2slide-api` など |
   | Region | お好みのリージョン（推奨: Singapore） |
   | Branch | `main` |
   | Root Directory | `backend` |
   | Runtime | `Python 3` |
   | Build Command | `pip install -r requirements.txt` |
   | Start Command | `uvicorn app.main:app --host 0.0.0.0 --port 8000` |

### 2. 環境変数を設定

Render ダッシュボードの **Environment** タブから追加する。

#### 必須・推奨環境変数

| 変数名 | 値の例 | 説明 |
|--------|--------|------|
| `PORT` | `8000` | アプリが待ち受けるポート |
| `CORS_ORIGINS` | `https://doc2slide-web.vercel.app` | フロントエンドのドメイン。複数指定時はカンマ区切り |
| `UPLOAD_DIR` | `/tmp/doc2slide/uploads` | アップロードファイル保存先 |
| `OUTPUT_DIR` | `/tmp/doc2slide/outputs` | 生成物保存先 |
| `MAX_FILE_SIZE` | `20971520` | アップロードサイズ上限（バイト）。デフォルト 20MB |
| `LLM_PROVIDER` | `openai` | `openai` または `anthropic` |
| `OPENAI_API_KEY` | `sk-...` | OpenAI API キー（秘密情報として設定） |
| `OPENAI_MODEL` | `gpt-4o` | OpenAI モデル名 |
| `ANTHROPIC_API_KEY` | `sk-ant-...` | Anthropic API キー（秘密情報として設定） |
| `ANTHROPIC_MODEL` | `claude-3-5-sonnet-20241022` | Anthropic モデル名 |
| `DATABASE_URL` | - | PostgreSQL 接続文字列（オプション） |
| `REDIS_URL` | - | Redis 接続文字列（オプション） |

- API キーは **Secret**（鍵アイコン）にして保存すること。
- キー未設定でも起動するが、LLM 自動生成の代わりに簡易フォールバック生成になる。

### 3. デプロイを開始

1. **Manual Deploy** → **Deploy latest commit** をクリック
2. ビルドログに `pip install` と `uvicorn` 起動が表示されれば成功
3. ダッシュボードに表示される URL（例: `https://doc2slide-api.onrender.com`）を控える

---

## フロントエンド（Vercel）のデプロイ

### 1. Vercel プロジェクトを作成

1. Vercel ダッシュボードで **Add New...** → **Project** を選択
2. 本リポジトリをインポート
3. 以下を設定:

   | 項目 | 設定値 |
   |------|--------|
   | Framework Preset | `Vite` |
   | Root Directory | `frontend` |
   | Build Command | `npm run build`（自動検出される） |
   | Output Directory | `dist`（自動検出される） |

### 2. 環境変数を設定

**Settings** → **Environment Variables** から追加する。

| 変数名 | 値の例 |
|--------|--------|
| `VITE_API_BASE_URL` | `https://doc2slide-api.onrender.com` |

- フロントエンドコードでは `import.meta.env.VITE_API_BASE_URL` で参照している。
- Vite では `VITE_` プレフィックスがない変数はクライアント側で読めないので注意。

### 3. デプロイを開始

1. **Deploy** をクリック
2. ビルドが成功すると、Vercel ドメイン（例: `https://doc2slide-web.vercel.app`）が発行される

---

## デプロイ後の動作確認

### 1. バックエンドのヘルスチェック

```bash
curl https://<YOUR_RENDER_URL>/health
# → {"status":"ok"}
```

### 2. フロントエンドの表示確認

ブラウザで Vercel の URL を開き、以下を確認する:

- トップページが表示される
- ファイルを選択してアップロードできる
- テーマ・発表時間・枚数を選んで「スライド生成」が押せる
- 生成完了後、PPTX / 原稿のダウンロードリンクが機能する

### 3. API 疎通確認（curl）

```bash
BACKEND=https://<YOUR_RENDER_URL>
JOB_RESULT=$(curl -s -X POST "${BACKEND}/api/jobs" \
  -F "file=@backend/tests/samples/sample_proposal.docx" \
  -F "theme=business" \
  -F "total_minutes=5" \
  -F "slide_count=4")
echo "$JOB_RESULT"
```

成功時は `job_id` と `preview` が返る。

---

## トラブルシューティング

### CORS エラー

- Render 側の `CORS_ORIGINS` に **Vercel のドメイン** が正しく設定されているか確認する。
- 一時的に `CORS_ORIGINS=*` にすると検証しやすいが、本番では許可するオリジンを絞ること。

### ファイルがダウンロードできない / 生成物が消える

- Render の無料版ではローカルファイルは **再起動時に失われる**。
- `UPLOAD_DIR` / `OUTPUT_DIR` を一時ディレクトリ（`/tmp/...`）にしている場合、同様に失われる。
- 対策:
  - **Render Disk** をマウントし、`UPLOAD_DIR` / `OUTPUT_DIR` をマウントポイントに変更
  - または **Amazon S3 / Cloudflare R2** などのオブジェクトストレージへの対応を検討

### ビルド失敗（Vercel）

- `npm run build` がローカルで成功することを確認する。
- Node.js バージョンが `20+` になっているか確認する（Vercel 設定で指定可）。

### 起動失敗（Render）

- ビルドログで `pip install -r requirements.txt` が成功しているか確認。
- 起動コマンドが `uvicorn app.main:app --host 0.0.0.0 --port 8000` になっているか確認。
- `PORT` 環境変数が `8000` に設定されているか確認。

### メモリ制限

- PDF / Word の解析や LLM 呼び出しはメモリを消費する。
- Render 無料プランでは **512MB** 程度。大きなファイルや複雑な文書でエラーが出る場合は:
  - ファイルサイズを小さくする
  - 有料プランにアップグレードする
  - LLM の `max_tokens` を小さくする（コード変更が必要）

### API キー未設定時の動作

- `OPENAI_API_KEY` / `ANTHROPIC_API_KEY` が未設定でもアプリは起動する。
- ただし、生成品質は文書構造からの簡易フォールバックになり、LLM の高度な要約は行われない。

---

## 関連ファイル

- `/Users/user/.verdent/verdent-projects/doc2slide-webapp/render.yaml`
- `/Users/user/.verdent/verdent-projects/doc2slide-webapp/backend/Procfile`
- `/Users/user/.verdent/verdent-projects/doc2slide-webapp/backend/runtime.txt`
- `/Users/user/.verdent/verdent-projects/doc2slide-webapp/backend/.renderignore`
- `/Users/user/.verdent/verdent-projects/doc2slide-webapp/frontend/vercel.json`
- `/Users/user/.verdent/verdent-projects/doc2slide-webapp/frontend/.env.production.example`
- `/Users/user/.verdent/verdent-projects/doc2slide-webapp/.env.example`
