import { execFile } from 'node:child_process'
import { once } from 'node:events'
import { mkdir, mkdtemp, readFile, rm, writeFile } from 'node:fs/promises'
import { join } from 'node:path'
import { setTimeout } from 'node:timers/promises'
import { fileURLToPath } from 'node:url'

const artifacts = fileURLToPath(new URL('../../artifacts/', import.meta.url))

export async function until(check, attempts = 120) {
  for (let attempt = 0; attempt < attempts; attempt++) {
    const value = await check()
    if (value) return value
    await setTimeout(50)
  }
  throw new Error('Timed out waiting for ' + check.toString())
}

export async function launchChrome(executable) {
  await mkdir(artifacts, { recursive: true })
  const profile = await mkdtemp(join(artifacts, 'chrome-test-'))
  const chrome = execFile(executable, [
    '--headless', '--no-sandbox', '--disable-dev-shm-usage', '--disable-gpu', '--disable-background-networking',
    '--no-first-run', '--remote-debugging-port=0', '--user-data-dir=' + profile, 'about:blank',
  ])
  let diagnostics = ''
  let launchError
  chrome.stderr.on('data', (chunk) => { diagnostics = (diagnostics + chunk).slice(-8000) })
  chrome.on('error', (error) => { launchError = error })
  const exited = once(chrome, 'exit').catch(() => {})
  let socket

  async function close() {
    socket?.close()
    chrome.kill()
    await Promise.race([exited, setTimeout(1000)])
    await rm(profile, { recursive: true, force: true, maxRetries: 8, retryDelay: 100 })
  }

  try {
    const port = await until(async () => {
      try {
        return (await readFile(join(profile, 'DevToolsActivePort'), 'utf8')).split('\n')[0].trim()
      } catch (error) {
        if (error.code !== 'ENOENT') throw error
        if (launchError) throw launchError
        if (chrome.exitCode !== null) throw new Error('Chrome exited before exposing a debugging port: ' + chrome.exitCode)
      }
    }, 300)
    const endpoint = new URL('/json/list', 'http:' + '/'.repeat(2) + '127.0.0.1:' + port)
    const [page] = await (await fetch(endpoint)).json()
    socket = new WebSocket(page.webSocketDebuggerUrl)
    await once(socket, 'open')

    const pending = new Map()
    let nextId = 0
    socket.addEventListener('message', ({ data }) => {
      const { id, error, result } = JSON.parse(data)
      const listener = pending.get(id)
      if (!listener) return
      pending.delete(id)
      if (error) listener.reject(new Error(error.message))
      else listener.resolve(result)
    })

    function send(method, params = {}) {
      const id = ++nextId
      return new Promise((resolve, reject) => {
        pending.set(id, { resolve, reject })
        socket.send(JSON.stringify({ id, method, params }))
      })
    }

    async function evaluate(expression) {
      const { result, exceptionDetails } = await send('Runtime.evaluate', {
        expression, awaitPromise: true, returnByValue: true,
      })
      if (exceptionDetails) throw new Error(result.description ?? exceptionDetails.text)
      return result.value
    }

    return {
      close,
      send,
      evaluate,
      ready: async (expression) => {
        try {
          return await until(() => evaluate(expression))
        } catch (error) {
          const state = await evaluate('[location.pathname, document.body.innerText.slice(0, 500), document.activeElement?.outerHTML.slice(0, 180)]')
          throw new Error('Timed out waiting for ' + expression + ': ' + JSON.stringify(state), { cause: error })
        }
      },
      key: async (key) => {
        const code = key === '[' ? 'BracketLeft' : key === ']' ? 'BracketRight' : key
        const windowsVirtualKeyCode = { '[': 219, ']': 221, Escape: 27, Tab: 9, Enter: 13 }[key]
        await send('Input.dispatchKeyEvent', { type: 'keyDown', key, code, windowsVirtualKeyCode, text: key === 'Enter' ? '\r' : '' })
        await send('Input.dispatchKeyEvent', { type: 'keyUp', key, code, windowsVirtualKeyCode })
      },
      screenshot: async (name, fullPage = false) => {
        await evaluate('document.fonts.ready.then(() => true)')
        const params = { format: 'png' }
        if (fullPage) {
          const { cssContentSize } = await send('Page.getLayoutMetrics')
          params.captureBeyondViewport = true
          params.clip = { x: 0, y: 0, width: await evaluate('window.innerWidth'), height: cssContentSize.height, scale: 1 }
        }
        const { data } = await send('Page.captureScreenshot', params)
        const folder = new URL('../../docs/images/', import.meta.url)
        await mkdir(folder, { recursive: true })
        await writeFile(new URL(name + '.png', folder), Buffer.from(data, 'base64'))
      },
    }
  } catch (error) {
    await close()
    throw new Error('Chrome startup failed: ' + error.message + '\n' + diagnostics, { cause: error })
  }
}
