import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import '@fontsource-variable/inter'
import '@fontsource/ibm-plex-sans-arabic/400.css'
import '@fontsource/ibm-plex-sans-arabic/500.css'
import '@fontsource/ibm-plex-sans-arabic/600.css'
import '@fontsource/ibm-plex-sans-arabic/700.css'
import './styles.css'
import App from './App'
import { inPhoneFrame, showPhoneFrame, wantPhoneFrame } from './frame'

const root = document.getElementById('root')!
if (inPhoneFrame()) document.documentElement.dataset.frame = '1'
if (wantPhoneFrame()) showPhoneFrame(root)
else {
  // The service worker only receives files shared from other apps (Android). See public/sw.js.
  if ('serviceWorker' in navigator && isSecureContext && !inPhoneFrame()) navigator.serviceWorker.register('/sw.js').catch(() => {})
  createRoot(root).render(
  <StrictMode>
    <App />
  </StrictMode>,
  )
}
