import { useEffect, useState } from "react";
import { getSummary } from "../api.js";

export default function SummaryScreen({ sessionId, onRestart }) {
  const [summary, setSummary] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    getSummary(sessionId)
      .then(setSummary)
      .catch((e) => setError(e.message));
  }, [sessionId]);

  if (error) {
    return (
      <div className="card">
        <p className="error">{error}</p>
      </div>
    );
  }

  if (!summary) {
    return (
      <div className="card">
        <p className="loading-note">
          <span className="spinner" />
          Generating final assessment...
        </p>
      </div>
    );
  }

  return (
    <div>
      <div className="card">
        <div className="topic-label">Session complete</div>
        <p style={{ margin: "0 0 12px" }}>
          <strong>{summary.resume_filename}</strong> &middot; interviewed for a role
        </p>
        <div>
          {summary.extracted_skills.map((s) => (
            <span className="tag" key={s}>
              {s}
            </span>
          ))}
          {summary.extracted_technologies.map((s) => (
            <span className="tag" key={s}>
              {s}
            </span>
          ))}
          {summary.extracted_domains.map((s) => (
            <span className="tag" key={s}>
              {s}
            </span>
          ))}
        </div>
        <div className="feedback-box" style={{ marginTop: 18 }}>
          {summary.overall_insight}
        </div>
      </div>

      <div className="card">
        <div className="topic-label">Transcript</div>
        {summary.qa.map((qa) => (
          <div className="qa-block" key={qa.order_index}>
            <div className="qa-question">
              Q{qa.order_index + 1} ({qa.topic}): {qa.question_text}
            </div>
            <div className="qa-answer">{qa.answer_text}</div>
            {qa.answer_feedback && <div className="feedback-box">{qa.answer_feedback}</div>}
          </div>
        ))}
      </div>

      <button className="secondary" onClick={onRestart}>
        Start a new interview
      </button>
    </div>
  );
}
