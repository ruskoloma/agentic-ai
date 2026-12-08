# Product brief

## Who
A community college student studying for a networking exam uses chat-web on a laptop to work through concepts and examples. They want to check what they remember after discussing a topic.

## The add-on
A Generate a quiz button turns study material already in the current chat into a five-question multiple-choice quiz. Each question has four distinct choices. It gives the student an active way to check understanding without copying the conversation into another tool.

## Success
- The student can start a quiz from a relevant conversation and answer one question at a time.
- Each answer gets immediate feedback and a short explanation, followed by a final score out of five.
- An empty or unsuitable conversation produces a clear error instead of invented questions.
- Invalid model output triggers one retry. If the retry also returns invalid output, the student sees an error.

## Risks
- A small local model may generate malformed questions, inaccurate answers, or claim ordinary chat is study material; validating the format cannot guarantee factual accuracy.
- A short conversation may contain too little study material for five questions.

## Accessibility baseline
The existing chat page scored 100/100 on December 2, 2026, in Chrome Lighthouse 13.5.0 using desktop navigation with only accessibility enabled. The redesigned chat and quiz view will need a fresh audit and manual keyboard review. [Lighthouse JSON report](evidence/lighthouse-baseline.json)
