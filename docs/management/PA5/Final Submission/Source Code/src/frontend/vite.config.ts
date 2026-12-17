import { fileURLToPath, URL } from "node:url";
import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";

// Nếu project đang dùng "@vitejs/plugin-react-swc" thì giữ import react của bạn, chỉ thêm tailwindcss() và alias.
export default defineConfig({
  plugins: [react(), tailwindcss()],
  resolve: { alias: { "@": fileURLToPath(new URL("./src", import.meta.url)) } },
  server: {
    // Gọi /api/... sẽ được chuyển tới FastAPI (đổi cổng nếu backend chạy cổng khác)
    proxy: { "/api": { target: "http://localhost:8000", changeOrigin: true } },
  },
});
