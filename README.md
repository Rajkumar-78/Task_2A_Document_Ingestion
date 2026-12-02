# Task 2A - Document Ingestion

Run in PowerShell:
```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
$env:API_KEY="week6-demo-key"
py -m uvicorn app.main:app --reload
```
Open http://127.0.0.1:8000/docs. Use `X-API-Key: week6-demo-key`.
POST `/documents` accepts multipart file uploads: PDF, DOCX or TXT. Returns source and chunk count. DELETE `/documents/{source}` removes the indexed file. Unsupported extension returns 415; empty/unreadable text returns 400; embedding/storage failures return 503.
