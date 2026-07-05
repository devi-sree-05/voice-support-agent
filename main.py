"""
main.py - Voice Customer Support Agent (MCP edition)

Pipeline:
  Audio → STT → Intent Router → MCP tool call (shop data)
                              ↘ RAG fallback (knowledge_base.txt)
                              → LLM → TTS → Audio
"""

import asyncio
import base64
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from stt import transcribe_audio
from rag import retrieve
from llm import generate_response
from tts import synthesize
from intent_router import route
from mcp_client import call_mcp_tool

app = FastAPI(title="Voice Support Agent — MCP Edition")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Request / Response models ─────────────────────────────────────────────────

class AudioRequest(BaseModel):
    audio_base64: str
    audio_format: str = "wav"


class AgentResponse(BaseModel):
    transcript: str
    intent: str          # which route was taken
    context_used: str    # tool result or RAG context
    llm_answer: str
    audio_base64: str


# ── Main pipeline endpoint ────────────────────────────────────────────────────

@app.post("/voice-query", response_model=AgentResponse)
async def voice_query(request: AudioRequest):
    """
    Full pipeline:
    Audio → STT → Intent Router → [MCP Tool | RAG] → LLM → TTS
    """

    # 1. Decode audio bytes
    try:
        audio_bytes = base64.b64decode(request.audio_base64)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid base64 audio data")

    # 2. STT — transcribe speech to text
    transcript = transcribe_audio(audio_bytes)
    if not transcript:
        raise HTTPException(
            status_code=400,
            detail="Could not transcribe audio. Please speak clearly."
        )
    print(f"\n[Pipeline] Transcript: '{transcript}'")

    # 3. Intent router — decide how to handle the query
    routing = route(transcript)
    intent  = routing["intent"]
    params  = routing["params"]
    print(f"[Pipeline] Intent: {intent} | Reason: {routing['reason']}")

    # 4a. MCP tool call — query live shop data
    if intent in ("search_products", "get_product_details", "check_stock"):
        print(f"[Pipeline] Calling MCP tool '{intent}' with params: {params}")
        context = await call_mcp_tool(intent, params)
        print(f"[Pipeline] MCP result: {context[:120]}...")

    # 4b. RAG fallback — query static knowledge base
    else:
        print("[Pipeline] Falling back to RAG knowledge base")
        context = retrieve(transcript)

    # 5. LLM — generate spoken answer using context
    llm_answer = await generate_response(transcript, context)

    # 6. TTS — convert answer to speech
    audio_bytes_out = await asyncio.get_event_loop().run_in_executor(
        None, synthesize, llm_answer
    )
    audio_b64 = base64.b64encode(audio_bytes_out).decode("utf-8")

    return AgentResponse(
        transcript=transcript,
        intent=intent,
        context_used=context,
        llm_answer=llm_answer,
        audio_base64=audio_b64,
    )


# ── Health check ──────────────────────────────────────────────────────────────

@app.get("/health")
async def health():
    return {
        "status": "ok",
        "model": "qwen2:0.5b",
        "stt": "whisper-tiny",
        "mcp": "enabled",
        "shop_api": "http://localhost:8000"
    }


# ── Serve frontend ────────────────────────────────────────────────────────────

@app.get("/", response_class=HTMLResponse)
async def serve_ui():
    with open("index.html", "r", encoding="utf-8") as f:
        return f.read()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8001, reload=True)