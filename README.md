# Hateful-Meme-Detector
A RAG model using LangChain to detect whether a meme is hateful or not

## Setup
1. Clone the repository
2. Go into the repository and create a venv using ```python -m venv <venv-name>```
3. Install necessary packages with ```pip install -r requirements.txt```
4. Install ollama and pull qwen3.5:9b model.
5. Run ollama server with ```ollama serve```
6. Run the detector with ```python hfm_detector.py <meme_path>```
