import { useEffect, useRef, useState } from "react";
import { startInterview, submitAnswer } from "../api.js";

const TOTAL_QUESTIONS = 5;

export default function InterviewScreen({ session, onComplete }) {
  const [question, setQuestion] = useState(null);
  const [answer, setAnswer] = useState("");
  const [feedback, setFeedback] = useState(null);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");
  const startedRef = useRef(false);

  useEffect(() => {
    // Guard against React StrictMode's dev-only double-invoke of effects, which
    // would otherwise fire two concurrent POST /interview/start calls and create
    // two first questions for the same session.
    if (startedRef.current) return;
    startedRef.current = true;

    startInterview(session.session_id)
      .then(setQuestion)
      .catch((e) => setError(e.message))
      .finally(() => setLoading(false));
  }, [session.session_id]);

  async function handleSubmit(e) {
    e.preventDefault();
    if (!answer.trim() || !question) return;
    setSubmitting(true);
    setError("");
    try {
      const result = await submitAnswer(session.session_id, question.question_id, answer);
      setFeedback(result.feedback);
      if (result.next_question) {
        // Show feedback briefly attached to the answered question, then move on.
        setTimeout(() => {
          setQuestion(result.next_question);
          setAnswer("");
          setFeedback(null);
        }, 3500);
      } else {
        setTimeout(() => onComplete(), 3500);
      }
    } catch (e) {
      setError(e.message);
    } finally {
      setSubmitting(false);
    }
  }

  if (loading) {
    return (
      <div className="card">
        <p className="loading-note">
          <span className="spinner" />
          Retrieving relevant context and generating your first question...
        </p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="card">
        <p className="error">{error}</p>
      </div>
    );
  }

  if (!question) return null;

  return (
    <div>
      <div className="progress">
        {Array.from({ length: TOTAL_QUESTIONS }).map((_, i) => (
          <div
            key={i}
            className={
              "progress-dot " + (i < question.order_index ? "done" : i === question.order_index ? "active" : "")
            }
          />
        ))}
      </div>

      <div className="card">
        <div className="topic-label">
          Question {question.order_index + 1} of {TOTAL_QUESTIONS} &middot; {question.topic}
        </div>
        <div className="question-text">{question.question_text}</div>

        <form onSubmit={handleSubmit}>
          <div className="field">
            <textarea
              value={answer}
              onChange={(e) => setAnswer(e.target.value)}
              placeholder="Type your answer..."
              disabled={submitting || feedback}
            />
          </div>
          <button type="submit" disabled={submitting || !answer.trim() || feedback}>
            {submitting ? "Evaluating..." : "Submit answer"}
          </button>
          {submitting && (
            <p className="loading-note">
              <span className="spinner" />
              Generating feedback and the next question — this can take up to a minute.
            </p>
          )}
        </form>

        {feedback && <div className="feedback-box">{feedback}</div>}
        {error && <p className="error">{error}</p>}
      </div>
    </div>
  );
}
