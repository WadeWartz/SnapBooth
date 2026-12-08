import { create } from "zustand";

export interface AuthUser {
  id: string;
  fullName: string;
  email: string;
  role: "host" | "admin";
}

const KEY = "snapbooth-auth";

interface StoredAuth {
  token: string;
  refreshToken?: string | null;
  user: AuthUser;
  remember?: boolean;
}

function load(): StoredAuth | null {
  try {
    const fromLocal = localStorage.getItem(KEY);
    if (fromLocal) {
      const parsed = JSON.parse(fromLocal) as StoredAuth;
      return { ...parsed, remember: true };
    }
    const fromSession = sessionStorage.getItem(KEY);
    if (fromSession) {
      const parsed = JSON.parse(fromSession) as StoredAuth;
      return { ...parsed, remember: false };
    }
    return null;
  } catch {
    return null;
  }
}

interface AuthState {
  token: string | null;
  refreshToken: string | null;
  user: AuthUser | null;
  remember: boolean;
  /** remember = true lưu localStorage (giữ sau khi đóng trình duyệt), false lưu sessionStorage */
  setAuth: (token: string, user: AuthUser, remember: boolean, refreshToken?: string | null) => void;
  setAccessToken: (token: string) => void;
  logout: () => void;
}

const clearStorage = () => {
  try { localStorage.removeItem(KEY); sessionStorage.removeItem(KEY); } catch { /* storage bị chặn */ }
};

const persist = (data: StoredAuth) => {
  clearStorage();
  try {
    (data.remember ? localStorage : sessionStorage).setItem(KEY, JSON.stringify(data));
  } catch { /* bỏ qua */ }
};

const initial = load();

export const useAuthStore = create<AuthState>((set, get) => ({
  token: initial?.token ?? null,
  refreshToken: initial?.refreshToken ?? null,
  user: initial?.user ?? null,
  remember: initial?.remember ?? true,
  setAuth: (token, user, remember, refreshToken = null) => {
    persist({ token, refreshToken, user, remember });
    set({ token, refreshToken, user, remember });
  },
  setAccessToken: (token) => {
    const { refreshToken, user, remember } = get();
    if (user) {
      persist({ token, refreshToken, user, remember });
    }
    set({ token });
  },
  logout: () => {
    clearStorage();
    set({ token: null, refreshToken: null, user: null });
  },
}));
