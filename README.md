# Hateful-Meme-Detector
A LangChain concept to detect whether a meme is hateful or not

## Setup
1. Clone the repository
2. Go into the repository and create a venv using ```python -m venv <venv-name>```
3. Install necessary packages with ```pip install -r requirements.txt```
4. Install ollama and pull qwen3.5:9b model.
5. Run ollama server with ```ollama serve```
6. Run the detector with ```python hfm_detector.py <meme_path>```

## Web frontend
1. Build the frontend once: ```cd frontend && npm install && npm run build```
2. Start the server: ```python server.py``` (optionally pass a port, e.g. ```python server.py 8001```)
3. Open http://localhost:8000 and drop, choose or paste a meme.

For frontend development, run ```npm run dev``` in `frontend/` alongside `server.py`; the Vite dev server proxies `/api` to port 8000.
