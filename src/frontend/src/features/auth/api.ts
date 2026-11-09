import axios from "axios";
import { api } from "@/lib/api";
import type { AuthUser } from "@/stores/authStore";
import type { ForgotValues, LoginValues, RegisterValues } from "./schemas";

// Các endpoint dưới đây là giả định — chỉnh lại cho khớp với backend (Tùng/Quyền).

/** POST /api/auth/register */
export async function registerHost({ fullName, email, password }: RegisterValues) {
  const { data } = await api.post("/auth/register", { full_name: fullName, email, password });
  return data;
}

/** POST /api/auth/login → { access_token, user: { id, full_name, email, role } } */
export async function loginHost({ email, password }: LoginValues): Promise<{ token: string; user: AuthUser }> {
  try {
    const { data } = await api.post("/auth/login", { email, password });
    const u = data.user;
    return { token: data.access_token, user: { id: String(u.id), fullName: u.full_name, email: u.email, role: u.role } };
  } catch (e) {
    if (axios.isAxiosError(e) && e.response?.status === 401) throw new Error("Email hoặc mật khẩu chưa đúng.");
    throw e;
  }
}

/** POST /api/auth/forgot-password */
export async function requestPasswordReset({ email }: ForgotValues) {
  await api.post("/auth/forgot-password", { email });
}

export function getErrorMessage(e: unknown) {
  if (axios.isAxiosError(e)) {
    if (!e.response) return "Không kết nối được máy chủ. Thử lại sau nhé.";
    const detail = e.response.data?.detail;
    if (typeof detail === "string") return detail;
  } else if (e instanceof Error) {
    return e.message;
  }
  return "Có lỗi xảy ra. Thử lại sau nhé.";
}
