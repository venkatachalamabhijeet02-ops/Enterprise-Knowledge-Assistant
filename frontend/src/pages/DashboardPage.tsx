import { FormEvent, useEffect, useMemo, useState } from "react";

import { getErrorMessage } from "../api/client";

import {

  deleteDocument,

  DocumentResponse,

  DocumentSearchHit,

  formatFileSize,

  formatIndexStatus,

  listDocuments,

  reindexDocument,

  searchDocuments,

  uploadDocument,

} from "../api/documents";

import { useAuthState } from "../context/AuthContext";



export default function DashboardPage() {

  const { user } = useAuthState();

  const [documents, setDocuments] = useState<DocumentResponse[]>([]);

  const [loading, setLoading] = useState(true);

  const [uploading, setUploading] = useState(false);

  const [error, setError] = useState<string | null>(null);

  const [selectedFile, setSelectedFile] = useState<File | null>(null);

  const [reindexingId, setReindexingId] = useState<string | null>(null);

  const [searchQuery, setSearchQuery] = useState("");

  const [searching, setSearching] = useState(false);

  const [searchResults, setSearchResults] = useState<DocumentSearchHit[]>([]);



  async function loadDocuments(silent = false) {

    if (!silent) {

      setLoading(true);

    }

    setError(null);

    try {

      const docs = await listDocuments();

      setDocuments(docs);

    } catch (err) {

      setError(getErrorMessage(err));

    } finally {

      if (!silent) {

        setLoading(false);

      }

    }

  }



  useEffect(() => {

    loadDocuments();

  }, []);



  // Poll while any document is still being indexed
  const needsPolling = useMemo(
    () =>
      documents.some(
        (doc) => doc.index_status === "pending" || doc.index_status === "processing"
      ),
    [documents]
  );

  useEffect(() => {
    if (!needsPolling) return;

    const timer = window.setInterval(() => {
      loadDocuments(true);
    }, 3000);

    return () => window.clearInterval(timer);
  }, [needsPolling]);



  async function handleUpload(e: FormEvent) {

    e.preventDefault();

    if (!selectedFile) {

      setError("Please choose a PDF file.");

      return;

    }



    setUploading(true);

    setError(null);

    try {

      await uploadDocument(selectedFile);

      setSelectedFile(null);

      const input = document.getElementById("pdf-file") as HTMLInputElement | null;

      if (input) input.value = "";

      await loadDocuments(true);

    } catch (err) {

      setError(getErrorMessage(err));

    } finally {

      setUploading(false);

    }

  }



  async function handleDelete(documentId: string) {

    if (!window.confirm("Delete this document?")) return;

    setError(null);

    try {

      await deleteDocument(documentId);

      setDocuments((prev) => prev.filter((d) => d.id !== documentId));

    } catch (err) {

      setError(getErrorMessage(err));

    }

  }



  async function handleReindex(documentId: string) {

    setReindexingId(documentId);

    setError(null);

    try {

      const updated = await reindexDocument(documentId);

      setDocuments((prev) => prev.map((d) => (d.id === documentId ? updated : d)));

    } catch (err) {

      setError(getErrorMessage(err));

    } finally {

      setReindexingId(null);

    }

  }



  async function handleSearch(e: FormEvent) {

    e.preventDefault();

    if (!searchQuery.trim()) return;



    setSearching(true);

    setError(null);

    try {

      const hits = await searchDocuments(searchQuery.trim());

      setSearchResults(hits);

    } catch (err) {

      setSearchResults([]);

      setError(getErrorMessage(err));

    } finally {

      setSearching(false);

    }

  }



  return (

    <div className="card">

      <h1>Dashboard</h1>

      <p>

        Welcome{user?.full_name ? `, ${user.full_name}` : ""} (

        <strong>{user?.email}</strong>).

      </p>



      <h2>Upload PDF</h2>

      <form onSubmit={handleUpload} className="upload-form">

        <div className="form-group">

          <label htmlFor="pdf-file">Company document (PDF only)</label>

          <input

            id="pdf-file"

            type="file"

            accept=".pdf,application/pdf"

            onChange={(e) => setSelectedFile(e.target.files?.[0] ?? null)}

          />

        </div>

        <button type="submit" className="primary" disabled={uploading || !selectedFile}>

          {uploading ? "Uploading…" : "Upload"}

        </button>

      </form>



      <h2>Your documents</h2>

      {loading && <p>Loading documents…</p>}

      {!loading && documents.length === 0 && (

        <p className="phase-note">No documents yet. Upload a PDF to get started.</p>

      )}

      {!loading && documents.length > 0 && (

        <ul className="document-list">

          {documents.map((doc) => (

            <li key={doc.id} className="document-item">

              <div>

                <strong>{doc.original_filename}</strong>

                <span className="document-meta">

                  {formatFileSize(doc.file_size)} ·{" "}

                  {new Date(doc.created_at).toLocaleString()}

                </span>

                <span className={`index-badge index-${doc.index_status}`}>

                  {formatIndexStatus(doc.index_status)}

                  {doc.index_status === "indexed" && doc.chunk_count > 0 && (

                    <> · {doc.chunk_count} chunks</>

                  )}

                </span>

                {doc.index_status === "failed" && doc.index_error && (

                  <span className="index-error">{doc.index_error}</span>

                )}

              </div>

              <div className="document-actions">

                {doc.index_status === "failed" && (

                  <button

                    type="button"

                    className="btn-secondary"

                    disabled={reindexingId === doc.id}

                    onClick={() => handleReindex(doc.id)}

                  >

                    {reindexingId === doc.id ? "Reindexing…" : "Reindex"}

                  </button>

                )}

                <button

                  type="button"

                  className="btn-danger"

                  onClick={() => handleDelete(doc.id)}

                >

                  Delete

                </button>

              </div>

            </li>

          ))}

        </ul>

      )}



      <h2>Search your documents</h2>

      <p className="search-hint">

        Phase 4 semantic search — finds relevant PDF chunks by meaning, not just keywords.

      </p>

      <form onSubmit={handleSearch} className="search-form">

        <div className="form-group">

          <label htmlFor="search-query">Ask or search</label>

          <input

            id="search-query"

            type="text"

            value={searchQuery}

            placeholder="e.g. What is our refund policy?"

            onChange={(e) => setSearchQuery(e.target.value)}

          />

        </div>

        <button type="submit" className="primary" disabled={searching || !searchQuery.trim()}>

          {searching ? "Searching…" : "Search"}

        </button>

      </form>



      {searchResults.length > 0 && (

        <ul className="search-results">

          {searchResults.map((hit, index) => (

            <li key={`${hit.document_id}-${hit.chunk_index}-${index}`} className="search-hit">

              <div className="search-hit-header">

                <strong>{hit.original_filename}</strong>

                <span>chunk {hit.chunk_index + 1} · score {(hit.score * 100).toFixed(0)}%</span>

              </div>

              <p>{hit.text}</p>

            </li>

          ))}

        </ul>

      )}



      {error && <p className="form-error">{error}</p>}



      <p className="phase-note">

        Go to <strong>Chat</strong> to ask questions about your indexed PDFs with source citations.

      </p>

    </div>

  );

}


