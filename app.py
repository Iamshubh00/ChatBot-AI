import os
import sys
from functools import lru_cache

import requests
from bs4 import BeautifulSoup
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from google import genai
from pydantic import BaseModel

app = FastAPI()
templates = Jinja2Templates(directory="templates")

API_KEY = "YOUR_API_KEY_HERE"

MODEL_NAME = "gemini-2.5-flash"
TARGET_URL = "https://svecw.edu.in/"


try:
    os.environ["GEMINI_API_KEY"] = API_KEY
    client = genai.Client()
except Exception as e:
    print(f"Error initializing Gemini client: {e}")
    sys.exit(1)


class AskRequest(BaseModel):
    question: str


@lru_cache(maxsize=1)
def get_website_text() -> str:
    print(f"Fetching website: {TARGET_URL}")
    try:
        headers = {"User-Agent": "Mozilla/5.0"}
        response = requests.get(TARGET_URL, headers=headers, timeout=10)
        response.raise_for_status()

        soup = BeautifulSoup(response.text, "html.parser")
        for tag in soup(["script", "style"]):
            tag.extract()

        text = soup.get_text(separator="\n")
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        return "\n".join(lines)
    except Exception as e:
        raise ValueError(f"Error fetching website: {e}")


@app.get("/", response_class=HTMLResponse)
async def read_root(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})


@app.get("/about", response_class=HTMLResponse)
async def read_about(request: Request):
    return templates.TemplateResponse("about.html", {"request": request})


@app.post("/ask")
async def ask_question(req: AskRequest):
    try:
        content = get_website_text()
        prompt = f"""
        Website content:
        {content}

        Question:
        {req.question}
        """
        response = client.models.generate_content(
            model=MODEL_NAME,
            contents=prompt
        )
        return {"answer": response.text}
        
    except ValueError as ve:
        raise HTTPException(status_code=400, detail=str(ve))
    except Exception as e:
        raise HTTPException(status_code=500, detail="Internal Server Error: " + str(e))
