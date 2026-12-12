// 按鈕點擊特效：在點擊位置迸出幾顆蠟筆色的小星星
const COLORS = ['#ef8a4a', '#f5c542', '#5fae4e', '#5b9bd5', '#e5574b', '#c78be0']
const SHAPES = ['★', '✦', '●', '♥', '✿']

export function installClickBurst() {
  if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return
  document.addEventListener('click', (e) => {
    const target = (e.target as HTMLElement).closest('.btn, .report-fab, .seg button, nav a')
    if (!target || (target as HTMLButtonElement).disabled) return
    const n = 7
    for (let i = 0; i < n; i++) {
      const p = document.createElement('span')
      p.className = 'burst'
      p.textContent = SHAPES[Math.floor(Math.random() * SHAPES.length)]
      const angle = (Math.PI * 2 * i) / n + Math.random() * 0.6
      const dist = 26 + Math.random() * 22
      p.style.left = `${e.clientX}px`
      p.style.top = `${e.clientY}px`
      p.style.color = COLORS[Math.floor(Math.random() * COLORS.length)]
      p.style.setProperty('--dx', `${Math.cos(angle) * dist}px`)
      p.style.setProperty('--dy', `${Math.sin(angle) * dist}px`)
      p.style.setProperty('--rot', `${Math.random() * 360 - 180}deg`)
      document.body.appendChild(p)
      setTimeout(() => p.remove(), 700)
    }
  })
}
