const BASE_URL = "http://localhost:8000/api";

async function request(path, options = {}) {
  const res = await fetch(`${BASE_URL}${path}`, options);
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(body.detail || `Request failed: ${res.status}`);
  }
  return res.json();
}

export function getRoles() {
  return request("/roles");
}

export function uploadResume(role, file) {
  const form = new FormData();
  form.append("role", role);
  form.append("file", file);
  return request("/resume/upload", { method: "POST", body: form });
}

export function startInterview(sessionId) {
  return request("/interview/start", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ session_id: sessionId }),
  });
}

export function submitAnswer(sessionId, questionId, answerText) {
  return request("/interview/answer", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ session_id: sessionId, question_id: questionId, answer_text: answerText }),
  });
}

export function getSummary(sessionId) {
  return request(`/interview/${sessionId}/summary`);
}
