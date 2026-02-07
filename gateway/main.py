import os
import re
from typing import Any, Dict, List, Optional

import httpx
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from fastapi.responses import JSONResponse
from fastapi.requests import Request
from fastapi.exceptions import HTTPException

OLLAMA_OPENAI_BASE = os.getenv("OLLAMA_OPENAI_BASE", "http://ollama:11434/v1").rstrip("/")
DEFAULT_MODEL = os.getenv("DEFAULT_MODEL", "llama3")

app = FastAPI(title="Project Ironclad - Secure On-Prem LLM Gateway")


class ChatMessage(BaseModel):
    role: str
    content: str


class ChatRequest(BaseModel):
    model: str = Field(default=DEFAULT_MODEL)
    messages: List[ChatMessage]
    temperature: Optional[float] = 0.2
    stream: Optional[bool] = False


def luhn_ok(number: str) -> bool:
    # Basic Luhn check for card-like numbers
    digits = [int(c) for c in number if c.isdigit()]
    if not (13 <= len(digits) <= 19):
        return False
    checksum = 0
    parity = len(digits) % 2
    for i, d in enumerate(digits):
        if i % 2 == parity:
            d *= 2
            if d > 9:
                d -= 9
        checksum += d
    return checksum % 10 == 0


def is_valid_tckn(tckn: str) -> bool:
    # Turkish ID validation (11 digits + checksum rules)
    if not re.fullmatch(r"[1-9][0-9]{10}", tckn):
        return False
    digits = [int(c) for c in tckn]
    odd_sum = sum(digits[0:9:2])   # 1,3,5,7,9
    even_sum = sum(digits[1:8:2])  # 2,4,6,8
    d10 = ((odd_sum * 7) - even_sum) % 10
    d11 = (sum(digits[:10])) % 10
    return digits[9] == d10 and digits[10] == d11


def dlp_check(text: str) -> Optional[str]:
    upper = text.upper()

    # Heuristic keywords
    keyword_hit = any(k in upper for k in ["TCKN", "TC KIMLIK", "TC KİMLİK", "KREDI KART", "KREDİ KART", "KART NO", "CARD NUMBER"])

    # TCKN candidates: 11 digits possibly with spaces
    for m in re.finditer(r"\b([1-9]\d{10})\b", text):
        if is_valid_tckn(m.group(1)):
            return "HATA: Hassas veri paylaşamazsınız! (TCKN tespit edildi)"

    # Credit card-ish candidates: 13-19 digits with optional spaces/dashes
    for m in re.finditer(r"\b(?:\d[ -]*?){13,19}\b", text):
        candidate = re.sub(r"[ -]", "", m.group(0))
        if candidate.isdigit() and luhn_ok(candidate):
            return "HATA: Hassas veri paylaşamazsınız! (Kredi kartı tespit edildi)"

    # If keyword hit but no checksum match, still block (KVKK takıntılı mod)
    if keyword_hit:
        return "HATA: Hassas veri paylaşamazsınız! (Hassas veri anahtar kelimesi tespit edildi)"

    return None


@app.get("/health")
def health():
    return {"status": "ok"}


@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    # OpenWebUI JSON bekliyor; content-type garanti edelim
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": {"message": exc.detail, "type": "gateway_error"}},
    )

@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content={"error": {"message": str(exc), "type": "internal_error"}},
    )


@app.get("/v1/models")
async def list_models() -> Dict[str, Any]:
    # Ollama OpenAI-compatible endpoint
    url = f"{OLLAMA_OPENAI_BASE}/models"

    async with httpx.AsyncClient(timeout=30.0) as client:
        try:
            r = await client.get(url)
        except httpx.RequestError as e:
            raise HTTPException(status_code=502, detail=f"Upstream bağlantı hatası: {str(e)}")

    if r.status_code >= 400:
        raise HTTPException(status_code=502, detail=f"Upstream hata: {r.status_code} {r.text[:500]}")

    return r.json()



@app.post("/v1/chat/completions")
async def chat_completions(req: ChatRequest) -> Dict[str, Any]:
    # Merge all user-provided content for scanning
    merged = "\n".join([m.content for m in req.messages if m.content])

    verdict = dlp_check(merged)
    if verdict:
        raise HTTPException(status_code=400, detail=verdict)

    payload["stream"] = False
    payload = req.model_dump()

    

    # Forward to Ollama OpenAI-compatible endpoint
    url = f"{OLLAMA_OPENAI_BASE}/chat/completions"

    async with httpx.AsyncClient(timeout=120.0) as client:
        try:
            r = await client.post(url, json=payload)
        except httpx.RequestError as e:
            raise HTTPException(status_code=502, detail=f"Upstream bağlantı hatası: {str(e)}")

    if r.status_code >= 400:
        raise HTTPException(status_code=502, detail=f"Upstream hata: {r.status_code} {r.text[:500]}")

    return r.json()
