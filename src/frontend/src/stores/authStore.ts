import { create } from "zustand";

export interface AuthUser {
  id: string;
  fullName: string;
  email: string;
  role: "host" | "admin";
}

const KEY = "snapbooth-auth";

interface StoredAuth { token: string; user: AuthUser; refreshToken?: string }

function load(): StoredAuth | null {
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
  refreshToken?: string;
  sessionVersion: number;
  expired: boolean;
  setAuth: (token: string, user: AuthUser, remember: boolean, refreshToken?: string) => void;
  updateUser: (user: AuthUser) => void;
  renew: (token: string) => void;
  logout: (expired?: boolean) => void;
}

const clearStorage = () => {
  try { localStorage.removeItem(KEY); sessionStorage.removeItem(KEY); } catch { /* storage bị chặn */ }
};

export const useAuthStore = create<AuthState>((set) => ({
  token: load()?.token ?? null,
  user: load()?.user ?? null,
  refreshToken: load()?.refreshToken,
  sessionVersion: 0,
  expired: false,
  setAuth: (token, user, remember, refreshToken) => {
    clearStorage();
    try { (remember ? localStorage : sessionStorage).setItem(KEY, JSON.stringify({ token, user, refreshToken })); } catch { /* Storage may be unavailable. */ }
    set(s => ({ token, user, refreshToken, expired: false, sessionVersion: s.sessionVersion + 1 }));
  },
  updateUser: user => set(state => {
    try {
      const storage = localStorage.getItem(KEY) ? localStorage : sessionStorage;
      storage.setItem(KEY, JSON.stringify({ token: state.token, user, refreshToken: state.refreshToken }));
    } catch { /* Keep the updated profile in memory. */ }
    return { user };
  }),
  renew: token => set(state => {
    try {
      const storage = localStorage.getItem(KEY) ? localStorage : sessionStorage;
      storage.setItem(KEY, JSON.stringify({ token, user: state.user, refreshToken: state.refreshToken }));
    } catch { /* Keep the renewed session in memory. */ }
    return { token };
  }),
  logout: (expired = false) => {
    clearStorage();
    set(s => ({ token: null, user: null, refreshToken: undefined, expired, sessionVersion: s.sessionVersion + 1 }));
  },
}));
