const BASE_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";

async function request(path, { method = "GET", body, token } = {}) {
  const res = await fetch(`${BASE_URL}${path}`, {
    method,
    headers: {
      ...(body ? { "Content-Type": "application/json" } : {}),
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
    },
    body: body ? JSON.stringify(body) : undefined,
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    const detail = Array.isArray(data.detail)
      ? data.detail.map((item) => item.msg).join(", ")
      : data.detail;
    throw new Error(detail || "Request failed");
  }
  return data;
}

export const register = (payload) => request("/auth/register", { method: "POST", body: payload });
export const login = (payload) => request("/auth/login", { method: "POST", body: payload });
export const me = (token) => request("/auth/me", { token });

export const questions = (category, limit = 10) =>
  request(`/study/questions?category=${encodeURIComponent(category)}&limit=${limit}`);

// Graded on the server. With a token the answer is also saved to progress.
export const answerQuestion = (questionId, choiceIndex, token) =>
  request("/study/answer", {
    method: "POST",
    body: { question_id: questionId, choice_index: choiceIndex },
    token,
  });

export const progress = (token) => request("/study/progress", { token });

export const aiCards = (text, count, token) =>
  request("/study/ai/cards", { method: "POST", body: { text, count }, token });

export const aiAsk = (question, context, token) =>
  request("/study/ai/ask", { method: "POST", body: { question, context }, token });

export const polls = (token) => request("/polls", { token });

export const createPoll = ({ question, options }, token) =>
  request("/polls", { method: "POST", body: { question, options }, token });

export const votePoll = (pollId, optionId, token) =>
  request(`/polls/${pollId}/vote`, { method: "POST", body: { option_id: optionId }, token });

export const posts = (token) => request("/posts", { token });

export const createPost = ({ title, body }, token) =>
  request("/posts", { method: "POST", body: { title, body }, token });

export const reactPost = (postId, emoji, token) =>
  request(`/posts/${postId}/react`, { method: "POST", body: { emoji }, token });

export const chatMessages = (token) => request("/chat/messages", { token });

export const sendChatMessage = (text, token) =>
  request("/chat/messages", { method: "POST", body: { text }, token });

export const notes = (token) => request("/notes", { token });

export const createNote = ({ title, body, pinned }, token) =>
  request("/notes", { method: "POST", body: { title, body, pinned }, token });

export const updateNote = (noteId, payload, token) =>
  request(`/notes/${noteId}`, { method: "PATCH", body: payload, token });

export const tasks = (token) => request("/tasks", { token });

export const createTask = ({ title, status, assignee }, token) =>
  request("/tasks", { method: "POST", body: { title, status, assignee }, token });

export const updateTask = (taskId, payload, token) =>
  request(`/tasks/${taskId}`, { method: "PATCH", body: payload, token });

export const decks = (token) => request("/decks", { token });

export const deck = (deckId, token) => request(`/decks/${deckId}`, { token });

export const createDeck = ({ title, subtitle, color, cards }, token) =>
  request("/decks", { method: "POST", body: { title, subtitle, color, cards }, token });

export const addCard = (deckId, { question, answer }, token) =>
  request(`/decks/${deckId}/cards`, { method: "POST", body: { question, answer }, token });

export const setCardProgress = (deckId, cardId, known, token) =>
  request(`/decks/${deckId}/cards/${cardId}/progress`, { method: "PUT", body: { known }, token });

// Clears only your known/unknown marks on this deck.
export const resetDeckProgress = (deckId, token) =>
  request(`/decks/${deckId}/progress`, { method: "DELETE", token });