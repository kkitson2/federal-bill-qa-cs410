import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// The answer service (python -m answer serve) runs on :8420. Proxying /api keeps the browser on one
// origin, so no CORS is needed during development.
export default defineConfig({
  plugins: [react()],
  server: {
    port: 5173,
    strictPort: true,
    proxy: {
      "/api": process.env.ANSWER_API ?? "http://127.0.0.1:8420",
    },
    fs: {
      allow: [".", "../results", "../eval"],
    },
  },
});
