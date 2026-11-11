import { create } from "zustand";

export interface AuthUser {
  id: string;
  fullName: string;
  email: string;
  role: "host" | "admin";
}

const KEY = "snapbooth-auth";

function load(): { token: string; user: AuthUser } | null {
  try {
    const raw = localStorage.getItem(KEY) ?? sessionStorage.getItem(KEY);
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}

interface AuthState {
  token: string | null;
  user: AuthUser | null;
  /** remember = true lưu localStorage (giữ sau khi đóng trình duyệt), false lưu sessionStorage */
  setAuth: (token: string, user: AuthUser, remember: boolean) => void;
  logout: () => void;
}

const clearStorage = () => {
  try { localStorage.removeItem(KEY); sessionStorage.removeItem(KEY); } catch { /* storage bị chặn */ }
};

export const useAuthStore = create<AuthState>((set) => ({
  token: load()?.token ?? null,
  user: load()?.user ?? null,
  setAuth: (token, user, remember) => {
    clearStorage();
    try { (remember ? localStorage : sessionStorage).setItem(KEY, JSON.stringify({ token, user })); } catch { /* bỏ qua */ }
    set({ token, user });
  },
  logout: () => {
    clearStorage();
    set({ token: null, user: null });
  },
}));
