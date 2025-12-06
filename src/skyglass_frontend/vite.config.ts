import path from "node:path"
import { TanStackRouterVite } from "@tanstack/router-vite-plugin"
import react from "@vitejs/plugin-react-swc"
import { defineConfig } from "vite"

// https://vitejs.dev/config/
export default defineConfig({
  resolve: {
    alias: {
      "@": path.resolve(__dirname, "./src"),
    },
  },
  plugins: [react(), TanStackRouterVite()],
  optimizeDeps: {
    include: [
      "terra-draw",
      "terra-draw-maplibre-gl-adapter",
      "@watergis/maplibre-gl-terradraw",
    ],
    esbuildOptions: {
      target: "es2022",
    },
  },
  esbuild: {
    target: "es2022",
  },
})
