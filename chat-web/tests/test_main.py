import io
import json
from html.parser import HTMLParser
from types import SimpleNamespace
from unittest.mock import Mock
from urllib.error import URLError

import pytest
import requests
from fastapi.testclient import TestClient

import main


@pytest.fixture(autouse=True)
def ollama(monkeypatch):
    # Unexpected Ollama calls fail before any network request can be made.
    post = Mock(side_effect=AssertionError("Unexpected Ollama chat call"))
    urlopen = Mock(side_effect=AssertionError("Unexpected Ollama models call"))
    monkeypatch.setattr(main.requests, "post", post)
    monkeypatch.setattr(main, "urlopen", urlopen)
    return SimpleNamespace(post=post, urlopen=urlopen)


@pytest.fixture
def client(ollama):
    with TestClient(main.app) as test_client:
        yield test_client


def allow_chat(ollama, reply="Hello!"):
    ollama.post.side_effect = None
    ollama.post.return_value = Mock(
        ok=True, json=Mock(return_value={"message": {"content": reply}})
    )


def test_health_returns_ok(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_echo_returns_message_and_character_count(client):
    message = "Hello, café 👋"

    response = client.post("/echo", json={"message": message})

    assert response.status_code == 200
    assert response.json() == {"message": message, "length": len(message)}


def test_echo_without_message_returns_validation_error(client):
    response = client.post("/echo", json={})

    assert response.status_code == 422
    errors = response.json()["detail"]
    assert any(
        error["loc"] == ["body", "message"]
        and "required" in error["msg"].lower()
        for error in errors
    )


def test_models_lists_installed_names(client, ollama):
    ollama.urlopen.side_effect = None
    ollama.urlopen.return_value = io.BytesIO(
        json.dumps(
            {"models": [{"name": "llama3.2:3b"}, {"name": "qwen2.5:7b"}]}
        ).encode()
    )

    response = client.get("/models")

    assert response.status_code == 200
    assert response.json() == {"models": ["llama3.2:3b", "qwen2.5:7b"]}
    ollama.urlopen.assert_called_once_with(
        "http://localhost:11434/api/tags", timeout=5
    )


def test_models_returns_503_when_ollama_is_down(client, ollama):
    ollama.urlopen.side_effect = URLError("Connection refused")

    response = client.get("/models")

    assert response.status_code == 503
    assert response.json() == {
        "detail": (
            "Ollama is unavailable or returned an invalid response. "
            "Ensure Ollama is running."
        )
    }
    ollama.urlopen.assert_called_once()


def test_chat_returns_reply_and_default_model(client, ollama):
    allow_chat(ollama, reply="Hello, Ada!")

    response = client.post(
        "/chat", json={"messages": [{"role": "user", "content": "I'm Ada."}]}
    )

    assert response.status_code == 200
    assert response.json() == {"reply": "Hello, Ada!", "model": "llama3.2:3b"}
    assert ollama.post.call_args.kwargs["json"]["model"] == "llama3.2:3b"


def test_chat_sends_whole_history_without_streaming(client, ollama):
    allow_chat(ollama, reply="Your name is Ada.")
    messages = [
        {"role": "system", "content": "Remember the user's name."},
        {"role": "user", "content": "I'm Ada."},
        {"role": "assistant", "content": "Hello, Ada!"},
        {"role": "user", "content": "What is my name?"},
    ]

    response = client.post("/chat", json={"messages": messages})

    assert response.status_code == 200
    assert response.json() == {
        "reply": "Your name is Ada.",
        "model": "llama3.2:3b",
    }
    ollama.post.assert_called_once_with(
        "http://localhost:11434/api/chat",
        json={"model": "llama3.2:3b", "messages": messages, "stream": False},
        timeout=60,
    )


def test_chat_uses_selected_model(client, ollama):
    allow_chat(ollama)
    messages = [{"role": "user", "content": "Hi"}]

    response = client.post(
        "/chat", json={"messages": messages, "model": "qwen2.5:7b"}
    )

    assert response.status_code == 200
    assert response.json() == {"reply": "Hello!", "model": "qwen2.5:7b"}
    ollama.post.assert_called_once_with(
        "http://localhost:11434/api/chat",
        json={"model": "qwen2.5:7b", "messages": messages, "stream": False},
        timeout=60,
    )


@pytest.mark.parametrize("payload", [{"messages": []}, {}], ids=["empty", "missing"])
def test_chat_rejects_empty_or_missing_history(client, ollama, payload):
    response = client.post("/chat", json=payload)

    assert response.status_code == 422
    errors = response.json()["detail"]
    assert any(
        error["loc"] == ["body", "messages"] and error["msg"]
        for error in errors
    )
    ollama.post.assert_not_called()


def test_chat_returns_502_with_ollama_error(client, ollama):
    ollama.post.side_effect = None
    ollama.post.return_value = Mock(
        ok=False, json=Mock(return_value={"error": "model 'missing' not found"})
    )

    response = client.post(
        "/chat",
        json={"messages": [{"role": "user", "content": "Hi"}], "model": "missing"},
    )

    assert response.status_code == 502
    assert response.json() == {"detail": "Ollama error: model 'missing' not found"}
    ollama.post.assert_called_once()


def test_chat_returns_503_when_ollama_is_down(client, ollama):
    ollama.post.side_effect = requests.ConnectionError("Connection refused")

    response = client.post(
        "/chat", json={"messages": [{"role": "user", "content": "Hi"}]}
    )

    assert response.status_code == 503
    assert response.json() == {"detail": "Can't reach Ollama. Is it running?"}
    ollama.post.assert_called_once()


def test_quiz_generates_questions_from_ordered_history(client, ollama):
    model = "qwen2.5:7b"
    messages = [
        {"role": "user", "content": "What is photosynthesis?"},
        {"role": "assistant", "content": "Plants use light to make sugars."},
    ]
    quiz = {
        "questions": [
            {
                "question": question,
                "choices": ["Light", "Sugar", "Water", "Oxygen"],
                "correct_index": correct_index,
                "explanation": "Plants use light to make sugars.",
            }
            for question, correct_index in [
                ("What powers photosynthesis?", 0),
                ("What food do plants make?", 1),
                ("What energy source do plants use to make sugar?", 0),
                ("What does photosynthesis produce for the plant?", 1),
                ("What supplies the energy for making plant food?", 0),
            ]
        ]
    }
    allow_chat(ollama, reply=json.dumps(quiz))

    response = client.post("/quiz", json={"model": model, "messages": messages})

    assert response.status_code == 200
    assert response.json() == quiz
    ollama.post.assert_called_once()
    args, kwargs = ollama.post.call_args
    assert args == ("http://localhost:11434/api/chat",)
    payload = kwargs["json"]
    assert payload["model"] == model
    assert payload["messages"][0] == {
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
    }
    transcript, = payload["messages"][1:]
    assert transcript["role"] == "user"
    prefix, transcript_json, request_text = transcript["content"].split("\n")
    assert prefix == "Study conversation as JSON:"
    assert json.loads(transcript_json) == messages
    assert request_text == "Using only that conversation, generate the JSON quiz now."
    assert payload["stream"] is False
    assert set(payload["format"]["properties"]) == {"questions"}
    assert payload["format"]["required"] == ["questions"]
    assert payload["format"]["properties"]["questions"]["maxItems"] == 5
    assert payload["format"]["additionalProperties"] is False
    assert payload["options"] == {"temperature": 0}


QUIZ_REQUEST = {
    "model": "qwen2.5:7b",
    "messages": [{"role": "user", "content": "Plants use light to make sugars."}],
}
QUIZ_QUESTION = {
    "question": "What powers photosynthesis?",
    "choices": ["Light", "Sugar", "Water", "Oxygen"],
    "correct_index": 0,
    "explanation": "Plants use light to make sugars.",
}


@pytest.mark.parametrize(
    "reply",
    [
        "{",
        "{}",
        '{"questions": null}',
        '{"questions": [], "extra": true}',
        json.dumps({"questions": [QUIZ_QUESTION] * 4}),
        json.dumps({"questions": [QUIZ_QUESTION] * 6}),
        json.dumps({"questions": [{}] * 5}),
        *(
            json.dumps({"questions": [dict(QUIZ_QUESTION, **changes)] * 5})
            for changes in [
                {"question": " "},
                {"choices": ["Light"] * 3},
                {"choices": ["Light"] * 5},
                {"choices": ["Light", "Sugar", "Water", " "]},
                {"correct_index": 4},
                {"correct_index": "0"},
                {"explanation": " "},
            ]
        ),
    ],
)
def test_quiz_rejects_invalid_generation_after_one_retry(client, ollama, reply):
    allow_chat(ollama, reply=reply)

    response = client.post("/quiz", json=QUIZ_REQUEST)

    assert response.status_code == 502
    assert response.json() == {"detail": "Ollama returned an invalid quiz."}
    assert ollama.post.call_count == 2


def test_quiz_recovers_from_invalid_generation(client, ollama):
    quiz = {"questions": [QUIZ_QUESTION] * 5}
    ollama.post.side_effect = [
        Mock(ok=True, json=Mock(return_value={"message": {"content": "{"}})),
        Mock(ok=True, json=Mock(return_value={"message": {"content": json.dumps(quiz)}})),
    ]

    response = client.post("/quiz", json=QUIZ_REQUEST)

    assert response.status_code == 200
    assert response.json() == quiz
    first_call, second_call = ollama.post.call_args_list
    first_payload = first_call.kwargs["json"]
    retry_payload = second_call.kwargs["json"]
    first_system, first_transcript = first_payload["messages"]
    retry_system, retry_transcript = retry_payload["messages"]
    assert retry_transcript == first_transcript
    assert retry_system["role"] == "system"
    assert retry_system["content"].removeprefix(first_system["content"]) == (
        " The previous response was invalid. Return a corrected "
        "JSON object with exactly five valid questions, or an "
        "empty questions array if the study material is insufficient."
    )


@pytest.mark.parametrize(
    "choices",
    [
        ["Light", "Sugar", "Water", "Light"],
        ["Visible light", "Sugar", "Water", "  VISIBLE\t LIGHT  "],
    ],
    ids=["exact", "case-and-whitespace"],
)
def test_quiz_rejects_duplicate_choices_after_one_retry(client, ollama, choices):
    question = dict(QUIZ_QUESTION, choices=choices)
    allow_chat(ollama, reply=json.dumps({"questions": [question] * 5}))

    response = client.post("/quiz", json=QUIZ_REQUEST)

    assert response.status_code == 502
    assert response.json() == {"detail": "Ollama returned an invalid quiz."}
    assert ollama.post.call_count == 2


def test_quiz_recovers_from_duplicate_choices(client, ollama):
    quiz = {"questions": [QUIZ_QUESTION] * 5}
    duplicate = dict(QUIZ_QUESTION, choices=["Light", "Sugar", "Water", " light "])
    invalid_quiz = {"questions": [duplicate, *quiz["questions"][1:]]}
    ollama.post.side_effect = [
        Mock(ok=True, json=Mock(return_value={"message": {"content": json.dumps(reply)}}))
        for reply in (invalid_quiz, quiz)
    ]

    response = client.post("/quiz", json=QUIZ_REQUEST)

    assert response.status_code == 200
    assert response.json() == quiz
    assert ollama.post.call_count == 2


def test_quiz_does_not_retry_insufficient_material(client, ollama):
    allow_chat(ollama, reply='{"questions": []}')

    response = client.post("/quiz", json=QUIZ_REQUEST)

    assert response.status_code == 422
    assert response.json() == {"detail": "The chat needs more study material."}
    ollama.post.assert_called_once()


@pytest.mark.parametrize(
    ("upstream", "status_code", "detail"),
    [
        (
            Mock(ok=False, json=Mock(return_value={"error": "model unavailable"})),
            502,
            "Ollama error: model unavailable",
        ),
        (
            Mock(ok=True, json=Mock(return_value={})),
            502,
            "Ollama error: Invalid response",
        ),
        (requests.ConnectionError(), 503, "Can't reach Ollama. Is it running?"),
    ],
    ids=["upstream-error", "invalid-upstream-response", "disconnected"],
)
def test_quiz_does_not_retry_ollama_failures(client, ollama, upstream, status_code, detail):
    ollama.post.side_effect = [upstream]

    response = client.post("/quiz", json=QUIZ_REQUEST)

    assert response.status_code == status_code
    assert response.json() == {"detail": detail}
    ollama.post.assert_called_once()


@pytest.mark.parametrize(
    "history", [{}, {"messages": []}], ids=["missing", "empty"]
)
def test_quiz_rejects_missing_or_empty_history(client, ollama, history):
    response = client.post("/quiz", json={"model": "qwen2.5:7b", **history})

    assert response.status_code == 422
    assert any(
        error["loc"] == ["body", "messages"] and error["msg"]
        for error in response.json()["detail"]
    )
    ollama.post.assert_not_called()
    ollama.urlopen.assert_not_called()


@pytest.mark.parametrize(
    ("payload", "location"),
    [
        ({"messages": [{"role": "user", "content": "Hi"}]}, ["model"]),
        (
            {"model": "qwen2.5:7b", "messages": [{"role": "system", "content": "Hi"}]},
            ["messages", 0, "role"],
        ),
    ],
    ids=["missing-model", "system-role"],
)
def test_quiz_validates_model_and_message_roles(client, ollama, payload, location):
    response = client.post("/quiz", json=payload)

    assert response.status_code == 422
    assert any(
        error["loc"] == ["body", *location] and error["msg"]
        for error in response.json()["detail"]
    )
    ollama.post.assert_not_called()
    ollama.urlopen.assert_not_called()


class PageParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.elements = {}
        self.labels = set()

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "id" in attrs:
            self.elements[attrs["id"]] = (tag, attrs)
        if tag == "label":
            self.labels.add(attrs.get("for"))


def test_root_serves_chat_page_with_controls(client):
    response = client.get("/")

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
    page = PageParser()
    page.feed(response.text)
    for element_id, tag in {
        "model": "select",
        "message": "textarea",
        "send": "button",
        "new-chat": "button",
    }.items():
        assert page.elements[element_id][0] == tag
    assert {"messages", "status"} <= page.elements.keys()
    assert {"model", "message"} <= page.labels
    assert page.elements["status"][1]["role"] == "status"
    assert "Send" in response.text
    assert "New chat" in response.text


def test_root_serves_quiz_action_and_hidden_view(client):
    response = client.get("/")

    assert response.status_code == 200
    page = PageParser()
    page.feed(response.text)
    tag, action = page.elements["generate-quiz"]
    assert tag == "button"
    assert action["type"] == "button"
    assert "Generate a quiz" in response.text
    assert page.elements["quiz-status"][1]["role"] == "status"
    tag, view = page.elements["quiz"]
    assert tag == "section"
    assert "hidden" in view
    assert page.elements[view["aria-labelledby"]][0] == "h2"
