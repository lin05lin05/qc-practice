import { useEffect, useMemo, useRef, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import CodeMirror from '@uiw/react-codemirror'
import { python } from '@codemirror/lang-python'
import { supabase } from '../lib/supabase'
import { useAuth } from '../lib/auth'
import { errText } from '../lib/format'
import type { ProgressStatus, Question, Solution, SubmitResult, TestCase, Unit } from '../lib/types'
import { runner, type RunResult, type RunnerStatus } from '../runner/runnerClient'
import { outputsMatch } from '../runner/compare'
import { detectHardcode, type HardcodeCheck } from '../runner/hardcode'
import DiffView from '../components/DiffView'
import StatusBadge from '../components/StatusBadge'

const STARTER = '# 在這裡撰寫你的程式\n'
const draftKey = (uid: string, code: string) => `tqc-draft:${uid}:${code}`

type Tab = 'custom' | 'tests'

interface SubmitCase {
  id: string
  input: string
  is_sample: boolean
  files_before: Record<string, string> | null
  files_after_names: string[]
}

export default function QuestionPage() {
  const { code = '' } = useParams()
  const { profile } = useAuth()
  const isStaff = profile?.role !== 'student'

  const [question, setQuestion] = useState<Question | null>(null)
  const [unit, setUnit] = useState<Unit | null>(null)
  const [cases, setCases] = useState<TestCase[]>([]) // 範例測資
  const [solution, setSolution] = useState<Solution | null>(null)
  const [notFound, setNotFound] = useState(false)
  const [status, setProgressStatus] = useState<ProgressStatus>('not_started')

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
  const [shownCases, setShownCases] = useState<TestCase[]>([]) // 測資比對分頁目前顯示的測資
  const [caseResults, setCaseResults] = useState<(RunResult | undefined)[]>([])
  const [openCase, setOpenCase] = useState<number | null>(null)
  const [runnerStatus, setRunnerStatus] = useState<RunnerStatus>(runner.status)
  const [showSolution, setShowSolution] = useState(false)

  // 提交相關
  const [submitting, setSubmitting] = useState(false)
  const [submitResult, setSubmitResult] = useState<(SubmitResult & { flags: HardcodeCheck[] }) | null>(null)
  const [submitError, setSubmitError] = useState<string | null>(null)
  const [confirmed, setConfirmed] = useState(false)
  const [completing, setCompleting] = useState(false)
  const lastSavedDraft = useRef<string | null>(null)

  useEffect(() => {
    const off = runner.onStatus(setRunnerStatus)
    runner.ensureReady().catch(() => undefined) // 提前在背景載入 Python
    return () => {
      off()
    }
  }, [])

  // 載入題目、範例測資、（老師）參考解答、（學生）進度與草稿
  useEffect(() => {
    if (!profile) return
    let alive = true
    ;(async () => {
      const { data: q } = await supabase.from('questions').select('*').eq('code', code).maybeSingle()
      if (!alive) return
      if (!q) return setNotFound(true)
      setQuestion(q as Question)
      const [u, t, s, p] = await Promise.all([
        supabase.from('units').select('*').eq('id', q.unit_id).single(),
        supabase.from('test_cases').select('*').eq('question_id', q.id).eq('is_sample', true).order('sort_order'),
        isStaff
          ? supabase.from('question_solutions').select('*').eq('question_id', q.id).maybeSingle()
          : Promise.resolve({ data: null }),
        supabase.from('question_progress').select('status, draft_code').eq('question_id', q.id).eq('student_id', profile.id).maybeSingle(),
      ])
      if (!alive) return
      setUnit(u.data as Unit)
      const tcs = (t.data as TestCase[]) ?? []
      setCases(tcs)
      setShownCases(tcs)
      setCustomInput(tcs[0]?.input ?? '')
      setSolution((s.data as Solution) ?? null)
      const prog = p.data as { status: ProgressStatus; draft_code: string | null } | null
      if (prog) setProgressStatus(prog.status)
      const draft = prog?.draft_code ?? localStorage.getItem(draftKey(profile.id, code)) ?? STARTER
      lastSavedDraft.current = prog?.draft_code ?? null
      replaceSrc(draft)
    })()
    return () => {
      alive = false
    }
  }, [code, isStaff, profile])

  // 草稿：瀏覽器馬上存；學生另外每 3 秒同步到資料庫（換電腦也找得回來）
  useEffect(() => {
    if (!profile || !question) return
    const t1 = setTimeout(() => localStorage.setItem(draftKey(profile.id, code), src), 500)
    let t2: ReturnType<typeof setTimeout> | undefined
    if (!isStaff && src !== lastSavedDraft.current && src !== STARTER) {
      t2 = setTimeout(async () => {
        const { error } = await supabase.rpc('save_draft', { p_question_id: question.id, p_code: src })
        if (!error) {
          lastSavedDraft.current = src
          setProgressStatus((s) => (s === 'not_started' ? 'in_progress' : s))
        }
      }, 3000)
    }
    return () => {
      clearTimeout(t1)
      if (t2) clearTimeout(t2)
    }
  }, [src, profile, code, question, isStaff])

  const busy = runnerStatus === 'running' || runnerStatus === 'loading' || submitting

  const runCustom = async () => {
    if (!question) return
    setTab('custom')
    setCustomResult(null)
    const [r] = await runner.run(src, question.io_mode, [{ input: customInput, filesBefore: cases[0]?.files_before ?? null, filesAfter: [] }])
    setCustomResult(r)
  }

  // 在瀏覽器執行並比對一組有預期輸出的測資（範例；老師則可含隱藏）
  const runAndShow = async (list: TestCase[]) => {
    if (!question) return
    setTab('tests')
    setShownCases(list)
    setCaseResults([])
    setOpenCase(null)
    setSubmitResult(null)
    const results = await runner.run(
      src,
      question.io_mode,
      list.map((c) => ({ input: c.input, filesBefore: c.files_before, filesAfter: Object.keys(c.files_after ?? {}) })),
      (i, r) => setCaseResults((prev) => {
        const next = [...prev]
        next[i] = r
        return next
      }),
    )
    const firstFail = results.findIndex((r, i) => !casePassed(list[i], r))
    setOpenCase(firstFail >= 0 ? firstFail : null)
  }

  const runSamples = () => runAndShow(cases)

  const runAllForStaff = async () => {
    if (!question) return
    const { data } = await supabase.from('test_cases').select('*').eq('question_id', question.id).order('is_sample', { ascending: false }).order('sort_order')
    runAndShow((data as TestCase[]) ?? [])
  }

  // 學生提交：在瀏覽器跑全部測資（含隱藏測資的輸入），把實際輸出交給資料庫比對
  const submit = async () => {
    if (!question) return
    setSubmitting(true)
    setSubmitError(null)
    setSubmitResult(null)
    setConfirmed(false)
    setTab('tests')
    setShownCases(cases)
    setCaseResults([])
    setOpenCase(null)
    try {
      const { data: cs, error } = await supabase.rpc('get_submit_cases', { p_question_id: question.id })
      if (error) throw error
      const list = cs as SubmitCase[]
      const runs = await runner.run(
        src,
        question.io_mode,
        list.map((c) => ({ input: c.input, filesBefore: c.files_before, filesAfter: c.files_after_names })),
      )
      // 範例測資的詳細比對照常顯示
      const sampleResults = cases.map((c) => runs[list.findIndex((x) => x.id === c.id)])
      setCaseResults(sampleResults)
      const firstFail = sampleResults.findIndex((r, i) => !casePassed(cases[i], r))
      setOpenCase(firstFail >= 0 ? firstFail : null)

      const flags = detectHardcode(src, cases)
      // 注意：error_type 為 null 代表執行成功，不能用 ?? 當成「沒執行」
      const outputs = list.map((c, i) => {
        const r = runs[i]
        return r
          ? { test_case_id: c.id, stdout: r.stdout, stderr: r.stderr, error_type: r.error_type, files: r.files ?? {}, time_ms: r.time_ms }
          : { test_case_id: c.id, stdout: '', stderr: '沒有執行', error_type: 'NotRun', files: {}, time_ms: 0 }
      })
      const { data: res, error: e2 } = await supabase.rpc('submit_attempt', {
        p_question_id: question.id, p_code: src, p_outputs: outputs, p_hardcode_flags: flags.map((f) => f.flag),
      })
      if (e2) throw e2
      const r = res as SubmitResult
      setSubmitResult({ ...r, flags })
      setProgressStatus(r.io_passed ? 'io_passed' : 'in_progress')
      lastSavedDraft.current = src
    } catch (e) {
      setSubmitError(errText(e as { message?: string }))
    } finally {
      setSubmitting(false)
    }
  }

  const markComplete = async () => {
    if (!question) return
    setCompleting(true)
    const { error } = await supabase.rpc('mark_complete', { p_question_id: question.id })
    setCompleting(false)
    if (error) return setSubmitError(errText(error))
    setProgressStatus('completed')
  }

  const passedFlags = shownCases.map((c, i) => casePassed(c, caseResults[i]))
  const allRun = shownCases.length > 0 && caseResults.filter(Boolean).length === shownCases.length
  const allPassed = allRun && passedFlags.every(Boolean)
  const hiddenStats = submitResult
    ? {
        total: submitResult.results.filter((r) => !r.is_sample).length,
        passed: submitResult.results.filter((r) => !r.is_sample && r.passed).length,
      }
    : null

  const descriptionParas = useMemo(() => (question?.description_md ?? '').split('\n'), [question])

  if (notFound)
    return (
      <div className="center-msg">
        找不到題目 {code}，或這題還沒有指派給你。<Link to="/">回上一頁</Link>
      </div>
    )
  if (!question) return <div className="center-msg">載入題目中…</div>

  return (
    <div className="q-page">
      {/* ── 左：題目 ── */}
      <aside className="q-left">
        <Link to="/" className="back">← {isStaff ? '回題庫' : '回我的任務'}</Link>
        <div className="q-meta">
          <span className="unit-code">{unit?.code}</span>
          <span className="muted">{unit?.title}</span>
          {!isStaff && <StatusBadge status={status} />}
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
            {runnerStatus === 'loading' && '正在載入 Python 執行環境（第一次約需數秒）…'}
            {runnerStatus === 'running' && (submitting ? '提交中，正在執行全部測資…' : '執行中…')}
            {runnerStatus === 'ready' && (submitting ? '比對中…' : 'Python 已就緒')}
            {runnerStatus === 'error' && <span className="bad-text">Python 載入失敗，請重新整理頁面</span>}
          </span>
          <div className="actions">
            <button className="btn" onClick={() => { if (confirm('確定要清空程式碼嗎？')) replaceSrc(STARTER) }}>
              重設
            </button>
            <button className="btn" onClick={runCustom} disabled={busy}>
              ▶ 自訂輸入執行
            </button>
            <button className="btn" onClick={runSamples} disabled={busy || !cases.length}>
              ✔ 執行範例測資
            </button>
            {isStaff ? (
              <button className="btn primary" onClick={runAllForStaff} disabled={busy}>
                ✔ 全部測資（含隱藏）
              </button>
            ) : (
              <button className="btn primary" onClick={submit} disabled={busy}>
                ⬆ 提交
              </button>
            )}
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
                {passedFlags.filter(Boolean).length}/{shownCases.length}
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
                  {customResult ? customResult.stdout || '（沒有輸出）' : '按「自訂輸入執行」看結果'}
                </pre>
                {customResult?.stderr && <pre className="io err">{customResult.stderr}</pre>}
              </div>
            </div>
          )}

          {tab === 'tests' && (
            <div className="tests">
              {submitError && <p className="error">{submitError}</p>}

              {/* 提交結果 */}
              {submitResult && (
                <div className={`submit-box ${submitResult.io_passed ? 'ok' : 'bad'}`}>
                  <strong>
                    {submitResult.io_passed ? '✅ 提交通過：全部測資一致' : '❌ 提交未通過'}
                    （{submitResult.passed_count} / {submitResult.total_count}）
                  </strong>
                  {hiddenStats && hiddenStats.total > 0 && (
                    <div className="small">隱藏測資：通過 {hiddenStats.passed} / {hiddenStats.total}
                      {hiddenStats.passed < hiddenStats.total && '（範例過了但隱藏測資沒過，常見原因：寫死輸出、漏掉邊界情況）'}
                    </div>
                  )}
                  {submitResult.flags.map((f) => <div key={f.flag} className="small warn-text">⚠ {f.message}</div>)}
                </div>
              )}

              {!caseResults.length && !submitting && (
                <p className="muted">
                  先按「執行範例測資」檢查，
                  {isStaff ? '或按「全部測資（含隱藏）」用所有測資檢查。' : '寫好後按「提交」，系統會再跑幾組你看不到的隱藏測資並記錄結果。'}
                </p>
              )}
              {shownCases.map((c, i) => {
                const r = caseResults[i]
                const label = `${c.is_sample ? '範例' : '隱藏'} ${shownCases.slice(0, i + 1).filter((x) => x.is_sample === c.is_sample).length}`
                if (!r) return busy ? <div key={c.id} className="case pending">{label}：等待執行…</div> : null
                const ok = passedFlags[i]
                return (
                  <div key={c.id} className={`case ${ok ? 'ok' : 'bad'}`}>
                    <button className="case-head" onClick={() => setOpenCase(openCase === i ? null : i)}>
                      <span>{ok ? '✅' : '❌'} {label}</span>
                      <span className="muted">
                        {r.error_type ? r.error_type : ok ? '輸出一致' : '輸出不一致'} · {r.time_ms} ms
                      </span>
                    </button>
                    {openCase === i && (
                      <div className="case-body">
                        {!c.is_sample && <div className="io-label">輸入</div>}
                        {!c.is_sample && <pre className="io">{c.input}</pre>}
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

              {/* 只跑範例時的提醒 */}
              {allPassed && !submitResult && (
                <div className="pass-box">
                  <strong>🎉 {shownCases.some((c) => !c.is_sample) ? '全部測資通過！' : '範例測資全部通過！'}</strong>
                  <p>
                    <strong>提醒：I/O 一致代表通過測資，仍需確認程式碼邏輯是否嚴謹</strong>
                    （例如是否有寫死輸出、或漏掉邊界情況）。
                    {!isStaff && '確認後按「提交」，系統會再用隱藏測資檢查一次。'}
                  </p>
                </div>
              )}

              {/* 學生：提交通過後確認並標記完成 */}
              {!isStaff && status === 'io_passed' && (
                <div className="pass-box">
                  <strong>最後一步：確認程式邏輯</strong>
                  <p>
                    <strong>I/O 一致代表通過測資，仍需確認程式碼邏輯是否嚴謹</strong>
                    （例如是否有寫死輸出、或漏掉邊界情況）。老師之後也會查看你的程式碼。
                  </p>
                  <label className="confirm-line">
                    <input type="checkbox" checked={confirmed} onChange={(e) => setConfirmed(e.target.checked)} />
                    我已確認程式是依照輸入計算結果，沒有寫死輸出，也考慮過邊界情況
                  </label>
                  <button className="btn primary" onClick={markComplete} disabled={!confirmed || completing}>
                    {completing ? '處理中…' : '標記完成'}
                  </button>
                </div>
              )}
              {!isStaff && status === 'completed' && (
                <div className="pass-box done">
                  <strong>✅ 這題已完成</strong>
                  <p>如果之後修改程式並重新提交，狀態會依新的結果更新。</p>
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
