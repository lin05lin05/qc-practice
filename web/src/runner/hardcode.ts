// 簡單的「寫死輸出」偵測（只是提醒，不會擋下提交；真正把關靠隱藏測資）
export interface HardcodeCheck {
  flag: string
  message: string
}

export function detectHardcode(code: string, samples: { input: string; expected_output: string }[]): HardcodeCheck[] {
  const found: HardcodeCheck[] = []
  const stripped = code.replace(/#.*$/gm, '') // 忽略註解
  const needsInput = samples.some((s) => s.input.trim() !== '')
  if (needsInput && !/\binput\s*\(/.test(stripped) && !/sys\.stdin/.test(stripped) && !/\bopen\s*\(/.test(stripped)) {
    found.push({ flag: 'no_input', message: '程式裡沒有讀取輸入（input()），可能是直接印出答案。' })
  }
  const lines = samples.flatMap((s) => s.expected_output.split('\n').map((l) => l.trim()))
  const literal = lines.find((l) => l.length >= 3 && /\d/.test(l) && stripped.includes(l))
  if (literal) {
    found.push({ flag: 'contains_expected_output', message: `程式碼裡直接寫了範例輸出「${literal}」，換一組輸入可能就不對了。` })
  }
  return found
}
