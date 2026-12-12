import { existsSync } from 'node:fs'
import { readFile } from 'node:fs/promises'
import { createServer as createHttpServer } from 'node:http'
import { createServer as createViteServer } from 'vite'
import { afterAll, beforeAll, describe, expect, it } from 'vitest'

import recordings from '../src/demo/recordings.json'
import { launchChrome } from './chrome.mjs'

const executable = process.env.CHROME_PATH || process.env.CHROME_BIN || [
  'C:/Program Files/Google/Chrome/Application/chrome.exe',
  '/usr/bin/google-chrome',
  '/usr/bin/chromium',
].find(existsSync)
const installed = Boolean(executable && existsSync(executable))
if (!installed && (process.env.CHROME_PATH || process.env.CHROME_BIN)) {
  throw new Error('The configured Chrome executable does not exist')
}
const capture = process.env.CAPTURE_REPLAY === '1'
const axePath = process.env.AXE_PATH
const timeout = 25_000
const layouts = [[1280, 'dark'], [1280, 'light'], [375, 'dark'], [375, 'light']]
const [margin, risk] = recordings.cases
const citations = [margin.citations[0], { ...risk.citations[0], citation_index: 1 }]
const date = '2024-12-31T00:00:00Z'
const threads = ['populated', 'empty', 'unavailable'].map((id) => ({
  id, title: id, created_at: date, updated_at: date,
}))
const messages = [
  { id: 'question', role: 'user', content: margin.question, message_data: {} },
  { id: 'answer', role: 'assistant', content: margin.answer, message_data: { citations, route: 'quick_rag' } },
].map((message, position) => ({ ...message, position, thread_id: 'populated', created_at: date }))

function responseFor(path) {
  if (path === '/chat/threads') return threads
  if (path === '/chat/threads/populated/messages') return messages
  if (path === '/chat/threads/empty/messages') return []
  const citation = citations.find((item) => path === '/chat/messages/answer/citations/' + item.citation_index + '/source')
  if (!citation) return null
  return {
    ...citation,
    chunk_index: 0, chunk_text: citation.quoted_text, company_name: 'Recorded filing',
    filing_type: '10-K', filing_date: date.slice(0, 10), page_number: null,
    section: citation.location_label, source_url: '', kind: 'narrative', table_title: null,
    table_units: null, row_start: null, row_end: null, source_locator: {},
    previous_chunks: [], next_chunks: [],
  }
}

describe.skipIf(!installed)('workspace in Chrome', () => {
  let browser
  let vite
  let api
  let origin
  let axe
  let pendingResponse
  let releaseResponse

  beforeAll(async () => {
    if (axePath) axe = await readFile(axePath, 'utf8')
    api = createHttpServer(async (request, response) => {
      response.setHeader('Access-Control-Allow-Origin', '*')
      response.setHeader('Access-Control-Allow-Headers', 'authorization, content-type, apikey, x-client-info')
      response.setHeader('Content-Type', 'application/json')
      if (request.method === 'OPTIONS') {
        response.writeHead(204).end()
        return
      }

      if (pendingResponse && request.url.endsWith(pendingResponse.path)) await pendingResponse.wait
      const data = responseFor(request.url)
      response.writeHead(data === null ? 503 : 200).end(JSON.stringify(data ?? { detail: 'Unavailable' }))
    })
    await new Promise((resolve) => api.listen(0, '127.0.0.1', resolve))
    process.env.VITE_API_BASE_URL = 'http:' + '/'.repeat(2) + '127.0.0.1:' + api.address().port
    process.env.VITE_SUPABASE_URL = 'http:' + '/'.repeat(2) + '127.0.0.1:' + api.address().port
    process.env.VITE_SUPABASE_ANON_KEY = 'local-browser-test'
    vite = await createViteServer({ server: { host: '127.0.0.1', port: 0 }, logLevel: 'error' })
    await vite.listen()
    origin = vite.resolvedUrls.local[0]
    browser = await launchChrome(executable)
    await browser.send('Page.enable')
    await browser.send('Emulation.setEmulatedMedia', { features: [{ name: 'prefers-reduced-motion', value: 'reduce' }] })
    const session = {
      access_token: 'fixture-token', refresh_token: 'fixture-refresh', expires_at: 4_000_000_000,
      user: { id: 'fixture-user', email: 'reviewer@example.test' },
    }
    await browser.send('Page.addScriptToEvaluateOnNewDocument', {
      source: 'localStorage.setItem("sb-127-auth-token", ' + JSON.stringify(JSON.stringify(session)) + ')',
    })
    await navigate('/demo')
    await waitFor('section button')
    const auth = await browser.evaluate('import("/src/lib/supabase.ts").then(async ({ supabase }) => [supabase.auth.storageKey, localStorage.getItem("sb-127-auth-token") !== null, Boolean((await supabase.auth.getSession()).data.session)])')
    expect(auth).toEqual(['sb-127-auth-token', true, true])
  }, timeout)

  afterAll(async () => {
    releaseResponse?.()
    await Promise.all([browser?.close(), vite?.close(), api && new Promise((resolve) => api.close(resolve))])
  }, timeout)

  function blockResponse(path) {
    pendingResponse = { path, wait: new Promise((resolve) => { releaseResponse = resolve }) }
    return () => {
      pendingResponse = null
      releaseResponse()
    }
  }

  function navigate(path) {
    return browser.send('Page.navigate', { url: new URL(path, origin).href })
  }

  function viewport(width) {
    return browser.send('Emulation.setDeviceMetricsOverride', {
      width, height: 900, deviceScaleFactor: 1, mobile: false,
    })
  }

  function click(selector) {
    return browser.evaluate('document.querySelector(' + JSON.stringify(selector) + ').click()')
  }

  function waitFor(selector) {
    return browser.ready('document.querySelector(' + JSON.stringify(selector) + ') !== null')
  }

  async function audit(label) {
    const dimensions = await browser.evaluate('[document.documentElement.scrollWidth, document.documentElement.clientWidth]')
    expect(dimensions[0], label).toBe(dimensions[1])
    if (!axe) return
    await browser.evaluate(axe)
    const issues = await browser.evaluate(
      'axe.run({ runOnly: { type: "tag", values: ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"] } }).then(({ violations }) => violations.map(({ id, nodes }) => [id, nodes.map(({ target, failureSummary }) => [target, failureSummary])]))',
    )
    expect(issues, label).toEqual([])
  }

  async function setTheme(theme) {
    await browser.evaluate('localStorage.setItem("theme", ' + JSON.stringify(theme) + ')')
  }

  it.each(recordings.cases)('renders the $id recording and announces its outcome', async (scenario) => {
    await viewport(375)
    await navigate('/demo?case=' + scenario.id)
    await waitFor('nav [aria-current="page"]')
    expect(await browser.evaluate('document.querySelector("nav [aria-current]").textContent')).toContain(scenario.label)
    expect(await browser.evaluate('document.querySelector("h2").textContent')).toBe(scenario.question)
    await browser.evaluate('document.querySelector("section button").focus()')
    await browser.key('Enter')
    await browser.ready('document.activeElement.textContent.includes("Replay again")')
    expect(await browser.evaluate('document.querySelector("[role=status]").textContent')).not.toContain('Replaying')
    if (scenario.error) {
      await waitFor('[role="alert"]')
      expect(await browser.evaluate('document.querySelector("[role=alert]").textContent')).toContain('Answer withheld')
    } else {
      expect(await browser.evaluate('document.querySelector("section").textContent')).toContain(scenario.answer)
      expect(await browser.evaluate('document.querySelectorAll("section [aria-pressed]").length')).toBe(scenario.citations?.length ?? 0)
      if (!scenario.citations?.length) {
        expect(await browser.evaluate('document.querySelector("section").textContent')).toContain('No supporting evidence')
      }
    }
  }, timeout)

  it('pauses, steps and resets the replay when motion is allowed', async () => {
    const status = 'document.querySelector("[role=status]").textContent'
    const play = 'document.querySelector("[aria-label=\\"Replay controls\\"] button")'
    await browser.send('Emulation.setEmulatedMedia', { features: [{ name: 'prefers-reduced-motion', value: 'no-preference' }] })
    try {
      await viewport(375)
      await navigate('/demo?case=margin')
      await waitFor('[aria-label="Replay controls"] button')
      await browser.evaluate(play + '.focus()')
      await browser.key('Enter')
      await browser.ready(status + '.includes("Replaying recorded answer")')
      expect(await browser.evaluate('document.activeElement.textContent')).toContain('Pause replay')
      await browser.key('Enter')
      await browser.ready(status + '.includes("Replay paused")')
      expect(await browser.evaluate('document.activeElement.textContent')).toContain('Resume replay')
      await new Promise((resolve) => setTimeout(resolve, 1200))
      expect(await browser.evaluate(status)).toContain('Replay paused')
      await click('[aria-label="Step to result"]')
      await browser.ready(status + '.includes("Recorded answer ready")')
      expect(await browser.evaluate('document.querySelector("section").textContent')).toContain(recordings.cases[0].answer)
      expect(await browser.evaluate('document.querySelectorAll("section [aria-pressed]").length')).toBe(recordings.cases[0].citations.length)
      expect(await browser.evaluate('document.querySelector("[aria-label=\\"Step to result\\"]").getAttribute("aria-disabled")')).toBe('true')
      await click('[aria-label="Reset replay"]')
      await browser.ready('document.querySelector("section").textContent.includes("Replay a saved research turn")')
      expect(await browser.evaluate(play + '.textContent')).toContain('Replay answer')
      expect(await browser.evaluate('document.querySelectorAll("section [aria-pressed]").length')).toBe(0)
      await browser.evaluate(play + '.click()')
      await browser.ready(status + '.includes("Recorded answer ready")')
    } finally {
      await browser.send('Emulation.setEmulatedMedia', { features: [{ name: 'prefers-reduced-motion', value: 'reduce' }] })
    }
  }, timeout)

  it.each(layouts)('opens recorded evidence at %i px in %s theme', async (width, theme) => {
    await viewport(width)
    await setTheme(theme)
    await navigate('/demo?case=margin')
    await waitFor('section button')
    await click('section button')
    await waitFor('section [aria-pressed]')
    await click('section [aria-pressed]')
    const aside = 'aside[aria-label="Recorded evidence"]'
    await waitFor(aside)
    await browser.ready('document.activeElement.matches("aside h2")')
    expect(await browser.evaluate('document.documentElement.classList.contains("dark")')).toBe(theme === 'dark')
    if (width === 1280) {
      expect(await browser.evaluate('document.querySelector("aside").parentElement.className')).toContain('xl:grid-cols-')
      const sideBySide = await browser.evaluate('document.querySelector("aside").offsetLeft > document.querySelector("section").offsetLeft')
      expect(sideBySide).toBe(true)
    } else {
      expect(await browser.evaluate('Boolean(document.querySelector("dialog[data-replay-evidence]")?.open)')).toBe(true)
      expect(await browser.evaluate('document.querySelector("aside").textContent')).toContain('Back to answer')
    }
    await audit('replay ' + width + ' ' + theme)
    if (capture && width === 1280 && theme === 'dark') await browser.screenshot('replay-desktop-dark')
    if (capture && width === 375 && theme === 'light') await browser.screenshot('replay-mobile-light', true)
    await browser.key('Escape')
    await browser.ready('document.activeElement.matches("section [aria-pressed=false]")')
    expect(await browser.evaluate('document.querySelector("aside")')).toBeNull()
    expect(await browser.evaluate('document.querySelector("dialog[data-replay-evidence]")')).toBeNull()
  }, timeout)

  it.each(layouts)('audits landing at %i px in %s theme and follows the replay link', async (width, theme) => {
    await viewport(width)
    await setTheme(theme)
    await navigate('/')
    await waitFor('main h1')
    await audit('landing ' + width + ' ' + theme)
    await click('button[aria-label$=" theme"]')
    await browser.ready('document.documentElement.classList.contains("dark") === ' + (theme === 'light'))
    await click('a[href="/demo"]')
    await waitFor('[aria-label="Demo scenarios"]')
    expect(await browser.evaluate('location.pathname')).toBe('/demo')
  }, timeout)

  it.each(layouts)('steps citations and returns focus in chat at %i px in %s theme', async (width, theme) => {
    await viewport(width)
    await setTheme(theme)
    await navigate('/app/chats/populated')
    const chip = 'button[aria-pressed=false]'
    await waitFor(chip)
    const release = blockResponse('/source')
    await click(chip)
    const panel = width === 375 ? '[role="dialog"]' : 'aside[aria-label="Evidence"]'
    try {
      await waitFor(panel + ' [role=status][aria-label="Loading passage"]')
    } finally {
      release()
    }
    await waitFor(panel + ' blockquote')
    await browser.ready('document.activeElement.matches(' + JSON.stringify(panel + ' h2[tabindex="-1"]') + ')')
    if (width === 1280) {
      await browser.evaluate('document.querySelector("textarea").focus()')
      await browser.key(']')
      expect(await browser.evaluate('document.querySelector("blockquote").textContent')).toContain('Products gross margin')
      await browser.evaluate('document.querySelector("aside h2").focus()')
    }
    await browser.key(']')
    await browser.ready('document.querySelector("blockquote")?.textContent.includes("internal IT")')
    expect(await browser.evaluate('document.querySelector("[aria-label=\\"Next citation\\"]").disabled')).toBe(true)
    await browser.key('[')
    await browser.ready('document.querySelector("blockquote")?.textContent.includes("Products gross margin")')
    await audit('chat ' + width + ' ' + theme)
    await browser.key('Escape')
    await browser.ready('document.activeElement === document.querySelector(' + JSON.stringify(chip) + ')')
    expect(await browser.evaluate('document.querySelector(' + JSON.stringify(panel) + ')')).toBeNull()
  }, timeout)

  it('honors the system theme and persists a user override across routes', async () => {
    await setTheme('system')
    await browser.send('Emulation.setEmulatedMedia', { features: [{ name: 'prefers-color-scheme', value: 'light' }] })
    await navigate('/demo')
    await waitFor('button[aria-label="Use dark theme"]')
    await browser.send('Emulation.setEmulatedMedia', { features: [{ name: 'prefers-color-scheme', value: 'dark' }] })
    await waitFor('button[aria-label="Use light theme"]')
    await click('button[aria-label="Use light theme"]')
    await navigate('/')
    await waitFor('button[aria-label="Use dark theme"]')
    expect(await browser.evaluate('localStorage.getItem("theme")')).toBe('light')
  }, timeout)

  it('announces that the chat list is loading before prompting the reader to select a chat', async () => {
    const release = blockResponse('/chat/threads')
    try {
      await navigate('/app')
      await browser.ready('document.querySelector("main [role=status]")?.textContent.includes("Loading chats")')
      expect(await browser.evaluate('document.querySelector("main").textContent')).not.toContain('No chats yet')
    } finally {
      release()
    }
    await browser.ready('document.querySelector("main").textContent.includes("Select a chat")')
  }, timeout)

  it('exposes chat empty and failed history states to assistive technology', async () => {
    await navigate('/app/chats/empty')
    await waitFor('[aria-label="Example questions"] button')
    await click('[aria-label="Example questions"] button')
    expect(await browser.evaluate('document.activeElement.getAttribute("aria-label")')).toBe('Ask about a filing')
    await navigate('/app/chats/unavailable')
    await waitFor('[role=alert]')
    expect(await browser.evaluate('document.querySelector("[role=alert]").textContent')).toContain('Try again')
    expect(await browser.evaluate('document.querySelector("textarea").disabled')).toBe(true)
  }, timeout)
})
