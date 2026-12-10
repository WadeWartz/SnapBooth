import axios, { type InternalAxiosRequestConfig } from "axios";
import { useAuthStore } from "@/stores/authStore";

const baseURL = import.meta.env.VITE_API_URL ?? "/api/v1";
export const api = axios.create({ baseURL });

api.interceptors.request.use((config) => {
  const token = useAuthStore.getState().token;
  if (token && !config.headers.Authorization) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

let refreshPromise: Promise<string | null> | null = null;

async function refreshHostAccessToken(): Promise<string | null> {
  const { refreshToken, setAccessToken } = useAuthStore.getState();
  if (!refreshToken) return null;

  if (!refreshPromise) {
    const versioned = baseURL.replace(/\/$/, "").endsWith("/v1");
    const refreshUrl = `${baseURL.replace(/\/$/, "")}${versioned ? "/auth/refresh" : "/v1/auth/refresh"}`;
    refreshPromise = axios
      .post<{ data: { access_token: string } }>(refreshUrl, { refresh_token: refreshToken })
      .then((res) => {
        const nextToken = res.data?.data?.access_token ?? null;
        if (nextToken) setAccessToken(nextToken);
        return nextToken;
      })
      .catch(() => null)
      .finally(() => {
        refreshPromise = null;
      });
  }
  return refreshPromise;
}

// Token hết hạn: tự động gọi POST /auth/refresh trước khi đăng xuất Host
api.interceptors.response.use(
  (res) => res,
  async (error) => {
    if (!axios.isAxiosError(error) || !error.config) {
      return Promise.reject(error);
    }

    const originalRequest = error.config as InternalAxiosRequestConfig & { _retry?: boolean };
    const { token, logout } = useAuthStore.getState();
    const sentAuth = originalRequest.headers?.Authorization;
    const isHostRequest = Boolean(token && sentAuth === `Bearer ${token}`);

    if (error.response?.status === 401 && isHostRequest && !originalRequest._retry) {
      originalRequest._retry = true;
      const newToken = await refreshHostAccessToken();
      if (newToken) {
        originalRequest.headers.Authorization = `Bearer ${newToken}`;
        return api(originalRequest);
      }
      logout();
    }
    return Promise.reject(error);
  },
);
