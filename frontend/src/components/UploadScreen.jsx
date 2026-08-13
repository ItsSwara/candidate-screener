import { useEffect, useState } from "react";
import { getRoles, uploadResume } from "../api.js";

export default function UploadScreen({ onUploaded }) {
  const [roles, setRoles] = useState([]);
  const [role, setRole] = useState("");
  const [file, setFile] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    getRoles()
      .then((data) => {
        setRoles(data);
        if (data.length) setRole(data[0].key);
      })
      .catch((e) => setError(e.message));
  }, []);

  async function handleSubmit(e) {
    e.preventDefault();
    if (!file || !role) return;
    setLoading(true);
    setError("");
    try {
      const result = await uploadResume(role, file);
      onUploaded(result);
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <form className="card" onSubmit={handleSubmit}>
      <div className="field">
        <label htmlFor="role">Target role</label>
        <select id="role" value={role} onChange={(e) => setRole(e.target.value)} disabled={loading}>
          {roles.map((r) => (
            <option key={r.key} value={r.key}>
              {r.label}
            </option>
          ))}
        </select>
      </div>

      <div className="field">
        <label htmlFor="resume">Resume (PDF or .txt)</label>
        <input
          id="resume"
          type="file"
          accept=".pdf,.txt"
          onChange={(e) => setFile(e.target.files[0] || null)}
          disabled={loading}
        />
      </div>

      <button type="submit" disabled={loading || !file || !role}>
        {loading ? "Analyzing resume..." : "Start interview"}
      </button>
      {loading && (
        <p className="loading-note">
          <span className="spinner" />
          Parsing resume and extracting skills with the local model — this can take up to a minute.
        </p>
      )}
      {error && <p className="error">{error}</p>}
    </form>
  );
}
