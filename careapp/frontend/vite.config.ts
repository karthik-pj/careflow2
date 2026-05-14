import { defineConfig, loadEnv } from "vite";
import react from "@vitejs/plugin-react";
import path from "path";

export default defineConfig(({ mode }) => {
  const appRoot = path.resolve(import.meta.dirname, "..");
  const rootEnv = loadEnv(mode, appRoot, "");
  const frontendEnv = loadEnv(mode, import.meta.dirname, "");

  const backendUrl =
    frontendEnv.VITE_BACKEND_URL ||
    rootEnv.VITE_BACKEND_URL ||
    `http://127.0.0.1:${rootEnv.PORT || "8000"}`;

  return {
    plugins: [react()],
    resolve: {
      alias: {
        "@": path.resolve(import.meta.dirname, "src"),
        "@shared": path.resolve(import.meta.dirname, "shared"),
        "@assets": path.resolve(import.meta.dirname, "attached_assets"),
      },
    },
    build: {
      outDir: path.resolve(import.meta.dirname, "dist"),
      emptyOutDir: true,
    },
    server: {
      port: 5173,
      host: "0.0.0.0",
      proxy: {
        "/api": {
          target: backendUrl,
          changeOrigin: true,
        },
        "/careset": {
          target: "http://127.0.0.1:5000",
          changeOrigin: true,
          ws: true,
        },
        "/_stcore": {
          target: "http://127.0.0.1:5000",
          changeOrigin: true,
          ws: true,
        },
        "/static": {
          target: "http://127.0.0.1:5000",
          changeOrigin: true,
        },
      },
      fs: {
        strict: true,
        deny: ["**/.*"],
      },
    },
  };
});
