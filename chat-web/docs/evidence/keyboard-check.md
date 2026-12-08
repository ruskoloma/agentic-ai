# Keyboard and accessibility check

December 6, 2026. Chrome on macOS, local chat-web, Ollama with `llama3.2:3b`.

- Used Tab and Shift+Tab to move through controls, Enter and Space to activate them. Chat controls had visible labels and focus. Enter sent a message, Shift+Enter inserted a line break, and Space on New chat cleared the old conversation.
- Started a quiz from networking notes and saw focus move to the first question. Tab reached an answer. Space or Enter selected it, all four answer buttons locked, and focus moved to Next. The live status contained correct or incorrect feedback and an explanation.
- Verified that Tab moved from Next to Return to chat, and Shift+Tab returned to Next. Enter advanced to the next question and put focus on its heading.
- Answered all five questions. One correct answer and four incorrect answers produced **1 out of 5**. Space on Return to chat restored focus to Generate a quiz and preserved the two chat messages, selected model, and unsent draft.
- At a 390 px Chrome viewport, the quiz had no horizontal overflow, answer buttons were at least 48 px tall, and keyboard focus had a visible 3 px outline. The incorrect state included text and changed color.
- Verified that generated text uses `textContent`. The VS Code agent's DOM check also exercised literal HTML-like text and attempts to score the same answer twice.

Chrome Lighthouse ran on desktop with Accessibility only. [Navigation](lighthouse-navigation.png) scored 100 on a fresh load. [Snapshot](lighthouse-snapshot.png) passed all 20 applicable audits after answering a quiz question and returning to chat, where the conversation was visible. The [Navigation data](lighthouse-navigation.json) and [Snapshot data](lighthouse-snapshot.json) both record a score of 100. The audits complement the keyboard walkthrough.
