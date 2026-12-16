import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// The server delivers the finished files from dist/ (docs/09, "Two applications").
export default defineConfig({
  root: "screens",
  plugins: [react()],
  build: { outDir: "../dist", emptyOutDir: true },
});
