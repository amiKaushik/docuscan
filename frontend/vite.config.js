import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// The API origin comes from VITE_API_URL (see .env.example), so no dev proxy is
// needed: the same build works against the local server and the deployed one.
export default defineConfig({
  plugins: [react()],
  server: { host: "0.0.0.0", port: 5173 },
});