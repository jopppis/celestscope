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
  build: {
    target: "es2022",
    minify: "esbuild",
    cssCodeSplit: true,
    chunkSizeWarningLimit: 1000,
    assetsInlineLimit: 4096,
    rollupOptions: {
      output: {
        manualChunks: {
          "react-vendor": ["react", "react-dom"],
          "router-vendor": ["@tanstack/react-router", "@tanstack/react-query"],
          "ui-vendor": ["@chakra-ui/react", "@emotion/react"],
          "map-vendor": ["maplibre-gl", "@turf/turf"],
        },
        assetFileNames: "assets/[name]-[hash][extname]",
        chunkFileNames: "assets/[name]-[hash].js",
        entryFileNames: "assets/[name]-[hash].js",
      },
    },
    sourcemap: false,
  },
})
