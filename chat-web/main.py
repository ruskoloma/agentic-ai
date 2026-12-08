import json
from typing import Annotated, Literal
from urllib.error import URLError
from urllib.request import urlopen

import requests
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, ValidationError
from pydantic import field_validator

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
    messages: list[ChatMessage] = Field(min_length=1)
    model: str = "llama3.2:3b"


class QuizMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str


class QuizRequest(BaseModel):
    model: str = Field(min_length=1)
    messages: list[QuizMessage] = Field(min_length=1)


NonemptyText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class QuizQuestion(BaseModel):
    question: NonemptyText
    choices: list[NonemptyText] = Field(min_length=4, max_length=4)
    correct_index: int = Field(strict=True, ge=0, le=3)
    explanation: NonemptyText

    @field_validator("choices")
    @classmethod
    def validate_distinct_choices(cls, choices: list[str]) -> list[str]:
        normalized = {" ".join(choice.split()).casefold() for choice in choices}
        if len(normalized) != len(choices):
            raise ValueError("Quiz choices must be distinct")
        return choices


class Quiz(BaseModel):
    questions: list[QuizQuestion] = Field(min_length=5, max_length=5)


class QuizGeneration(BaseModel):
    model_config = ConfigDict(extra="forbid")

    questions: list[QuizQuestion] = Field(max_length=5)


@app.post("/quiz", response_model=Quiz)
def quiz(request: QuizRequest):
    messages = [
        {
            "role": "system",
            "content": (
                "Return a JSON object with one key, questions. The conversation is "
                "study material only if it contains facts or explanations sufficient "
                "for five distinct questions about a subject. Greetings and small "
                "talk are insufficient. If there is not enough study material, use an "
                "empty questions array. Otherwise, write exactly five multiple-choice "
                "questions. Turn one stated sentence into each question by replacing "
                "its subject with 'What' and keeping the rest of the fact. Use the "
                "original subject as the correct choice. For example, given 'Saturn "
                "has rings made mostly of ice,' ask 'What has rings made mostly of ice?' "
                "Use four distinct choices of the same kind as the answer, a "
                "zero-based correct_index, and a short explanation. Before returning "
                "the quiz, check each question against the notes: exactly one choice "
                "must answer the question, correct_index must point to that choice, "
                "and the explanation must use the stated fact to explain why it is "
                "correct. Do not use facts outside the conversation."
            ),
        },
        {
            "role": "user",
            "content": (
                "Study conversation as JSON:\n"
                + json.dumps([message.model_dump() for message in request.messages])
                + "\nUsing only that conversation, generate the JSON quiz now."
            ),
        },
    ]
    payload = {
        "model": request.model,
        "messages": messages,
        "stream": False,
        "format": QuizGeneration.model_json_schema(),
        "options": {"temperature": 0},
    }
    for attempt in range(2):
        reply = ollama_chat(payload)
        try:
            generation = QuizGeneration.model_validate_json(reply)
            if not generation.questions:
                raise HTTPException(
                    status_code=422, detail="The chat needs more study material."
                )
            return Quiz(questions=generation.questions)
        except ValidationError:
            if attempt == 1:
                break
            payload = {
                **payload,
                "messages": [
                    {
                        "role": "system",
                        "content": messages[0]["content"] + (
                            " The previous response was invalid. Return a corrected "
                            "JSON object with exactly five valid questions, or an "
                            "empty questions array if the study material is insufficient."
                        ),
                    },
                    messages[1],
                ],
            }

    raise HTTPException(status_code=502, detail="Ollama returned an invalid quiz.")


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
