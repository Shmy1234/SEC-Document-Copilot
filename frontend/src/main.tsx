import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './index.css'

const { default: App } = await (
  window.location.pathname.replace(/\/$/, '') === '/demo'
    ? import('./demo/DemoApp')
    : import('./App')
)

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <App />
  </StrictMode>,
)
