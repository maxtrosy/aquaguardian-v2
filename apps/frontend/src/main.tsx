import React from 'react'
import ReactDOM from 'react-dom/client'
import App from './app/App'
import './styles/index.css'

// Si se publico una version nueva, las pantallas de la anterior ya no estan: se recarga una vez.
window.addEventListener('vite:preloadError', () => {
  const last = Number(sessionStorage.getItem('aq_reloaded_at') ?? 0)
  if (Date.now() - last < 60_000) return
  sessionStorage.setItem('aq_reloaded_at', String(Date.now()))
  window.location.reload()
})

const root = document.getElementById('root')

if (!root) {
  throw new Error('Root element not found')
}

ReactDOM.createRoot(root).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>
)