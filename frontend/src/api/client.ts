/**
 * Shared Axios instance for all API calls.
 * Base URL comes from Vite env (like Angular environment.ts).
 */
import axios, { AxiosError } from "axios";

const baseURL =
  import.meta.env.VITE_API_BASE_URL?.replace(/\/$/, "") ||
  "http://localhost:8000";

export const apiClient = axios.create({
  baseURL,
  headers: { "Content-Type": "application/json" },
});

// Attach JWT from localStorage on each request (Phase 2)
apiClient.interceptors.request.use((config) => {
  const token = localStorage.getItem("access_token");
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  // Let the browser set multipart boundary for file uploads (Phase 3)
  if (config.data instanceof FormData) {
    delete config.headers["Content-Type"];
  }
  return config;
});

// On 401, clear stale token so the user can log in again
apiClient.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response?.status === 401) {
      localStorage.removeItem("access_token");
    }
    return Promise.reject(error);
  }
);

/** Turn Axios errors into a short message for the UI */
export function getErrorMessage(error: unknown): string {
  if (axios.isAxiosError(error)) {
    const ax = error as AxiosError<{ detail?: string }>;
    if (ax.response?.data?.detail) {
      return typeof ax.response.data.detail === "string"
        ? ax.response.data.detail
        : "Request failed";
    }
    if (ax.code === "ERR_NETWORK") {
      return "Cannot reach the API. Is the backend running on port 8000?";
    }
    return ax.message;
  }
  return error instanceof Error ? error.message : "Unknown error";
}
