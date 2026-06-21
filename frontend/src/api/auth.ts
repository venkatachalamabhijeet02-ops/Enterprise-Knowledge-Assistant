import { apiClient } from "./client";

export interface UserResponse {
  id: string;
  email: string;
  full_name: string | null;
  is_active: boolean;
  created_at: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
}

export interface RegisterRequest {
  email: string;
  password: string;
  full_name?: string;
}

export interface LoginRequest {
  email: string;
  password: string;
}

const TOKEN_KEY = "access_token";

export function getStoredToken(): string | null {
  return localStorage.getItem(TOKEN_KEY);
}

export function setStoredToken(token: string): void {
  localStorage.setItem(TOKEN_KEY, token);
}

export function clearStoredToken(): void {
  localStorage.removeItem(TOKEN_KEY);
}

export async function register(data: RegisterRequest): Promise<UserResponse> {
  const { data: user } = await apiClient.post<UserResponse>(
    "/api/v1/auth/register",
    data
  );
  return user;
}

export async function login(data: LoginRequest): Promise<TokenResponse> {
  const { data: token } = await apiClient.post<TokenResponse>(
    "/api/v1/auth/login",
    data
  );
  return token;
}

export async function fetchCurrentUser(): Promise<UserResponse> {
  const { data } = await apiClient.get<UserResponse>("/api/v1/auth/me");
  return data;
}
