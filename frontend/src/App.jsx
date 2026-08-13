import { useState } from "react";
import UploadScreen from "./components/UploadScreen.jsx";
import InterviewScreen from "./components/InterviewScreen.jsx";
import SummaryScreen from "./components/SummaryScreen.jsx";

// Stages: upload -> interview -> summary
export default function App() {
  const [stage, setStage] = useState("upload");
  const [session, setSession] = useState(null); // { sessionId, role, extracted... }

  function handleUploaded(uploadResult) {
    setSession(uploadResult);
    setStage("interview");
  }

  function handleInterviewComplete() {
    setStage("summary");
  }

  function handleRestart() {
    setSession(null);
    setStage("upload");
  }

  return (
    <div>
      <h1>AI Candidate Screener</h1>
      <p className="subtitle">Resume-aware, role-specific technical interviews, grounded in a retrieval-augmented knowledge base.</p>

      {stage === "upload" && <UploadScreen onUploaded={handleUploaded} />}
      {stage === "interview" && session && (
        <InterviewScreen session={session} onComplete={handleInterviewComplete} />
      )}
      {stage === "summary" && session && (
        <SummaryScreen sessionId={session.session_id} onRestart={handleRestart} />
      )}
    </div>
  );
}
