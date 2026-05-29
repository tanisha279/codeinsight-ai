from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from typing import List
import os

from backend.ast_analyzer import analyze_code
from backend.llm_service import chat_with_codebase, init_llm

app = FastAPI(title="Codebase Understanding API")

# Setup CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize GenAI if key is present
init_llm()

class ChatMessage(BaseModel):
    role: str
    content: str
    
class ChatRequest(BaseModel):
    source_code: str
    history: List[ChatMessage]
    message: str

@app.post("/api/analyze")
async def analyze_file(file: UploadFile = File(...)):
    if not file.filename.endswith('.py'):
        raise HTTPException(status_code=400, detail="Only Python (.py) files are supported right now.")
        
    content = await file.read()
    try:
        source_code = content.decode('utf-8')
    except UnicodeDecodeError:
        raise HTTPException(status_code=400, detail="Unable to decode file as UTF-8.")
        
    analysis = analyze_code(source_code)
    
    if "error" in analysis:
        raise HTTPException(status_code=400, detail=f"Syntax Error in Python code: {analysis['error']}")
        
    return {
        "filename": file.filename,
        "source_code": source_code,
        "analysis": analysis
    }

@app.post("/api/chat")
async def chat(request: ChatRequest):
    response_text = chat_with_codebase(
        request.source_code, 
        [h.dict() for h in request.history], 
        request.message
    )
    return {"reply": response_text}

# Mount frontend
os.makedirs("frontend", exist_ok=True)
app.mount("/", StaticFiles(directory="frontend", html=True), name="frontend")
