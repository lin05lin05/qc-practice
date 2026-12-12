// 在 Node 裡用 Pyodide 跑 runner.py，確認瀏覽器版執行器的結果和題庫預期輸出一致
import { loadPyodide } from 'pyodide'
import { readFileSync } from 'node:fs'

const src = readFileSync('src/runner/runner.py', 'utf8')
const bank = JSON.parse(readFileSync(process.argv[2], 'utf8'))
const py = await loadPyodide()
py.runPython(src)
const run = py.globals.get('run_user_code')
const match = py.globals.get('outputs_match')
const exec = (code, input, mode, fb = {}, fa = []) => {
  const r = run(code, input, mode, py.toPy(fb), py.toPy(fa), '/tmp/tqc_run')
  const js = r.toJs({ dict_converter: Object.fromEntries }); r.destroy(); return js
}
let pass = 0, fail = 0
for (const q of bank.questions) {
  for (const tc of q.test_cases) {
    const r = exec(q.solution.code, tc.input, q.io_mode, tc.files_before ?? {}, Object.keys(tc.files_after ?? {}))
    if (!r.error_type && match(r.stdout, tc.expected_output, tc.compare)) pass++
    else { fail++; console.log('FAIL', q.code, JSON.stringify(r).slice(0, 200)) }
  }
}
console.log(`題庫測資：${pass} 通過 / ${fail} 失敗`)

// 額外情境
const t = (name, ok) => console.log(ok ? '✓' : '✗', name)
let r = exec("k=input('Key: ')\nprint('got', k)", 'abc', 'interactive')
t('互動式：提示字+輸入回顯', r.stdout === 'Key: abc\ngot abc\n')
r = exec("k=input('Key: ')\nprint('got', k)", 'abc', 'separate')
t('分開式：提示字保留、輸入不回顯', r.stdout === 'Key: got abc\n')
r = exec("a=input()\nb=input()", '1', 'separate')
t('輸入不夠時回報 EOFError', r.error_type === 'EOFError')
r = exec("print(1/0)", '', 'separate')
t('執行錯誤只顯示學生程式行號', r.error_type === 'ZeroDivisionError' && r.stderr.includes('第 1 行'))
r = exec("print('hi'", '', 'separate')
t('語法錯誤', r.error_type === 'SyntaxError')
r = exec("f=open('read.txt')\nprint(sum(map(int,f.read().split())))\nf.close()\nopen('w.txt','w').write('ok\\n')", '', 'separate', { 'read.txt': '1 2 3' }, ['w.txt'])
t('虛擬檔案讀寫', r.stdout === '6\n' && r.files['w.txt'] === 'ok\n')
r = exec("import os\nprint(os.path.exists('w.txt'))", '', 'separate')
t('每次執行前清空上一次的檔案', r.stdout === 'False\n')
r = exec("import sys\nprint(sys.stdin.read().split())", '1 2\n3', 'separate')
t('支援 sys.stdin.read()', r.stdout === "['1', '2', '3']\n")
r = exec("print(input())", 'x', 'separate')
const r2 = exec("print('after')", '', 'separate')
t('執行後 input/stdout 有還原', r2.stdout === 'after\n')
process.exit(fail ? 1 : 0)
