from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI, Depends, Header, HTTPException, UploadFile, File
from sentence_transformers import SentenceTransformer
import os, fitz, io
from docx import Document

API_KEY = os.getenv("API_KEY", "week6-demo-key")
def require_key(x_api_key: str | None = Header(default=None)):
    if x_api_key != API_KEY: raise HTTPException(401, "Invalid or missing API key")

@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")
    app.state.documents = {}
    yield

app = FastAPI(title="Task 2A - Document Ingestion", lifespan=lifespan)

def extract(filename, content):
    ext = Path(filename).suffix.lower()
    if ext not in (".pdf",".docx",".txt"): raise HTTPException(415, "Only PDF, DOCX and TXT files are supported")
    if not content: raise HTTPException(400, "Uploaded file is empty")
    if ext == ".pdf":
        pdf = fitz.open(stream=content, filetype="pdf")
        pages = [(i+1,p.get_text().strip()) for i,p in enumerate(pdf)]
    elif ext == ".docx":
        doc = Document(io.BytesIO(content))
        pages = [(1,"\n".join(p.text for p in doc.paragraphs).strip())]
    else:
        pages = [(1,content.decode("utf-8-sig").strip())]
    chunks = [{"source":filename,"page":n,"section":"Document","text":t} for n,t in pages if t]
    if not chunks: raise HTTPException(400, "File contains no readable text")
    return chunks

@app.get("/health")
def health(): return {"status":"ok"}

@app.post("/documents", dependencies=[Depends(require_key)])
async def upload(file: UploadFile = File(...)):
    name = Path(file.filename or "").name
    chunks = extract(name, await file.read())
    try:
        vectors = app.state.model.encode([x["text"] for x in chunks], normalize_embeddings=True)
        app.state.documents[name] = [{**chunk,"vector":vector} for chunk,vector in zip(chunks,vectors)]
    except Exception:
        raise HTTPException(503, "Storage or embedding service unavailable")
    return {"source":name,"chunks":len(chunks),"status":"indexed"}

@app.delete("/documents/{source}", dependencies=[Depends(require_key)])
def delete(source: str):
    if source not in app.state.documents: raise HTTPException(404,"Document not found")
    count = len(app.state.documents.pop(source))
    return {"source":source,"deleted_chunks":count,"status":"deleted"}
