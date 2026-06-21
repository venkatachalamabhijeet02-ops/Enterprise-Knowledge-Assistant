import { useEffect, useState } from "react";
import { fetchDbHealth, fetchHealth } from "../api/health";
import { getErrorMessage } from "../api/client";

export default function HomePage() {
  const [apiStatus, setApiStatus] = useState<string>("Checking…");
  const [dbStatus, setDbStatus] = useState<string>("Checking…");

  useEffect(() => {
    fetchHealth()
      .then((r) => setApiStatus(`OK — ${r.service}`))
      .catch((e) => setApiStatus(`Error: ${getErrorMessage(e)}`));

    fetchDbHealth()
      .then((r) => setDbStatus(`OK — ${r.database}`))
      .catch((e) => setDbStatus(`Error: ${getErrorMessage(e)}`));
  }, []);

  const apiOk = apiStatus.startsWith("OK");
  const dbOk = dbStatus.startsWith("OK");

  return (
    <div className="card">
      <h1>Welcome</h1>
      <p>
        Phase 1 foundation: React UI, FastAPI backend, and PostgreSQL. Auth and
        RAG arrive in later phases.
      </p>
      <h2>System status</h2>
      <p>
        API:{" "}
        <span className={apiOk ? "status-ok" : "status-error"}>{apiStatus}</span>
      </p>
      <p>
        Database:{" "}
        <span className={dbOk ? "status-ok" : "status-error"}>{dbStatus}</span>
      </p>
      {!dbOk && (
        <div className="phase-note">
          <strong>PostgreSQL is not reachable.</strong> The API is fine; the database
          server on <code>localhost:5432</code> is not running.
          <ol style={{ margin: "0.75rem 0 0", paddingLeft: "1.25rem" }}>
            <li>
              Start <strong>Docker Desktop</strong> and wait until it is fully running.
            </li>
            <li>
              From the project root, run:{" "}
              <code>.\scripts\start-database.ps1</code>
            </li>
            <li>
              Or manually: <code>docker compose up -d</code> then{" "}
              <code>cd backend; .\venv\Scripts\alembic upgrade head</code>
            </li>
            <li>Refresh this page.</li>
          </ol>
        </div>
      )}
    </div>
  );
}
