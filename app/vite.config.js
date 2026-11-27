import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
  base: "./",                 // rutas relativas: necesario para Capacitor
  worker: { format: "es" },
  server: { host: true },     // permite abrirla desde el teléfono en la misma red wifi
});
