"""
HTTP API for the hateful meme detector. Reuses detect_hateful_meme() from hfm_detector.py.

Run with:
    .hfm/bin/python server.py [port]
Then open http://localhost:8000 (after `npm run build` in frontend/), or run the
Vite dev server in frontend/ which proxies /api to this server.
"""
import os
import sys
import threading
import time

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.staticfiles import StaticFiles

from hfm_detector import detect_hateful_meme

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ALLOWED_TYPES = {"image/png", "image/jpeg", "image/webp", "image/gif"}
MAX_BYTES = 15 * 1024 * 1024

app = FastAPI(title="Hateful Meme Detector")

# One model on a local GPU: run analyses one at a time rather than in parallel.
_model_lock = threading.Lock()


def _detect(data: bytes, mime: str) -> dict:
    with _model_lock:
        return detect_hateful_meme(data, mime)


@app.get("/api/health")
def health():
    return {"ok": True}


@app.post("/api/detect")
async def detect(file: UploadFile = File(...)):
    if file.content_type not in ALLOWED_TYPES:
        raise HTTPException(status_code=415, detail=f"Unsupported file type: {file.content_type}")
    data = await file.read()
    if not data:
        raise HTTPException(status_code=400, detail="Empty file")
    if len(data) > MAX_BYTES:
        raise HTTPException(status_code=413, detail="Image is larger than 15 MB")

    started = time.time()
    try:
        result = await run_in_threadpool(_detect, data, file.content_type)
    except Exception as e:
        raise HTTPException(status_code=503, detail=f"Analysis failed (is Ollama running?): {e}")
    result["seconds"] = round(time.time() - started, 1)
    return result


# Serve the built frontend if present.
DIST = os.path.join(BASE_DIR, "frontend", "dist")
if os.path.isdir(DIST):
    app.mount("/", StaticFiles(directory=DIST, html=True), name="frontend")


if __name__ == "__main__":
    import uvicorn

    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
    uvicorn.run(app, host="127.0.0.1", port=port)
