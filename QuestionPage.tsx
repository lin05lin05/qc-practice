import { useEffect, useMemo, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import CodeMirror from '@uiw/react-codemirror'
import { python } from '@codemirror/lang-python'
import { supabase } from '../lib/supabase'
import { useAuth } from '../lib/auth'
import type { Question, Solution, TestCase, Unit } from '../lib/types'
import { runner, type RunResult, type RunnerStatus } from '../runner/runnerClient'
import { outputsMatch } from '../runner/compare'
import DiffView from '../components/DiffView'

const STARTER = '# 在這裡撰寫你的程式\n'
const draftKey = (uid: string, code: string) => `tqc-draft:${uid}:${code}`

type Tab = 'custom' | 'tests'

export default function QuestionPage() {
  const { code = '' } = useParams()
  const { profile } = useAuth()
  const isStaff = profile?.role !== 'student'

  const [question, setQuestion] = useState<Question | null>(null)
  const [unit, setUnit] = useState<Unit | null>(null)
  const [cases, setCases] = useState<TestCase[]>([])
  const [solution, setSolution] = useState<Solution | null>(null)
  const [notFound, setNotFound] = useState(false)

  const [src, setSrc] = useState(STARTER)
  // 從外部換掉程式碼（重設、載入解答、讀草稿）時重新掛載編輯器，確保畫面與實際執行的程式一致
  const [editorKey, setEditorKey] = useState(0)
  const replaceSrc = (c: string) => {
    setSrc(c)
    setEditorKey((k) => k + 1)
  }
  const [tab, setTab] = useState<Tab>('tests')
  const [customInput, setCustomInput] = useState('')
  const [customResult, setCustomResult] = useState<RunResult | null>(null)
  const [caseResults, setCaseResults] = useState<(RunResult | undefined)[]>([])
  const [openCase, setOpenCase] = useState<number | null>(null)
  const [status, setStatus] = useState<RunnerStatus>(runner.status)
  const [showSolution, setShowSolution] = useState(false)

  useEffect(() => {
    const off = runner.onStatus(setStatus)
    runner.ensureReady().catch(() => undefined) // 提前在背景載入 Python
    return () => {
      off()
    }
  }, [])

  // 載入題目
  useEffect(() => {
    let alive = true
    setNotFound(false)
    setCaseResults([])
    setCustomResult(null)
    ;(async () => {
      const { data: q } = await supabase.from('questions').select('*').eq('code', code).maybeSingle()
      if (!alive) return
      if (!q) return setNotFound(true)
      setQuestion(q as Question)
      const [u, t, s] = await Promise.all([
        supabase.from('units').select('*').eq('id', q.unit_id).single(),
        // 學生只讀得到範例測資（資料庫權限限制）；老師這裡也只拿範例，隱藏測資在提交時才跑
        supabase.from('test_cases').select('*').eq('question_id', q.id).eq('is_sample', true).order('sort_order'),
        isStaff
          ? supabase.from('question_solutions').select('*').eq('question_id', q.id).maybeSingle()
          : Promise.resolve({ data: null }),
      ])
      if (!alive) return
      setUnit(u.data as Unit)
      const tcs = (t.data as TestCase[]) ?? []
      setCases(tcs)
      setCustomInput(tcs[0]?.input ?? '')
      setSolution((s.data as Solution) ?? null)
    })()
    return () => {
      alive = false
    }
  }, [code, isStaff])

  // 草稿自動儲存在瀏覽器（Phase 2 會改存到資料庫）
  useEffect(() => {
    if (!profile) return
    replaceSrc(localStorage.getItem(draftKey(profile.id, code)) ?? STARTER)
  }, [profile, code])
  useEffect(() => {
    if (!profile) return
    const t = setTimeout(() => localStorage.setItem(draftKey(profile.id, code), src), 500)
    return () => clearTimeout(t)
  }, [src, profile, code])

  const busy = status === 'running' || status === 'loading'

  const runCustom = async () => {
    if (!question) return
    setTab('custom')
    setCustomResult(null)
    const [r] = await runner.run(src, question.io_mode, [{ input: customInput, filesBefore: cases[0]?.files_before ?? null, filesAfter: [] }])
    setCustomResult(r)
  }

  const runTests = async () => {
    if (!question) return
    setTab('tests')
    setCaseResults([])
    setOpenCase(null)
    const results = await runner.run(
      src,
      question.io_mode,
      cases.map((c) => ({
        input: c.input,
        filesBefore: c.files_before,
        filesAfter: Object.keys(c.files_after ?? {}),
      })),
      (i, r) => setCaseResults((prev) => {
        const next = [...prev]
        next[i] = r
        return next
      }),
    )
    const firstFail = results.findIndex((r, i) => !casePassed(cases[i], r))
    setOpenCase(firstFail >= 0 ? firstFail : null)
  }

  const passedFlags = cases.map((c, i) => casePassed(c, caseResults[i]))
  const allRun = cases.length > 0 && caseResults.filter(Boolean).length === cases.length
  const allPassed = allRun && passedFlags.every(Boolean)

  const descriptionParas = useMemo(() => (question?.description_md ?? '').split('\n'), [question])

  if (notFound)
    return (
      <div className="center-msg">
        找不到題目 {code}，或這題還沒有指派給你。<Link to="/">回題目列表</Link>
      </div>
    )
  if (!question) return <div className="center-msg">載入題目中…</div>

  return (
    <div className="q-page">
      {/* ── 左：題目 ── */}
      <aside className="q-left">
        <Link to="/" className="back">← 回題目列表</Link>
        <div className="q-meta">
          <span className="unit-code">{unit?.code}</span>
          <span className="muted">{unit?.title}</span>
        </div>
        <h2>
          <span className="q-code">{question.code}</span> {question.title}
        </h2>
        <div className="q-desc">
          {descriptionParas.map((p, i) => (
            <p key={i}>{p}</p>
          ))}
        </div>
        {(question.input_spec || question.output_spec) && (
          <dl className="spec">
            {question.input_spec && (
              <>
                <dt>輸入說明</dt>
                <dd>{question.input_spec}</dd>
              </>
            )}
            {question.output_spec && (
              <>
                <dt>輸出說明</dt>
                <dd>{question.output_spec}</dd>
              </>
            )}
          </dl>
        )}
        {question.io_mode === 'interactive' && (
          <p className="info-box">
            這題是<strong>互動式輸入</strong>：預期輸出包含提示文字，以及你輸入的值（就像在終端機上看到的畫面）。
          </p>
        )}
        <h3>範例測資</h3>
        {cases.map((c, i) => (
          <div key={c.id} className="sample">
            <div className="sample-title">範例 {i + 1}</div>
            {c.files_before && Object.entries(c.files_before).map(([name, content]) => (
              <div key={name}>
                <div className="io-label">檔案 {name}</div>
                <pre className="io">{content}</pre>
              </div>
            ))}
            <div className="io-label">輸入</div>
            <pre className="io">{c.input || '（無）'}</pre>
            <div className="io-label">輸出</div>
            <pre className="io">{c.expected_output}</pre>
          </div>
        ))}

        {isStaff && solution && (
          <div className="solution card">
            <button className="unit-head" onClick={() => setShowSolution(!showSolution)}>
              <span>參考解答（老師專用）</span>
              <span className="chev">{showSolution ? '▾' : '▸'}</span>
            </button>
            {showSolution && (
              <>
                <p className="solution-note">⚠ 此解答僅為其中一種解題方式，供參考；學生不需要寫得一模一樣。</p>
                {solution.note.split('\n').slice(1).map((l, i) => (
                  <p key={i} className="solution-extra">{l}</p>
                ))}
                <pre className="code-block">{solution.code}</pre>
                <button className="btn small" onClick={() => replaceSrc(solution.code)}>
                  載入到編輯器試跑
                </button>
              </>
            )}
          </div>
        )}
      </aside>

      {/* ── 右：編輯器與執行 ── */}
      <section className="q-right">
        <div className="editor-bar">
          <span className="muted">
            {status === 'loading' && '正在載入 Python 執行環境（第一次約需數秒）…'}
            {status === 'running' && '執行中…'}
            {status === 'ready' && 'Python 已就緒'}
            {status === 'error' && <span className="bad-text">Python 載入失敗，請重新整理頁面</span>}
          </span>
          <div className="actions">
            <button className="btn" onClick={() => { if (confirm('確定要清空程式碼嗎？')) replaceSrc(STARTER) }}>
              重設
            </button>
            <button className="btn" onClick={runCustom} disabled={busy}>
              ▶ 用自訂輸入執行
            </button>
            <button className="btn primary" onClick={runTests} disabled={busy || !cases.length}>
              ✔ 執行範例測資
            </button>
          </div>
        </div>
        <div className="editor">
          <CodeMirror
            key={editorKey}
            value={src}
            onChange={setSrc}
            extensions={[python()]}
            height="100%"
            basicSetup={{ tabSize: 4, indentOnInput: true }}
          />
        </div>

        <div className="io-panel">
          <div className="tabs">
            <button className={tab === 'tests' ? 'on' : ''} onClick={() => setTab('tests')}>
              測資比對
              {allRun && <span className={allPassed ? 'pill ok' : 'pill bad'}>
                {passedFlags.filter(Boolean).length}/{cases.length}
              </span>}
            </button>
            <button className={tab === 'custom' ? 'on' : ''} onClick={() => setTab('custom')}>
              自訂輸入 / 輸出
            </button>
          </div>

          {tab === 'custom' && (
            <div className="custom-io">
              <div>
                <div className="io-label">Input（每行一筆）</div>
                <textarea value={customInput} onChange={(e) => setCustomInput(e.target.value)} spellCheck={false} />
              </div>
              <div>
                <div className="io-label">Output</div>
                <pre className="io out">
                  {customResult ? customResult.stdout || '（沒有輸出）' : '按「用自訂輸入執行」看結果'}
                </pre>
                {customResult?.stderr && <pre className="io err">{customResult.stderr}</pre>}
              </div>
            </div>
          )}

          {tab === 'tests' && (
            <div className="tests">
              {!caseResults.length && <p className="muted">按「執行範例測資」，系統會逐筆比對你的輸出和預期輸出。</p>}
              {cases.map((c, i) => {
                const r = caseResults[i]
                if (!r) return busy ? <div key={c.id} className="case pending">範例 {i + 1}：等待執行…</div> : null
                const ok = passedFlags[i]
                return (
                  <div key={c.id} className={`case ${ok ? 'ok' : 'bad'}`}>
                    <button className="case-head" onClick={() => setOpenCase(openCase === i ? null : i)}>
                      <span>{ok ? '✅' : '❌'} 範例 {i + 1}</span>
                      <span className="muted">
                        {r.error_type ? r.error_type : ok ? '輸出一致' : '輸出不一致'} · {r.time_ms} ms
                      </span>
                    </button>
                    {openCase === i && (
                      <div className="case-body">
                        {r.stderr && <pre className="io err">{r.stderr}</pre>}
                        <DiffView actual={r.stdout} expected={c.expected_output} mode={c.compare} />
                        {c.files_after && Object.entries(c.files_after).map(([name, exp]) => (
                          <div key={name}>
                            <div className="io-label">檔案 {name}</div>
                            <DiffView actual={r.files?.[name] ?? ''} expected={exp ?? ''} mode="normalized" />
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                )
              })}

              {allPassed && (
                <div className="pass-box">
                  <strong>🎉 範例測資全部通過！</strong>
                  <p>
                    <strong>提醒：I/O 一致代表通過測資，仍需確認程式碼邏輯是否嚴謹</strong>
                    （例如是否有寫死輸出、或漏掉邊界情況）。提交時系統還會再跑幾組你看不到的隱藏測資。
                  </p>
                </div>
              )}
            </div>
          )}
        </div>
      </section>
    </div>
  )
}

function casePassed(c: TestCase | undefined, r: RunResult | undefined) {
  if (!c || !r || r.error_type) return false
  if (!outputsMatch(r.stdout, c.expected_output, c.compare)) return false
  for (const [name, exp] of Object.entries(c.files_after ?? {})) {
    if (!outputsMatch(r.files?.[name] ?? '', exp ?? '', 'normalized')) return false
  }
  return true
}
