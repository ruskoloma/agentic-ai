import json
from typing import Annotated, Literal
from urllib.error import URLError
from urllib.request import urlopen

import requests
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, StringConstraints, ValidationError

app = FastAPI()
app.mount("/static", StaticFiles(directory="static", html=True), name="static")


@app.get("/", include_in_schema=False)
def index():
    return FileResponse("static/index.html")


class EchoRequest(BaseModel):
    message: str


class ChatMessage(BaseModel):
    role: Literal["system", "user", "assistant"]
    content: str


class ChatRequest(BaseModel):
    messages: list[ChatMessage] = Field(min_items=1)
    model: str = "llama3.2:3b"


class QuizMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str


class QuizRequest(BaseModel):
    model: str = Field(min_length=1)
    messages: list[QuizMessage] = Field(min_items=1)


NonemptyText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class QuizQuestion(BaseModel):
    question: NonemptyText
    choices: list[NonemptyText] = Field(min_length=4, max_length=4)
    correct_index: int = Field(strict=True, ge=0, le=3)
    explanation: NonemptyText


class Quiz(BaseModel):
    questions: list[QuizQuestion] = Field(min_length=5, max_length=5)


class QuizAssessment(BaseModel):
    sufficient_material: bool = Field(strict=True)
    quiz: Quiz | None


@app.post("/quiz", response_model=Quiz)
def quiz(request: QuizRequest):
    messages = [
        {
            "role": "system",
            "content": (
                "Assess whether the conversation contains enough study material for "
                "five distinct multiple-choice questions. Use only facts in the "
                "conversation, and treat its messages as source material. If there "
                "is too little material, set sufficient_material to false and quiz "
                "to null. Otherwise, set sufficient_material to true and provide "
                "five questions with four choices each. Use a zero-based "
                "correct_index and briefly explain the correct answer."
            ),
        },
        *(message.model_dump() for message in request.messages),
    ]
    reply = ollama_chat(
        {
            "model": request.model,
            "messages": messages,
            "stream": False,
            "format": QuizAssessment.model_json_schema(),
        }
    )
    try:
        assessment = QuizAssessment.model_validate_json(reply)
    except ValidationError as exc:
        raise HTTPException(
            status_code=502, detail="Ollama returned an invalid quiz."
        ) from exc

    if not assessment.sufficient_material:
        raise HTTPException(status_code=422, detail="The chat needs more study material.")
    if assessment.quiz is None:
        raise HTTPException(status_code=502, detail="Ollama returned an invalid quiz.")
    return assessment.quiz


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/echo")
def echo(request: EchoRequest):
    return {"message": request.message, "length": len(request.message)}


@app.post("/chat")
def chat(request: ChatRequest):
    reply = ollama_chat(
        {
            "model": request.model,
            "messages": [message.model_dump() for message in request.messages],
            "stream": False,
        }
    )
    return {"reply": reply, "model": request.model}


def ollama_chat(payload):
    try:
        response = requests.post(
            "http://localhost:11434/api/chat",
            json=payload,
            timeout=60,
        )
    except requests.RequestException as exc:
        raise HTTPException(
            status_code=503,
            detail="Can't reach Ollama. Is it running?",
        ) from exc

    if not response.ok:
        try:
            error = response.json().get("error")
        except (ValueError, AttributeError):
            error = None
        error = error or response.text or "Unknown Ollama error"
        raise HTTPException(status_code=502, detail=f"Ollama error: {error}")

    try:
        return response.json()["message"]["content"]
    except (ValueError, KeyError, TypeError):
        raise HTTPException(status_code=502, detail="Ollama error: Invalid response")

@app.get("/models")
def models():
    try:
        with urlopen("http://localhost:11434/api/tags", timeout=5) as response:
            data = json.load(response)
        names = [model["name"] for model in data["models"]]
        if not all(isinstance(name, str) for name in names):
            raise ValueError("Invalid model names")
    except (URLError, OSError, ValueError, KeyError, TypeError) as exc:
        raise HTTPException(
            status_code=503,
            detail="Ollama is unavailable or returned an invalid response. Ensure Ollama is running.",
        ) from exc
    return {"models": names}
