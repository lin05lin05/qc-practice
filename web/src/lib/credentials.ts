import { getLang, translateWorkbook } from '../i18n'
import mascotSvg from '../../public/mascot.svg?raw'
// 帳號密碼：產生好記的密碼、匯出 Excel、列印帳號卡、複製訊息
export interface Credential {
  username: string
  name: string
  password: string
  role: 'student' | 'teacher'
  group?: string
}

// 避開容易看錯的字（0/O、1/l/I）
const CHARS = 'abcdefghjkmnpqrstuvwxyz23456789'
export function genPassword(len = 6) {
  const buf = new Uint32Array(len)
  crypto.getRandomValues(buf)
  return Array.from(buf, (n) => CHARS[n % CHARS.length]).join('')
}

export const siteUrl = () => `${location.origin}${location.pathname}`

export function credMessage(c: Credential) {
  if (getLang() === 'ja')
    return `${c.name} さん、こんにちは！\nあなたの「プログラミング訓練基地」アカウントです：\nURL：${siteUrl()}\nアカウント：${c.username}\nパスワード：${c.password}\nログインすれば練習を始められます！`
  return `${c.name} 你好！\n這是你的「程式訓練基地」帳號：\n網址：${siteUrl()}\n帳號：${c.username}\n密碼：${c.password}\n登入後就可以開始練習囉！`
}

export async function copyText(text: string) {
  try {
    await navigator.clipboard.writeText(text)
    return true
  } catch {
    // 不支援剪貼簿 API 時的備用方法
    const ta = document.createElement('textarea')
    ta.value = text
    document.body.appendChild(ta)
    ta.select()
    const ok = document.execCommand('copy')
    ta.remove()
    return ok
  }
}

export async function exportCredExcel(creds: Credential[]) {
  const ExcelJS = (await import('exceljs')).default
  const wb = new ExcelJS.Workbook()
  const ws = wb.addWorksheet('帳號密碼')
  ws.addRow(['身分', '姓名', '帳號', '密碼', '班級', '登入網址'])
  ws.getRow(1).font = { bold: true }
  ws.getRow(1).fill = { type: 'pattern', pattern: 'solid', fgColor: { argb: 'FFFDE4CF' } }
  for (const c of creds) ws.addRow([c.role === 'teacher' ? '老師' : '學生', c.name, c.username, c.password, c.group ?? '', siteUrl()])
  ;[8, 14, 14, 12, 14, 50].forEach((w, i) => (ws.getColumn(i + 1).width = w))
  ws.getColumn(4).font = { name: 'Consolas' }
  translateWorkbook(wb as never)
  const buf = await wb.xlsx.writeBuffer()
  const a = document.createElement('a')
  a.href = URL.createObjectURL(new Blob([buf], { type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' }))
  const d = new Date()
  a.download = `程式訓練基地帳號密碼_${d.getFullYear()}${String(d.getMonth() + 1).padStart(2, '0')}${String(d.getDate()).padStart(2, '0')}.xlsx`
  document.body.appendChild(a)
  a.click()
  a.remove()
}

const esc = (s: string) => s.replace(/[&<>"]/g, (ch) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[ch]!)

// 開一個新視窗排好帳號卡（A4 一頁 8 張），直接列印後剪開發給學生
export function printCards(creds: Credential[]) {
  const w = window.open('', '_blank')
  if (!w) return false
  const ja = getLang() === 'ja'
  const L = ja
    ? { user: 'ID', pw: 'PW', title: 'プログラミング訓練基地 アカウントカード', tip: '印刷したら点線で切って生徒に配ってください。パスワードが含まれるので、配った後は大切に保管するか処分してください。', lang: 'ja' }
    : { user: '帳號', pw: '密碼', title: '程式訓練基地 帳號卡', tip: '列印後沿虛線剪開發給學生。這份資料含密碼，發完請妥善保管或銷毀。', lang: 'zh-Hant' }
  const mascot = `data:image/svg+xml;charset=utf-8,${encodeURIComponent(mascotSvg)}`
  const cards = creds.map((c) => `
    <div class="card">
      <img src="${mascot}" alt="" />
      <div class="body">
        <div class="name">${esc(c.name)}${c.group ? `<span class="grp">${esc(c.group)}</span>` : ''}</div>
        <div class="row"><span>${L.user}</span><b>${esc(c.username)}</b></div>
        <div class="row"><span>${L.pw}</span><b>${esc(c.password)}</b></div>
        <div class="url">${esc(siteUrl())}</div>
      </div>
    </div>`).join('')
  w.document.write(`<!doctype html><html lang="${L.lang}"><head><meta charset="utf-8"><title>${L.title}</title>
    <style>
      @page { size: A4; margin: 12mm; }
      body { font-family: 'LXGW WenKai TC','Noto Sans TC','Microsoft JhengHei',sans-serif; color: #4d4038; margin: 0; }
      .tip { padding: 10px 14px; background: #fff1c9; border-radius: 10px; margin: 10px; font-size: 14px; }
      .grid { display: grid; grid-template-columns: 1fr 1fr; gap: 8mm; padding: 4mm; }
      .card { border: 2px dashed #b9a48d; border-radius: 16px; padding: 10px 14px; display: flex; gap: 12px; align-items: center; break-inside: avoid; background: #fffdf7; }
      .card img { width: 64px; height: 64px; flex: none; }
      .name { font-size: 18px; font-weight: 700; margin-bottom: 4px; }
      .grp { font-size: 12px; font-weight: 400; margin-left: 8px; color: #9b8b7c; }
      .row { font-size: 15px; line-height: 1.6; }
      .row span { display: inline-block; width: 40px; color: #9b8b7c; }
      .row b { font-family: Consolas, 'Courier New', monospace; font-size: 17px; letter-spacing: 1px; }
      .url { font-size: 10px; color: #9b8b7c; word-break: break-all; margin-top: 2px; }
      @media print { .tip { display: none; } }
    </style></head><body>
    <div class="tip">${L.tip}</div>
    <div class="grid">${cards}</div>
    <script>window.onload = () => setTimeout(() => window.print(), 300)</script>
    </body></html>`)
  w.document.close()
  return true
}

// 整班一則訊息：網址＋每位學生帳號＋統一密碼（可直接貼到 LINE 班級）
export function classMessage(className: string, password: string, list: { username: string; name: string }[]) {
  if (getLang() === 'ja')
    return `【${className}】プログラミング訓練基地 アカウント\nURL：${siteUrl()}\nパスワード（クラス共通）：${password}\n\n` +
      list.map((s) => `${s.username}　${s.name}`).join('\n') +
      '\n\n自分のアカウントと上のパスワードでログインすれば練習を始められます！'
  return `【${className}】程式訓練基地 帳號\n網址：${siteUrl()}\n密碼（全班相同）：${password}\n\n` +
    list.map((s) => `${s.username}　${s.name}`).join('\n') +
    '\n\n用自己的帳號和上面的密碼登入就可以開始練習囉！'
}
