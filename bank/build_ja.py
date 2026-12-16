"""日本語版の題目內容 → web/public/bank/ja_content.json
用法：python3 build_ja.py
內容：TQC 題目（標題、說明、輸入輸出說明）、提示、ITS 題目（題目、選項、解析）、
      以及畫面上會出現的名稱對照（單元、小節、模擬試題、題目標題）
"""
import glob
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "ja"))
BANK = os.path.join(HERE, "..", "web", "public", "bank")
HAN = re.compile(r"[一-鿿]")
KANA = re.compile(r"[぀-ヿ]")

import hints_ja  # noqa: E402
import its_ja_1  # noqa: E402
import its_ja_2  # noqa: E402
import its_ja_3  # noqa: E402
import tqc_ja_1  # noqa: E402
import tqc_ja_2  # noqa: E402
import tqc_ja_3  # noqa: E402

errors, warns = [], []
labels = dict(tqc_ja_1.UNITS)

# ── TQC ──
TQ = {**tqc_ja_1.Q, **tqc_ja_2.Q, **tqc_ja_3.Q}
tqc = {}
codes = []
for f in sorted(glob.glob(os.path.join(BANK, "units_*.json"))):
    data = json.load(open(f, encoding="utf-8"))
    for u in data["units"]:
        if u["title"] not in labels:
            errors.append(f"單元沒有日文：{u['title']}")
    for q in data["questions"]:
        codes.append(q["code"])
        if q["code"] not in TQ:
            errors.append(f"TQC {q['code']} 沒有日文")
            continue
        title, desc, ins, outs = TQ[q["code"]]
        tqc[q["code"]] = {"title": title, "description_md": desc, "input_spec": ins, "output_spec": outs}
        labels[q["title"]] = title
for c in TQ:
    if c not in codes:
        errors.append(f"日文有多餘的 TQC 題目 {c}")

# ── 提示 ──
hints = {}
zh_hints = json.load(open(os.path.join(BANK, "hints.json"), encoding="utf-8"))
for code, hs in zh_hints.items():
    out = []
    for h in hs:
        b = hints_ja.body(h["body"])
        left = [ln for ln in b.split("\n") if HAN.search(re.sub(r"`[^`]*`", "", ln)) and not KANA.search(ln)]
        if left:
            warns.append(f"提示 {code} 還有中文：{left[0][:40]}")
        out.append({"title": hints_ja.TITLES.get(h["title"], h["title"]), "body": b, "code": h.get("code")})
    hints[code] = out

# ── ITS ──
IQ = {**its_ja_1.Q, **its_ja_2.Q, **its_ja_3.Q}
its = {}
seen = set()
for name in ("its.json", "its_mta.json"):
    data = json.load(open(os.path.join(BANK, name), encoding="utf-8"))
    for s in data["sections"]:
        pass
    for q in data["questions"]:
        c = q["code"]
        seen.add(c)
        t = IQ.get(c)
        if not t:
            errors.append(f"ITS {c} 沒有日文")
            continue
        opts = list(q["options"])
        for i, o in (t.get("O") or {}).items():
            i = int(i)
            if i >= len(opts):
                errors.append(f"ITS {c} 選項 {i} 超出範圍")
                continue
            # 程式的執行結果（```…```）若是程式碼裡印出來的字，要跟程式碼一致，保留原文
            if opts[i].startswith("```") and opts[i][3:-3] and opts[i][3:-3] in (q.get("code_snippet") or ""):
                continue
            opts[i] = o
        # 沒翻到的中文選項（例如程式碼選項）保留原文；純中文敘述沒翻就提醒
        for i, o in enumerate(opts):
            if HAN.search(o) and not KANA.search(o) and not o.startswith("`") and not o.startswith("```"):
                warns.append(f"ITS {c} 選項 {i} 沒翻：{o[:30]}")
        its[c] = {"stem": t["S"], "options": opts, "explanation": t["E"]}
for c in IQ:
    if c not in seen:
        errors.append(f"日文有多餘的 ITS 題目 {c}")

# ── 小節、模擬試題名稱 ──
SECTIONS = {
    "判斷變數的資料型別": "変数のデータ型を判断する", "型別轉換、索引與切片": "型変換・インデックス・スライス",
    "運算子的優先順序": "演算子の優先順位", "選擇適當的運算子": "適切な演算子を選ぶ",
    "if / elif / else 判斷": "if / elif / else による判定", "while / for 迴圈": "while / for ループ",
    "檔案的讀取與寫入": "ファイルの読み書き", "主控台輸入輸出與格式化": "コンソール入出力と書式",
    "註解與說明文件": "コメントとドキュメント", "函式的定義與呼叫": "関数の定義と呼び出し",
    "找出並修正錯誤": "エラーを見つけて直す", "例外處理 try / except": "例外処理 try / except",
    "單元測試 unittest": "単体テスト unittest", "常用內建模組": "よく使う組み込みモジュール",
    "用模組解決問題": "モジュールで問題を解く",
    "資料型別與運算子": "データ型と演算子", "流程控制：判斷與迴圈": "制御フロー：分岐とループ",
    "輸入與輸出": "入力と出力", "程式文件與結構": "ドキュメントとプログラム構造",
    "除錯與例外處理": "デバッグと例外処理", "模組與工具": "モジュールとツール",
}
labels.update(SECTIONS)
MTA_UNITS = {"資料類型和運算子": "データ型と演算子", "決策和迴圈": "判断とループ", "輸入和輸出": "入力と出力",
             "文件和結構": "ドキュメントと構造", "疑難排解和錯誤處理": "トラブルシューティングとエラー処理", "模組和工具": "モジュールとツール"}
NUM = "一二三四五六"
for i in range(1, 5):
    labels[f"ITS 模擬試題 第 {i} 回"] = f"ITS 模擬試験 第 {i} 回"
labels["25 題、6 個單元混合，建議 40 分鐘內完成。"] = "25 問・6 単元混合。40 分以内に解くのがおすすめです。"
labels["MTA 模擬題 1"] = "MTA 模擬試験 1"
labels["MTA 模擬題 2"] = "MTA 模擬試験 2"
labels["MTA 98-381 模擬題第 1～40 題（填空題的每個空格各算一題）。"] = "MTA 98-381 模擬問題 第 1～40 問（穴埋め問題は空欄ごとに 1 問と数えます）。"
labels["MTA 98-381 模擬題第 41～73 題（填空題的每個空格各算一題）。"] = "MTA 98-381 模擬問題 第 41～73 問（穴埋め問題は空欄ごとに 1 問と数えます）。"
mta = json.load(open(os.path.join(BANK, "its_mta.json"), encoding="utf-8"))
for e in mta["exams"]:
    m = re.match(r"^MTA 單元(.)：(.+)$", e["title"])
    if m:
        ja_unit = MTA_UNITS[m.group(2)]
        labels[e["title"]] = f"MTA 単元{NUM.index(m.group(1)) + 1}：{ja_unit}"
        n = re.search(r"共 (\d+) 題", e["description"]).group(1)
        labels[e["description"]] = f"MTA 模擬問題のうち「{ja_unit}」の問題、全 {n} 問。"
for name in ("its.json", "its_mta.json"):
    data = json.load(open(os.path.join(BANK, name), encoding="utf-8"))
    for s in data["sections"]:
        for k in ("title", "domain_title"):
            if s.get(k) and s[k] not in labels:
                errors.append(f"小節名稱沒有日文：{s[k]}")
    for e in data.get("exams", []):
        for k in ("title", "description"):
            if e.get(k) and e[k] not in labels:
                errors.append(f"模擬試題沒有日文：{e[k]}")

if errors:
    print("\n".join(errors))
    sys.exit(1)
out = {"tqc": tqc, "hints": hints, "its": its, "labels": labels}
p = os.path.join(BANK, "ja_content.json")
json.dump(out, open(p, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
for w in warns[:30]:
    print("⚠", w)
print(f"✓ TQC {len(tqc)} 題、提示 {len(hints)} 題、ITS {len(its)} 題、名稱 {len(labels)} 筆 → {p}（{os.path.getsize(p)//1024} KB）")
