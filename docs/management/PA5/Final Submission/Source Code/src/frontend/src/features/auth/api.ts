import axios from "axios";
import { api } from "@/lib/api";
import type { AuthUser } from "@/stores/authStore";
import type { ForgotValues, LoginValues, RegisterValues } from "./schemas";

function authPath(endpoint: string) {
  const versioned = api.defaults.baseURL?.replace(/\/$/, "").endsWith("/v1");
  return versioned ? `/auth${endpoint}` : `/v1/auth${endpoint}`;
}

/** POST /api/v1/auth/register */
export async function registerHost({ fullName, email, password, termsAccepted }: RegisterValues) {
  const { data } = await api.post(authPath("/register"), {
    full_name: fullName,
    email,
    password,
    terms_accepted: termsAccepted,
  });
  return data;
}

/** Authenticate against the versioned API and unwrap its success envelope. */
export async function loginHost({ email, password, remember }: LoginValues): Promise<{ token: string; refreshToken?: string; user: AuthUser }> {
  try {
    const { data: { data } } = await api.post<{
      data: { access_token: string; refresh_token?: string; user: { id: string; full_name: string; email: string; role: AuthUser["role"] } };
    }>(authPath("/login"), { email, password, remember_me: remember });
    const u = data.user;
    return { token: data.access_token, refreshToken: data.refresh_token, user: { id: u.id, fullName: u.full_name, email: u.email, role: u.role } };
  } catch (e) {
    if (axios.isAxiosError(e) && e.response?.status === 401) throw new Error("Email hoặc mật khẩu chưa đúng.");
    throw e;
  }
}

/** POST /api/v1/auth/google — Verify a Google OAuth 2.0 ID token and issue SnapBooth JWTs. */
export async function loginWithGoogle(idToken: string, remember = true): Promise<{ token: string; refreshToken?: string; user: AuthUser }> {
  const { data: { data } } = await api.post<{
    data: { access_token: string; refresh_token?: string; user: { id: string; full_name: string; email: string; role: AuthUser["role"] } };
  }>(authPath("/google"), { id_token: idToken, remember_me: remember });
  const u = data.user;
  return { token: data.access_token, refreshToken: data.refresh_token, user: { id: u.id, fullName: u.full_name, email: u.email, role: u.role } };
}

/** POST /api/v1/auth/forgot-password */
export async function requestPasswordReset({ email }: ForgotValues) {
  const { data } = await api.post<{ data?: { dev_reset_token?: string } }>(
    authPath("/forgot-password"),
    { email },
  );
  return data.data?.dev_reset_token;
}

export function getErrorMessage(e: unknown) {
  if (axios.isAxiosError(e)) {
    if (!e.response) return "Không kết nối được máy chủ. Thử lại sau nhé.";
    const msg = e.response.data?.message ?? e.response.data?.detail;
    if (typeof msg === "string" && msg.trim()) return msg;
  } else if (e instanceof Error) {
    return e.message;
  }
  return "Có lỗi xảy ra. Thử lại sau nhé.";
}
