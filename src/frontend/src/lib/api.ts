import axios from "axios";
import { useAuthStore } from "@/stores/authStore";

export const api = axios.create({ baseURL: import.meta.env.VITE_API_URL ?? "/api/v1" });

interface SessionRequest {
  sessionVersion?: number;
  retried?: boolean;
}

// Keep refresh requests out of the main client's 401 interceptor.
type RefreshAccess = (refreshToken: string) => Promise<string>;
let refreshAccess: RefreshAccess | undefined;
export function configureSessionRefresh(handler: RefreshAccess) {
  refreshAccess = handler;
}

const refreshClient = axios.create({ baseURL: api.defaults.baseURL });
const apiBase = api.defaults.baseURL?.replace(/\/$/, "") ?? "";
const refreshPath = apiBase.endsWith("/v1") ? "/auth/refresh" : "/v1/auth/refresh";
refreshAccess = async (refreshToken) => {
  const { data } = await refreshClient.post<{ data: { access_token: string } }>(
    refreshPath,
    { refresh_token: refreshToken },
  );
  return data.data.access_token;
};

let pending: { version: number; promise: Promise<string> } | undefined;

api.interceptors.request.use((config) => {
  const state = useAuthStore.getState();
  if (state.token) {
    config.headers.Authorization = `Bearer ${state.token}`;
    (config as SessionRequest).sessionVersion = state.sessionVersion;
  }
  return config;
});

// Token hết hạn: đang đăng nhập mà nhận 401 thì tự đăng xuất
api.interceptors.response.use(
  (res) => res,
  async (error) => {
    if (!axios.isAxiosError(error) || error.response?.status !== 401 || !error.config) throw error;
    const config = error.config as typeof error.config & SessionRequest;
    const state = useAuthStore.getState();
    if (!state.token || config.sessionVersion !== state.sessionVersion || config.url?.includes("/auth/")) throw error;
    if (config.retried || !state.refreshToken || !refreshAccess) {
      state.logout(true);
      throw error;
    }
    config.retried = true;
    if (config.headers.Authorization === `Bearer ${state.token}`) {
      const version = state.sessionVersion;
      if (!pending || pending.version !== version) {
        pending = { version, promise: refreshAccess(state.refreshToken).finally(() => {
          if (pending?.version === version) pending = undefined;
        }) };
      }
      try {
        const token = await pending.promise;
        if (version !== useAuthStore.getState().sessionVersion) throw error;
        state.renew(token);
      } catch (cause) {
        if (version === useAuthStore.getState().sessionVersion) state.logout(true);
        throw cause;
      }
    }
    return api.request(config);
  },
);
