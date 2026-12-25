import tailwindcss from '@tailwindcss/vite'
import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'
import { shareServer } from './share-server.ts'

// The AI services run on the local test server (port 8001, local only). The app calls them through /svc, so a phone that
// opens the app through the tunnel reaches them at the same address. The access code is never added here:
// the person types it in the app and each AI call sends it.
export default defineConfig({
  plugins: [react(), tailwindcss(), shareServer()],
  // Two pages: the app, and the read-only page a doctor opens from a shared link.
  build: { rollupOptions: { input: { main: 'index.html', doctor: 'doctor.html' } } },
  server: {
    port: 5173,
    strictPort: true,
    allowedHosts: ['.trycloudflare.com', '.ts.net'], // quick links, and the fixed Tailscale Funnel address
    // changeOrigin stays false: the hospital sign-in returns to the address the app was opened on (the tunnel
    // on a phone), so the server must see that address, and the return path below must reach the server.
    proxy: {
      '/svc': {
        target: 'http://127.0.0.1:8001',
        rewrite: (p) => p.replace(/^\/svc/, ''),
        timeout: 300_000,
        proxyTimeout: 300_000,
      },
      '/demo/connect/callback': { target: 'http://127.0.0.1:8001' },
    },
  },
})
