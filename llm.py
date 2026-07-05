"""
llm.py - Calls local Ollama API with RAG context injected into the prompt.
Model: qwen2:0.5b (500MB, fast on CPU/low-VRAM GPU)
"""

import httpx

OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL_NAME = "qwen2:0.5b"

SYSTEM_PROMPT = """You are a helpful and friendly customer support voice assistant.
Answer the customer's question using ONLY the context provided below.
Keep your answer SHORT (2-3 sentences max) since it will be spoken aloud.
If the context doesn't contain the answer, politely say you'll connect them to a human agent.
Do NOT make up information. Do NOT use bullet points or markdown — plain spoken text only."""


async def generate_response(user_query: str, context: str) -> str:
    """
    Send the user query + RAG context to Ollama and return the LLM's response.
    """
    prompt = f"""Context from knowledge base:
{context}

Customer question: {user_query}

Answer (spoken, 2-3 sentences max):"""

    payload = {
        "model": MODEL_NAME,
        "prompt": prompt,
        "system": SYSTEM_PROMPT,
        "stream": False,
        "options": {
            "temperature": 0.3,
            "num_predict": 150,   # Keep responses short for TTS
            "top_p": 0.9,
        }
    }

    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(OLLAMA_URL, json=payload)
            response.raise_for_status()
            data = response.json()
            answer = data.get("response", "").strip()
            print(f"[LLM] Response: {answer}")
            return answer
    except httpx.ConnectError:
        return "I'm sorry, the AI model is not running. Please make sure Ollama is started with qwen2:0.5b."
    except Exception as e:
        print(f"[LLM] Error: {e}")
        return "I'm sorry, I encountered an error. Please try again."
