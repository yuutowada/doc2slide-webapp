# Doc2Slide ローカル起動メモ

## 前提

- Docker は不要
- Python 仮想環境: `backend/.venv/`
- Node.js: `.tools/node-v20.19.0-darwin-arm64/bin/`

## 1. バックエンド起動

```bash
cd /Users/user/.verdent/verdent-projects/doc2slide-webapp/backend
/Users/user/.verdent/verdent-projects/doc2slide-webapp/backend/.venv/bin/python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

確認:

```bash
curl http://localhost:8000/health
# → {"status":"ok"}
```

## 2. フロントエンド起動

別ターミナルで:

```bash
cd /Users/user/.verdent/verdent-projects/doc2slide-webapp/frontend
PATH="/Users/user/.verdent/verdent-projects/doc2slide-webapp/.tools/node-v20.19.0-darwin-arm64/bin:$PATH" npm run dev
```

確認:

```bash
curl -s -o /dev/null -w "%{http_code}" http://localhost:5173/
# → 200
```

ブラウザで http://localhost:5173/ を開く。

## 3. 動作確認（curl）

### Word サンプル

```bash
cd /Users/user/.verdent/verdent-projects/doc2slide-webapp
JOB_RESULT=$(curl -s -X POST http://localhost:8000/api/jobs \
  -F "file=@backend/tests/samples/sample_proposal.docx" \
  -F "theme=business" \
  -F "total_minutes=5" \
  -F "slide_count=4")
JOB_ID=$(echo "$JOB_RESULT" | python3 -c "import sys,json; print(json.load(sys.stdin)['job_id'])")

curl -s "http://localhost:8000/api/jobs/${JOB_ID}"
curl -s -o output.pptx "http://localhost:8000/api/jobs/${JOB_ID}/download/pptx"
curl -s -o output_script.md "http://localhost:8000/api/jobs/${JOB_ID}/download/script"
```

### PDF サンプル

```bash
JOB_RESULT=$(curl -s -X POST http://localhost:8000/api/jobs \
  -F "file=@backend/tests/samples/sample_paper.pdf" \
  -F "theme=academic" \
  -F "total_minutes=10" \
  -F "slide_count=6")
JOB_ID=$(echo "$JOB_RESULT" | python3 -c "import sys,json; print(json.load(sys.stdin)['job_id'])")

curl -s -o output.pptx "http://localhost:8000/api/jobs/${JOB_ID}/download/pptx"
curl -s -o output_script.md "http://localhost:8000/api/jobs/${JOB_ID}/download/script"
```

## 備考

- `.env` がなくてもデフォルト値で動作する
- LLM API キーが未設定の場合、簡易フォールバック生成になる
