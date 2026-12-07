# Add-on spec: Generate a quiz

## Goal
Help a student check their understanding of study material discussed in the current chat by turning it into a five-question multiple-choice quiz.

## What the user can do
- Select Generate a quiz from the current chat, then answer one question at a time in a separate quiz view.
- Choose one of four answers, receive immediate correct/incorrect feedback and a short explanation, then advance.
- See a score out of five after the final answer and return to the unchanged conversation.

## Behavior details
- Use the selected model and the current successfully completed conversation as the source; do not include failed or unsent messages. Keep the chat and quiz state in the browser, without server storage.
- If the chat is empty or lacks enough study material, show a clear error and do not open a quiz. Ask the local model to classify whether the conversation contains enough material; this is a best-effort assessment, not a factual guarantee.
- A new POST /quiz accepts the selected model and chat history, requests a structured, non-streaming response from local Ollama, and returns exactly five questions. Each question contains a question, four nonempty answer choices, one valid correct choice, and a short explanation. Retry once if the model returns malformed JSON or an invalid quiz structure. If the second response is invalid, return a clear error without opening the quiz. Do not retry insufficient material or connection failures. No quiz is saved server-side.
- While generating, show progress and prevent duplicate requests; on failure, show a readable error and allow retry. If Ollama is unavailable, report that without destroying the chat.
- An answer locks that question, shows feedback including the correct answer and explanation, and can only count once. Next becomes available after answering; after question five, show the total correct. Returning to chat does not add quiz prompts or answers to chat history.
- Treat all generated content as plain text. The quiz view must be keyboard accessible and announce feedback without relying on color alone.

## Constraints
- FastAPI and local Ollama only; plain local HTML, CSS and JavaScript; no new Python packages or external assets. Preserve /health, /echo, /models and /chat.
- Follow docs/design.md and AGENTS.md. Use the existing test suite with fake Ollama for automated checks.
- My constraint: only the current conversation is used; quiz generation must not silently add outside material or persist the conversation.

## Out of scope
Accounts, saved quizzes or chats across reloads, document uploads, paid APIs, model fine-tuning, and guaranteeing the factual accuracy of model-generated answers.

## Done when
- POST /quiz with a valid model response returns exactly five questions, each with four choices, a valid answer and an explanation; automated tests use a fake Ollama and inspect the request for the selected model, current history and stream=false.
- Empty history and a model response indicating insufficient study material return a clear error and no quiz; automated tests cover a malformed or invalid response followed by success and two invalid responses followed by a readable error.
- Existing verification tests pass, and /quiz returns a readable error when Ollama is stopped.
- A student can generate a quiz, answer five questions one at a time, see immediate feedback and explanations, receive an accurate score, and return to the unchanged chat using keyboard controls.
- The page follows the design spec, uses no external assets, and scores 95 or higher in both Chrome Lighthouse accessibility modes: Navigation on fresh load and Snapshot with quiz controls visible after using chat.
