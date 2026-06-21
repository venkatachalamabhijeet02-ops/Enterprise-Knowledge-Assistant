import { apiClient } from "./client";

export interface HealthResponse {
  status: string;
  service: string;
}

export interface DbHealthResponse {
  status: string;
  database: string;
}

export async function fetchHealth(): Promise<HealthResponse> {
  const { data } = await apiClient.get<HealthResponse>("/api/v1/health");
  return data;
}

export async function fetchDbHealth(): Promise<DbHealthResponse> {
  const { data } = await apiClient.get<DbHealthResponse>("/api/v1/health/db");
  return data;
}
