const model = document.querySelector('#model');
const message = document.querySelector('#message');
const messages = document.querySelector('#messages');
const status = document.querySelector('#status');
const send = document.querySelector('#send');
const newChat = document.querySelector('#new-chat');
const generateQuiz = document.querySelector('#generate-quiz');
const quizStatus = document.querySelector('#quiz-status');
const quiz = document.querySelector('#quiz');
const quizHeading = document.querySelector('#quiz-heading');
const chatHistory = [];
let pending = false;
let conversationVersion = 0;

function setPending(value) {
  pending = value;
  send.disabled = value;
  message.disabled = value;
  model.disabled = value;
}

function showStatus(text, isError = false) {
  status.classList.toggle('error', isError);
  status.textContent = text;
}

function showQuizStatus(text, isError = false) {
  quizStatus.classList.toggle('error', isError);
  quizStatus.textContent = text;
}

function resetChat() {
  conversationVersion++;
  chatHistory.length = 0;
  messages.replaceChildren();
  message.value = '';
  showStatus('');
  showQuizStatus('');
  quiz.hidden = true;
  generateQuiz.disabled = false;
  setPending(false);
}

async function requestQuiz() {
  if (generateQuiz.disabled) return;
  if (!model.value || chatHistory.length === 0) {
    showQuizStatus('Select a model and complete a chat exchange first.', true);
    return;
  }

  const requestVersion = conversationVersion;
  const body = JSON.stringify({ model: model.value, messages: chatHistory });
  generateQuiz.disabled = true;
  quiz.hidden = true;
  showQuizStatus('Generating a quiz…');

  try {
    const response = await fetch('/quiz', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body,
    });
    const data = await response.json().catch(() => null);
    if (requestVersion !== conversationVersion) return;
    if (!response.ok) {
      showQuizStatus(
        typeof data?.detail === 'string' ? data.detail : 'Could not generate a quiz. Please try again.',
        true,
      );
      return;
    }
    if (!Array.isArray(data?.questions) || data.questions.length !== 5) {
      showQuizStatus('Received an invalid quiz. Please try again.', true);
      return;
    }
    quizHeading.textContent = `Quiz ready (${data.questions.length} questions)`;
    quiz.hidden = false;
    showQuizStatus('Quiz generated.');
  } catch {
    if (requestVersion === conversationVersion) {
      showQuizStatus('Could not generate a quiz. Please try again.', true);
    }
  } finally {
    if (requestVersion === conversationVersion) generateQuiz.disabled = false;
  }
}

async function loadModels() {
  try {
    const response = await fetch('/models');
    if (!response.ok) throw new Error('Could not load models.');
    const data = await response.json();
    if (!Array.isArray(data.models) || !data.models.every(name => typeof name === 'string')) {
      throw new Error('Could not load models.');
    }
    if (data.models.length === 0) {
      showStatus('No models available in Ollama.', true);
      return;
    }
    for (const name of data.models) {
      const option = document.createElement('option');
      option.value = name;
      option.textContent = name;
      model.append(option);
    }
  } catch (error) {
    showStatus('Could not load models. Check that Ollama is running and reload the page.', true);
  }
}

function showMessage(role, content) {
  const line = document.createElement('div');
  line.classList.add('message-row', `message-row--${role}`);

  const speaker = document.createElement('p');
  speaker.className = 'message-speaker';
  speaker.textContent = role === 'user' ? 'You' : 'Model';

  const body = document.createElement('p');
  body.className = 'message-content';
  body.textContent = content;

  line.append(speaker, body);
  messages.append(line);
  return line;
}

async function sendMessage() {
  if (pending) return;
  const content = message.value.trim();
  if (!model.value || !content) {
    showStatus('Select a model and enter a message.', true);
    return;
  }

  const userMessage = { role: 'user', content };
  const requestVersion = conversationVersion;
  setPending(true);
  showStatus('Waiting for a reply...');
  const userLine = showMessage(userMessage.role, content);
  try {
    const response = await fetch('/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ model: model.value, messages: [...chatHistory, userMessage] }),
    });
    if (!response.ok) {
      const data = await response.json().catch(() => ({}));
      throw new Error(typeof data.detail === 'string' ? data.detail : 'Could not get a reply. Please try again.');
    }
    const data = await response.json();
    if (requestVersion !== conversationVersion) return;
    if (typeof data.reply !== 'string') throw new Error('Invalid reply.');
    chatHistory.push(userMessage, { role: 'assistant', content: data.reply });
    showMessage('assistant', data.reply);
    message.value = '';
    showStatus('');
  } catch (error) {
    if (requestVersion !== conversationVersion) return;
    userLine.remove();
    showStatus(error.message || 'Could not get a reply. Please try again.', true);
  } finally {
    if (requestVersion === conversationVersion) setPending(false);
  }
}

send.addEventListener('click', sendMessage);
newChat.addEventListener('click', resetChat);
generateQuiz.addEventListener('click', requestQuiz);
message.addEventListener('keydown', event => {
  if (event.key === 'Enter' && !event.shiftKey && !event.isComposing) {
    event.preventDefault();
    sendMessage();
  }
});

loadModels();
