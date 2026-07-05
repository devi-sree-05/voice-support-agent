# 🎙️ Voice Customer Support Agent — POC

A local, lightweight voice AI agent that answers customer queries using:
- **STT**: faster-whisper (tiny model, ~75MB, CPU)
- **RAG**: keyword search over a plain text knowledge base
- **LLM**: Ollama `qwen2:0.5b` (500MB, local)
- **TTS**: gTTS (natural voice) with pyttsx3 offline fallback

---

## ⚙️ System Requirements

| Component | Minimum |
|-----------|---------|
| RAM       | 4GB (8GB recommended) |
| CPU       | Any modern x64 |
| GPU       | Optional (CPU works fine) |
| Storage   | ~1GB free |
| OS        | Windows / Linux / macOS |

---

## 🚀 Setup & Run

### Step 1 — Install Ollama
Download from https://ollama.com and install it.

Then pull the model:
```bash
ollama pull qwen2:0.5b
```

Start Ollama (runs in background):
```bash
ollama serve
```

---

### Step 2 — Create Python virtual environment
```bash
python -m venv venv

# Windows:
venv\Scripts\activate

# Linux/Mac:
source venv/bin/activate
```

---

### Step 3 — Install Python dependencies
```bash
pip install -r requirements.txt
```

> On Linux, you may also need: `sudo apt install espeak ffmpeg`

---

### Step 4 — Run the server
```bash
python main.py
```

Open your browser at: **http://localhost:8000**

---

## 🎯 How to Demo

1. Open **http://localhost:8000** in Chrome or Edge
2. Click the **🎤 mic button**
3. Allow microphone access when prompted
4. Ask a question like:
   - *"How long does shipping take?"*
   - *"What is your return policy?"*
   - *"What payment methods do you accept?"*
5. Click **⏹ stop**
6. Watch the pipeline steps light up — STT → RAG → LLM → TTS
7. Hear the spoken answer and see the transcript + KB context used

---

## 📁 Project Structure

```
voice-support-agent/
├── main.py              # FastAPI app (pipeline orchestration)
├── stt.py               # Speech-to-Text (faster-whisper)
├── rag.py               # RAG retrieval (keyword search over KB)
├── llm.py               # LLM call (Ollama API)
├── tts.py               # Text-to-Speech (gTTS / pyttsx3)
├── knowledge_base.txt   # FAQ knowledge base (editable)
├── index.html           # Frontend UI
├── requirements.txt
└── README.md
```

---

## 🔧 Customise the Knowledge Base

Edit `knowledge_base.txt` to add your own Q&A pairs in this format:

```
Q: Your question here?
A: Your answer here.
```

No restart needed — the KB is loaded once at startup. Restart the server after editing.

---

## 🐛 Troubleshooting

| Problem | Fix |
|---------|-----|
| "Model not running" | Run `ollama serve` and `ollama pull qwen2:0.5b` |
| Mic not working | Use Chrome/Edge; allow mic permission |
| Slow response | Normal on CPU; expect 3–8 seconds |
| No audio output | Check browser autoplay; try clicking the page first |
| `ffmpeg` error | Install ffmpeg: `sudo apt install ffmpeg` (Linux) or https://ffmpeg.org (Windows) |

---

## 🏗️ Architecture

```
Browser Mic → [WAV bytes] → FastAPI
                                ↓
                          faster-whisper (STT)
                                ↓
                          knowledge_base.txt (RAG)
                                ↓
                          Ollama qwen2:0.5b (LLM)
                                ↓
                          gTTS / pyttsx3 (TTS)
                                ↓
                        [MP3 bytes] → Browser Speaker
```
