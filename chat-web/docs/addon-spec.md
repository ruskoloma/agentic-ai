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
- A new POST /quiz accepts the selected model and chat history, requests a structured, non-streaming response from local Ollama, and returns exactly five questions. Each question contains a question, four distinct nonempty answer choices, one valid correct choice, and a short explanation. Retry once if the model returns malformed JSON or an invalid quiz structure, including duplicate choices. If the second response is invalid, return a clear error without opening the quiz. Do not retry insufficient material or connection failures. No quiz is saved server-side.
- While generating, show progress and prevent duplicate requests; on failure, show a readable error and allow retry. If Ollama is unavailable, report that without destroying the chat.
- An answer locks that question, shows feedback including the correct answer and explanation, and can only count once. Next becomes available after answering; after question five, show the total correct. Returning to chat does not add quiz prompts or answers to chat history.
- Treat all generated content as plain text. The quiz view must be keyboard accessible and announce feedback without relying on color alone.

## Constraints
- FastAPI and local Ollama only; plain local HTML, CSS and JavaScript; no new Python packages or external assets. Preserve /health, /echo, /models and /chat.
- Follow docs/design.md and AGENTS.md. Use the existing test suite with fake Ollama for automated checks.
- My constraint: only the current conversation is used; quiz generation must not silently add outside material or persist the conversation.

## Out of scope
Accounts, saved quizzes or chats across reloads, document uploads, paid APIs, model fine-tuning, and guaranteeing the factual accuracy of model-generated answers.

## Networking notes for the demo

> Networking notes: DNS (Domain Name System) maps domain names to IP addresses. Routers forward packets between networks. Switches forward local Ethernet frames using MAC addresses. TCP uses acknowledgments and retransmissions for reliable delivery. UDP sends datagrams without a delivery guarantee. DHCP automatically assigns IP addresses. HTTPS uses TLS to encrypt traffic. A subnet mask identifies the network portion of an IP address. Summarize these notes in one sentence.

## Done when

1. Start Ollama and chat-web using the [README](../README.md). On the chat page, select `llama3.2:3b` and send the [networking notes above](#networking-notes-for-the-demo). After a reply, select **Generate a quiz**. It opens a separate view with question 1 of 5 and four answer choices.
2. Use Tab and Enter or Space to select an answer. Check that the answer buttons lock, correct or incorrect feedback names or labels the correct answer and gives an explanation, and Next becomes available. Finish all five questions, count the correct answers, and compare the total with the displayed score. Return to chat and check the original messages and model are still present.
3. Start a new chat. Try generating a quiz before sending anything. Then send a greeting, wait for a reply, and try again. Both show a readable error without opening a quiz. Add the [networking notes above](#networking-notes-for-the-demo) to the same conversation and retry after the reply. A five-question quiz opens.
4. While the study conversation is open, stop Ollama and request a quiz. The error explains that Ollama cannot be reached and the chat remains visible. Restart Ollama and retry. The quiz opens without reentering the notes.
5. Run `python -m pytest` from `chat-web` with Ollama stopped. Tests verify the selected model, ordered history and non-streaming request, a full five-question answer, a single retry on invalid JSON or quiz structure, and an error after two invalid responses.
6. Check the Editorial design at phone width. The page stays within 390 px and the focused choice has a visible outline. In Chrome Lighthouse, run Accessibility only in Navigation mode on a fresh load and in Snapshot mode after answering a quiz question and returning to chat with the messages visible. Both reports meet the 95-point target.
