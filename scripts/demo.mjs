import './seed-demo.mjs'
import { existsSync } from 'node:fs'
import { spawnSync } from 'node:child_process'
import { fileURLToPath } from 'node:url'

const cwd = fileURLToPath(new URL('../frontend', import.meta.url))
const options = { cwd, stdio: 'inherit', shell: process.platform === 'win32' }
if (!existsSync(new URL('../frontend/node_modules/.bin/vite', import.meta.url))) {
  const install = spawnSync('pnpm', ['install', '--frozen-lockfile'], options)
  if (install.status !== 0) process.exit(install.status ?? 1)
}
console.log('Opening /demo on the local Vite server; no service credentials required.')
const server = spawnSync('pnpm', ['exec', 'vite', '--host', '127.0.0.1', '--port', '5173', '--open', '/demo'], options)
if (server.error) console.error(server.error.message)
process.exit(server.status ?? 1)
