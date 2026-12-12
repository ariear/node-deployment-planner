import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Dev: /api diteruskan ke backend FastAPI (proxy), jadi tidak butuh CORS saat pengembangan.
export default defineConfig({
  plugins: [react()],
  server: { port: 5173, proxy: { "/api": { target: "http://localhost:8000", changeOrigin: true } } },
});
