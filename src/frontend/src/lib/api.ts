import axios from "axios";
import { useAuthStore } from "@/stores/authStore";

export const api = axios.create({ baseURL: import.meta.env.VITE_API_URL ?? "/api/v1" });

api.interceptors.request.use((config) => {
  const token = useAuthStore.getState().token;
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

// Token hết hạn: đang đăng nhập mà nhận 401 thì tự đăng xuất
api.interceptors.response.use(
  (res) => res,
  (error) => {
    const { token, logout } = useAuthStore.getState();
    if (axios.isAxiosError(error) && error.response?.status === 401 && token) logout();
    return Promise.reject(error);
  },
);
