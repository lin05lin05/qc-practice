"""驗證題庫並輸出匯入用 JSON。

用法：python3 verify_bank.py units_1_3 ../web/public/bank/units_1_3.json
- 每筆範例測資：用參考解答重跑，結果必須和截圖轉錄的預期輸出一致
- 隱藏測資：用參考解答產生預期輸出，且不可出錯
"""
import importlib
import json
import multiprocessing as mp
import sys
import tempfile

from tqc_runner import outputs_match, run_user_code


def _worker(args, q):
    q.put(run_user_code(*args))


def run_with_timeout(code, stdin, io_mode, files_before, files_after, timeout=5):
    q = mp.Queue()
    workdir = tempfile.mkdtemp(prefix="tqc_")
    p = mp.Process(target=_worker, args=((code, stdin, io_mode, files_before, files_after, workdir), q))
    p.start()
    p.join(timeout)
    if p.is_alive():
        p.terminate()
        return {"stdout": "", "stderr": "TIMEOUT", "files": {}, "error_type": "Timeout"}
    return q.get()


def main(module_name, out_path):
    mod = importlib.import_module(module_name)
    problems = []
    questions_out = []
    for q in mod.Q:
        io_mode = q.get("io_mode", "separate")
        compare = q.get("compare", "normalized")
        cases = []
        order = 0
        hidden_items = [(h, None) if isinstance(h, str) else (h[0], None, h[1]) for h in q["hidden"]]
        check_files = q.get("check_files", [])  # 每筆測資都要檢查的輸出檔（例如 write.txt）
        for kind, items in (("sample", q["samples"]), ("hidden", hidden_items)):
            for item in items:
                stdin, expected = item[0], item[1]
                fb = item[2] if len(item) > 2 and item[2] is not None else q.get("files_before", {})
                fa_expected = item[3] if len(item) > 3 else None
                fa_names = list((fa_expected or {}).keys()) or check_files
                res = run_with_timeout(q["solution"], stdin, io_mode, fb, fa_names)
                if res["error_type"]:
                    problems.append(f"{q['code']} {kind}#{order}: 參考解答出錯 {res['error_type']}\n{res['stderr']}")
                    continue
                if expected is not None and not outputs_match(res["stdout"], expected, compare):
                    problems.append(f"{q['code']} {kind}#{order}: 與截圖不符\n--- 截圖 ---\n{expected}\n--- 參考解答 ---\n{res['stdout']}")
                if fa_expected:
                    for name, content in fa_expected.items():
                        if not outputs_match(res["files"].get(name), content, "normalized"):
                            problems.append(f"{q['code']} {kind}#{order}: 檔案 {name} 內容不符")
                # 以參考解答實際輸出為準（保留正確的空白/Tab）
                cases.append({
                    "input": stdin,
                    "expected_output": res["stdout"],
                    "is_sample": kind == "sample",
                    "compare": compare,
                    "files_before": fb or None,
                    "files_after": ({n: res["files"].get(n) for n in fa_names} if fa_names else None),
                    "sort_order": order,
                })
                order += 1
        note = mod.DEFAULT_NOTE + (("\n" + q["note_extra"]) if q.get("note_extra") else "")
        questions_out.append({
            "code": q["code"], "unit_code": q["unit"], "title": q["title"],
            "description_md": q["description"], "input_spec": q.get("input_spec"),
            "output_spec": q.get("output_spec"), "io_mode": io_mode,
            "sort_order": int(q["code"][-2:]),
            "solution": {"code": q["solution"], "note": note},
            "test_cases": cases,
        })
    if problems:
        print("✗ 發現問題：\n")
        print("\n\n".join(problems))
        sys.exit(1)
    data = {"version": 1, "units": mod.UNITS, "questions": questions_out}
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    n_cases = sum(len(q["test_cases"]) for q in questions_out)
    print(f"✓ {len(questions_out)} 題、{n_cases} 筆測資全部驗證通過 → {out_path}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
