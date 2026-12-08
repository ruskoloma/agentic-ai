# chat-web — Ruslan Kolomiyets, DVOP311

A FastAPI app for chatting with local Ollama models and generating a five-question quiz from the conversation.

## Run locally

Start Ollama with `ollama serve` if it is stopped. In another terminal, run `ollama pull llama3.2:3b` if the model is missing.

Python 3.13 or newer is required. From the `chat-web` directory, create and activate `.venv` before installing dependencies and starting the app. If you installed a newer version, use its executable in the first command, for example `python3.14`.

```sh
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
uvicorn main:app --reload
```

Open http://127.0.0.1:8000/ for the chat page or http://127.0.0.1:8000/docs for the API.

## Try the quiz

1. Select `llama3.2:3b`, send a message containing study notes, and wait for the reply. For example, send notes on evaporation, condensation, precipitation, runoff, and groundwater infiltration.
2. Click **Generate a quiz**. Choose one of the four answers, read the feedback and explanation, and click **Next**. After five questions, check your score and select **Return to chat** to see the same conversation.
3. Start a **New chat**, send a greeting such as “Hi, how are you?”, and wait for the reply. Try generating a quiz. Check that the page reports insufficient study material and stays in the chat. Then send study notes, wait for the reply, and try again.

## Run the tests

Run the tests from `chat-web` with Python 3.13 or newer: `python -m pytest`. The tests fake Ollama and do not require it to be running.
