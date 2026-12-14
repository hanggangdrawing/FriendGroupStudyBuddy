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
  if (!res.ok) throw new Error(data.detail || "Request failed");
  return data;
}

export const register = (payload) => request("/auth/register", { method: "POST", body: payload });
export const login = (payload) => request("/auth/login", { method: "POST", body: payload });
export const me = (token) => request("/auth/me", { token });

export const questions = (category, limit = 10) =>
  request(`/study/questions?category=${encodeURIComponent(category)}&limit=${limit}`);

export const saveAttempts = (answers, token) =>
  request("/study/attempts", { method: "POST", body: { answers }, token });

export const progress = (token) => request("/study/progress", { token });

export const aiCards = (text, count, token) =>
  request("/study/ai/cards", { method: "POST", body: { text, count }, token });

export const aiAsk = (question, context, token) =>
  request("/study/ai/ask", { method: "POST", body: { question, context }, token });
