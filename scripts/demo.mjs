import { existsSync } from 'node:fs'
import { spawnSync } from 'node:child_process'
import { fileURLToPath, pathToFileURL } from 'node:url'

import { seedDemo } from './seed-demo.mjs'

const cwd = fileURLToPath(new URL('../frontend/', import.meta.url))
const vite = 'node_modules/vite/bin/vite.js'

export function launchDemo({ hasFile = existsSync, spawn = spawnSync, seed = seedDemo, log = console } = {}) {
  seed()
  const options = { cwd, stdio: 'inherit' }
  if (!hasFile(new URL(vite, pathToFileURL(cwd)))) {
    const install = spawn('pnpm', ['install', '--frozen-lockfile'], {
      ...options,
      shell: process.platform === 'win32',
    })
    if (install.error || install.status !== 0) {
      log.error(install.error?.message ?? 'Could not install the frontend dependencies with pnpm.')
      return install.status ?? 1
    }
  }

  log.log('Opening /demo on the local Vite server; no service credentials required.')
  const server = spawn(process.execPath, [vite, '--host', '127.0.0.1', '--port', '5173', '--open', '/demo'], options)
  if (server.error) log.error(server.error.message)
  return server.status ?? 1
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  process.exitCode = launchDemo()
}
