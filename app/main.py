from fastapi import FastAPI, Request
from slowapi import Limiter
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware
from fastapi.responses import JSONResponse

from fastapi import FastAPI, UploadFile, File, HTTPException, Request
from pydantic import BaseModel
from dotenv import load_dotenv
import os
from openai import OpenAI
from pypdf import PdfReader

from app.config import OPENAI_API_KEY
from app.memory import chat_memory
from app.rag import load_pdf, document_text


load_dotenv(override=True)

api_key = os.getenv("OPENAI_API_KEY")
if not api_key:
    raise RuntimeError("OPENAI_API_KEY tidak terbaca")

client = OpenAI(api_key=api_key.strip())

app = FastAPI(title="AI Chatbot V1")
limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter
app.add_middleware(SlowAPIMiddleware)

@app.exception_handler(RateLimitExceeded)
async def rate_limit_handler(request: Request, exc: RateLimitExceeded):
    return JSONResponse(
        status_code=429,
        content={"error": "Terlalu banyak request, pelan-pelan 😄"}
    )

# ======================
# MEMORY
# ======================
chat_history = []
document_text = ""

class ChatRequest(BaseModel):
    message: str

@app.get("/")
def root():
    return {"status": "server running"}

# ======================
# UPLOAD PDF
# ======================
@app.post("/upload")
def upload_pdf(file: UploadFile = File(...)):
    global document_text

    if file.content_type != "application/pdf":
        return {
            "error": "File harus PDF (.pdf)"
        }

    reader = PdfReader(file.file)
    pages = [page.extract_text() for page in reader.pages]
    document_text = "\n".join(pages)

    return {
        "status": "PDF uploaded",
        "pages": len(reader.pages)
    }


# ======================
# CHAT WITH RAG
# ======================
@app.post("/chat")
@limiter.limit("5/minute")
def chat(request: Request, data: ChatRequest):
    return {
        "reply": "Rate limit aktif & endpoint aman"
    }
    try:
        history = chat_memory[req.user_id]
        history.append({"role": "user", "content": req.message})

        context = f"""
Gunakan informasi berikut untuk menjawab.
Jika tidak ada di dokumen, katakan tidak tahu.

DOKUMEN:
{document_text}
"""

        response = client.responses.create(
            model="gpt-4.1-mini",
            input=[
                {"role": "system", "content": context},
                *history
            ]
        )

        reply = response.output_text
        history.append({"role": "assistant", "content": reply})

        return {"reply": reply}

    except Exception as e:
        raise HTTPException(
            status_code=500,
            detail=f"Terjadi kesalahan pada server: {str(e)}"
        )
