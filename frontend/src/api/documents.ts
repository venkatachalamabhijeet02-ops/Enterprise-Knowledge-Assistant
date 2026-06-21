import { apiClient } from "./client";



export interface DocumentResponse {

  id: string;

  user_id: string;

  original_filename: string;

  file_size: number;

  content_type: string;

  index_status: "pending" | "processing" | "indexed" | "failed";

  chunk_count: number;

  index_error?: string | null;

  created_at: string;

}



export interface DocumentSearchHit {

  document_id: string;

  original_filename: string;

  chunk_index: number;

  text: string;

  score: number;

}



export async function listDocuments(): Promise<DocumentResponse[]> {

  const { data } = await apiClient.get<DocumentResponse[]>("/api/v1/documents");

  return data;

}



export async function uploadDocument(file: File): Promise<DocumentResponse> {

  const formData = new FormData();

  formData.append("file", file);



  const { data } = await apiClient.post<DocumentResponse>(

    "/api/v1/documents",

    formData

  );

  return data;

}



export async function deleteDocument(documentId: string): Promise<void> {

  await apiClient.delete(`/api/v1/documents/${documentId}`);

}




export async function reindexDocument(documentId: string): Promise<DocumentResponse> {

  const { data } = await apiClient.post<DocumentResponse>(

    `/api/v1/documents/${documentId}/reindex`

  );

  return data;

}



export async function searchDocuments(

  query: string,

  topK = 5

): Promise<DocumentSearchHit[]> {

  const { data } = await apiClient.post<DocumentSearchHit[]>("/api/v1/documents/search", {

    query,

    top_k: topK,

  });

  return data;

}



/** Human-readable file size for the UI */

export function formatFileSize(bytes: number): string {

  if (bytes < 1024) return `${bytes} B`;

  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;

  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;

}



export function formatIndexStatus(status: DocumentResponse["index_status"]): string {

  switch (status) {

    case "pending":

      return "Queued";

    case "processing":

      return "Indexing…";

    case "indexed":

      return "Indexed";

    case "failed":

      return "Failed";

    default:

      return status;

  }

}


