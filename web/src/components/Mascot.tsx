// 平台吉祥物「糰糰」：圓滾滾的麻糬小熊，頭上長著一株小芽（完成題目 = 讓芽長大）
// mood: normal 一般、happy 開心（瞇眼）、think 思考（冒汗）
export default function Mascot({ size = 48, mood = 'normal', className = '' }: { size?: number; mood?: 'normal' | 'happy' | 'think'; className?: string }) {
  const ink = '#7a5a45'
  return (
    <svg width={size} height={size} viewBox="0 0 120 120" className={`mascot ${className}`} role="img" aria-label="糰糰">
      {/* 小芽 */}
      <path d="M60 30 C60 22 60 18 61 12" stroke="#6fb07f" strokeWidth="3.5" fill="none" strokeLinecap="round" />
      <path d="M61 15 C66 6 77 6 79 11 C74 17 66 18 61 15 Z" fill="#9fd6a8" stroke="#6fb07f" strokeWidth="2.5" strokeLinejoin="round" />
      <path d="M60 18 C55 10 45 10 43 15 C48 21 56 21 60 18 Z" fill="#b6e2bc" stroke="#6fb07f" strokeWidth="2.5" strokeLinejoin="round" />
      {/* 耳朵 */}
      <circle cx="30" cy="40" r="13" fill="#f4dcb8" stroke={ink} strokeWidth="3" />
      <circle cx="90" cy="40" r="13" fill="#f4dcb8" stroke={ink} strokeWidth="3" />
      <circle cx="30" cy="40" r="6.5" fill="#f7bfae" />
      <circle cx="90" cy="40" r="6.5" fill="#f7bfae" />
      {/* 小手小腳 */}
      <ellipse cx="40" cy="104" rx="11" ry="7" fill="#fff6e6" stroke={ink} strokeWidth="3" />
      <ellipse cx="80" cy="104" rx="11" ry="7" fill="#fff6e6" stroke={ink} strokeWidth="3" />
      {/* 身體 */}
      <path d="M60 28 C88 28 106 46 106 70 C106 92 86 104 60 104 C34 104 14 92 14 70 C14 46 32 28 60 28 Z" fill="#fff6e6" stroke={ink} strokeWidth="3" />
      {/* 肚子 */}
      <ellipse cx="60" cy="88" rx="20" ry="12" fill="#fde9cc" />
      {/* 腮紅 */}
      <ellipse cx="34" cy="74" rx="8" ry="5" fill="#f7a99c" opacity="0.75" />
      <ellipse cx="86" cy="74" rx="8" ry="5" fill="#f7a99c" opacity="0.75" />
      {/* 眼睛 */}
      {mood === 'happy' ? (
        <>
          <path d="M39 64 Q45 56 51 64" stroke={ink} strokeWidth="3.5" fill="none" strokeLinecap="round" />
          <path d="M69 64 Q75 56 81 64" stroke={ink} strokeWidth="3.5" fill="none" strokeLinecap="round" />
        </>
      ) : (
        <>
          <ellipse cx="45" cy="63" rx="5" ry="6" fill="#4a3829" />
          <ellipse cx="75" cy="63" rx="5" ry="6" fill="#4a3829" />
          <circle cx="46.8" cy="60.6" r="1.9" fill="#fff" />
          <circle cx="76.8" cy="60.6" r="1.9" fill="#fff" />
        </>
      )}
      {/* 嘴巴 */}
      {mood === 'think' ? (
        <path d="M55 76 Q60 73 65 76" stroke={ink} strokeWidth="3" fill="none" strokeLinecap="round" />
      ) : mood === 'happy' ? (
        <path d="M53 72 Q60 81 67 72 Z" fill="#e8806f" stroke={ink} strokeWidth="2.5" strokeLinejoin="round" />
      ) : (
        <path d="M54 72 Q57 76 60 72 Q63 76 66 72" stroke={ink} strokeWidth="3" fill="none" strokeLinecap="round" />
      )}
      {/* 思考時的汗滴 */}
      {mood === 'think' && <path d="M95 50 C99 56 99 60 95 61 C91 60 91 56 95 50 Z" fill="#a9d8f0" stroke="#6aaed1" strokeWidth="1.5" />}
    </svg>
  )
}
