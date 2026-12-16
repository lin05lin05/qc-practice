import { createContext, useContext, useEffect, useState, type ReactNode } from 'react'
import { JA, JA_PATTERNS } from './ja'

// ── 一鍵切換日文 ──
// 介面：直接翻譯畫面上的文字（MutationObserver），元件不用改；
// 題目內容：另外讀 public/bank/ja_content.json（題目、選項、解析、提示的日文版）
export type Lang = 'zh' | 'ja'
const KEY = 'tqc-lang'
const HAN = /[一-鿿]/

export function getLang(): Lang {
  try {
    return localStorage.getItem(KEY) === 'ja' ? 'ja' : 'zh'
  } catch {
    return 'zh'
  }
}

let lang: Lang = getLang()
const dict: Record<string, string> = { ...JA }
const missing = new Set<string>()
;(window as unknown as { __i18nMissing: Set<string> }).__i18nMissing = missing

/** 加入更多對照（例如題目標題、單元名稱，從 ja_content.json 來） */
export function addLabels(labels: Record<string, string>) {
  Object.assign(dict, labels)
  if (lang === 'ja') translateAll()
}

/** 翻譯一段文字（中文 → 日文）；沒有對照就原樣回傳 */
export function tr(text: string): string {
  if (lang !== 'ja' || !text || !HAN.test(text)) return text
  const lead = text.match(/^\s*/)![0]
  const trail = text.match(/\s*$/)![0]
  const core = text.slice(lead.length, text.length - trail.length)
  const hit = dict[core]
  if (hit !== undefined) return lead + hit + trail
  for (const [re, to] of JA_PATTERNS) {
    if (re.test(core)) return lead + core.replace(re, to) + trail
  }
  // 「PY1 第1類：…」「1-1 判斷…」「📝 MTA 模擬題 1」：前面是代碼或符號，後面是對照表裡的名稱
  const m = core.match(/^(\S+)\s+(.+)$/)
  if (m && dict[m[2]] !== undefined) return lead + m[1] + ' ' + dict[m[2]] + trail
  if (!/[\u3040-\u30ff]/.test(core)) missing.add(core) // 有平假名／片假名的已經是日文
  return text
}

/** Excel 匯出前把表頭、工作表名稱等翻成日文（只在日文模式） */
export function translateWorkbook(wb: { worksheets: { name: string; eachRow: (cb: (row: { eachCell: (cb2: (cell: { value: unknown }) => void) => void }) => void) => void }[] }) {
  if (lang !== 'ja') return
  for (const ws of wb.worksheets) {
    ws.name = tr(ws.name).slice(0, 31)
    ws.eachRow((row) => row.eachCell((cell) => {
      if (typeof cell.value === 'string') cell.value = tr(cell.value)
    }))
  }
}

// ── DOM 翻譯 ──
const SKIP = '[data-i18n-skip], .cm-editor, pre, code, textarea, script, style, .no-i18n'
const original = new WeakMap<Text, string>() // 文字節點原本的中文
const mine = new WeakMap<Text, string>() // 我們最後寫進去的日文
const ATTRS = ['placeholder', 'title', 'aria-label'] as const

function skipNode(el: Element | null) {
  return !!el?.closest(SKIP)
}

function doText(node: Text) {
  if (skipNode(node.parentElement)) return
  const cur = node.data
  if (mine.get(node) !== cur) original.set(node, cur) // React 換了新內容
  const src = original.get(node) ?? cur
  const out = lang === 'ja' ? tr(src) : src
  if (out !== cur) {
    mine.set(node, out)
    node.data = out
  } else mine.set(node, cur)
}

const attrOrig = new WeakMap<Element, Record<string, string>>()
const attrMine = new WeakMap<Element, Record<string, string>>()
function doAttrs(el: Element) {
  // 輸入框本身要翻 placeholder，但不翻它的內容
  if (el.matches('textarea, input') ? skipNode(el.parentElement) : skipNode(el)) return
  for (const a of ATTRS) {
    const v = el.getAttribute(a)
    if (v == null) continue
    const o = attrOrig.get(el) ?? {}
    const m = attrMine.get(el) ?? {}
    if (m[a] !== v) o[a] = v
    const out = lang === 'ja' ? tr(o[a] ?? v) : o[a] ?? v
    m[a] = out
    attrOrig.set(el, o)
    attrMine.set(el, m)
    if (out !== v) el.setAttribute(a, out)
  }
}

function walk(root: Node) {
  if (root.nodeType === Node.TEXT_NODE) return doText(root as Text)
  if (root.nodeType !== Node.ELEMENT_NODE) return
  const el = root as Element
  doAttrs(el)
  if (skipNode(el)) return
  const w = document.createTreeWalker(el, NodeFilter.SHOW_TEXT | NodeFilter.SHOW_ELEMENT, {
    acceptNode: (n) => {
      if (n.nodeType === Node.ELEMENT_NODE && (n as Element).matches(SKIP)) {
        if ((n as Element).matches('textarea')) doAttrs(n as Element)
        return NodeFilter.FILTER_REJECT
      }
      return NodeFilter.FILTER_ACCEPT
    },
  })
  let n: Node | null
  while ((n = w.nextNode())) {
    if (n.nodeType === Node.TEXT_NODE) doText(n as Text)
    else doAttrs(n as Element)
  }
}

let busy = false
function translateAll() {
  busy = true
  walk(document.body)
  document.title = lang === 'ja' ? 'プログラミング訓練基地' : '程式訓練基地'
  busy = false
}

let observer: MutationObserver | null = null
function startObserver() {
  if (observer) return
  observer = new MutationObserver((list) => {
    if (busy) return
    busy = true
    for (const m of list) {
      if (m.type === 'characterData') doText(m.target as Text)
      else if (m.type === 'attributes') doAttrs(m.target as Element)
      else m.addedNodes.forEach(walk)
    }
    busy = false
  })
  observer.observe(document.body, { subtree: true, childList: true, characterData: true, attributes: true, attributeFilter: [...ATTRS] })
}

// 確認視窗、提示視窗也要翻
const nativeConfirm = window.confirm.bind(window)
const nativeAlert = window.alert.bind(window)
const nativePrompt = window.prompt.bind(window)
window.confirm = (m?: string) => nativeConfirm(tr(String(m ?? '')))
window.alert = (m?: unknown) => nativeAlert(tr(String(m ?? '')))
window.prompt = (m?: string, d?: string) => nativePrompt(tr(String(m ?? '')), d)

// ── React ──
interface Ctx { lang: Lang; setLang: (l: Lang) => void; ja: JaContent | null }
const LangCtx = createContext<Ctx>({ lang: 'zh', setLang: () => {}, ja: null })

export interface JaContent {
  tqc: Record<string, { title?: string; description_md?: string; input_spec?: string; output_spec?: string }>
  hints: Record<string, { title: string; body: string; code: string | null }[]>
  its: Record<string, { stem?: string; options?: string[]; explanation?: string }>
  labels: Record<string, string>
}
let jaCache: Promise<JaContent | null> | null = null
function loadJa() {
  jaCache ??= fetch('./bank/ja_content.json').then((r) => (r.ok ? r.json() : null)).catch(() => null)
  return jaCache
}

export function LangProvider({ children }: { children: ReactNode }) {
  const [cur, setCur] = useState<Lang>(lang)
  const [ja, setJa] = useState<JaContent | null>(null)
  useEffect(() => {
    lang = cur
    try { localStorage.setItem(KEY, cur) } catch { /* 無痕模式等 */ }
    document.documentElement.lang = cur === 'ja' ? 'ja' : 'zh-Hant'
    startObserver()
    translateAll()
    if (cur === 'ja') loadJa().then((d) => {
      if (!d) return
      setJa(d)
      addLabels(d.labels ?? {})
    })
  }, [cur])
  return <LangCtx.Provider value={{ lang: cur, setLang: setCur, ja: cur === 'ja' ? ja : null }}>{children}</LangCtx.Provider>
}

export const useLang = () => useContext(LangCtx)

/** 右上角的「中文／日本語」切換按鈕 */
export function LangToggle() {
  const { lang: l, setLang } = useLang()
  return (
    <button className="lang-toggle no-i18n" onClick={() => setLang(l === 'ja' ? 'zh' : 'ja')} title={l === 'ja' ? '中文に切り替え' : '切換成日文'}>
      {l === 'ja' ? '🌐 中文' : '🌐 日本語'}
    </button>
  )
}
