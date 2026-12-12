"""依參考解答自動產生學生提示（提示一：需要的語法；提示二：挖空的程式骨架）
用法：python3 make_hints.py ../web/public/bank/units_1_3.json [...更多檔案]
會直接在每題加上 "hints": [{"title", "body", "code"}]
"""
import ast
import json
import re
import sys

BUILTIN = {
    "input": "`input()` 讀入一行資料（讀進來是字串）",
    "int": "`int()` 把字串轉成整數",
    "float": "`float()` 把字串轉成浮點數",
    "str": "`str()` 轉成字串",
    "eval": "`eval()` 把字串當成運算式計算",
    "print": "`print()` 輸出結果",
    "range": "`range()` 產生一串數字，常搭配 for 迴圈",
    "len": "`len()` 取得長度（個數）",
    "sum": "`sum()` 加總",
    "max": "`max()` 找最大值",
    "min": "`min()` 找最小值",
    "abs": "`abs()` 取絕對值",
    "round": "`round()` 四捨五入",
    "sorted": "`sorted()` 排序後回傳新串列",
    "list": "`list()` 建立串列",
    "dict": "`dict()` 建立字典",
    "set": "`set()` 建立集合（自動去除重複）",
    "tuple": "`tuple()` 建立 tuple",
    "map": "`map()` 對每個元素套用同一個函式",
    "open": "`open()` 開啟檔案",
    "ord": "`ord()` 取得字元的編碼",
    "chr": "`chr()` 由編碼取得字元",
    "divmod": "`divmod()` 同時取得商和餘數",
    "pow": "`pow()` 次方",
    "enumerate": "`enumerate()` 同時取得索引和元素",
    "zip": "`zip()` 把多個序列一一配對",
    "format": "`format()` 格式化數值",
    "bin": "`bin()` 轉成二進位字串",
    "hex": "`hex()` 轉成十六進位字串",
    "oct": "`oct()` 轉成八進位字串",
    "reversed": "`reversed()` 反轉順序",
    "isinstance": "`isinstance()` 判斷型別",
}
METHOD = {
    "format": "字串的 `.format()` 做格式化輸出",
    "split": "`.split()` 把字串切開成串列",
    "strip": "`.strip()` 去掉頭尾空白或換行",
    "rstrip": "`.rstrip()` 去掉右邊的空白或換行",
    "join": "`.join()` 把串列接成字串",
    "append": "`.append()` 把元素加到串列尾端",
    "insert": "`.insert()` 在指定位置插入元素",
    "remove": "`.remove()` 依值刪除元素",
    "pop": "`.pop()` 取出並刪除元素",
    "sort": "`.sort()` 把串列原地排序",
    "reverse": "`.reverse()` 把串列原地反轉",
    "index": "`.index()` 找出元素的位置",
    "count": "`.count()` 計算出現次數",
    "upper": "`.upper()` 轉成大寫",
    "lower": "`.lower()` 轉成小寫",
    "title": "`.title()` 每個單字首字母大寫",
    "swapcase": "`.swapcase()` 大小寫互換",
    "replace": "`.replace()` 取代文字",
    "find": "`.find()` 找出子字串的位置",
    "startswith": "`.startswith()` 判斷開頭",
    "endswith": "`.endswith()` 判斷結尾",
    "isdigit": "`.isdigit()` 判斷是否全為數字",
    "isalpha": "`.isalpha()` 判斷是否全為字母",
    "read": "`.read()` 讀取整個檔案",
    "readline": "`.readline()` 讀取一行",
    "readlines": "`.readlines()` 讀取所有行成為串列",
    "write": "`.write()` 寫入檔案",
    "keys": "字典的 `.keys()` 取得所有鍵",
    "values": "字典的 `.values()` 取得所有值",
    "items": "字典的 `.items()` 同時取得鍵與值",
    "get": "字典的 `.get()` 安全取值",
    "add": "集合的 `.add()` 加入元素",
    "union": "集合的 `.union()` 聯集",
    "intersection": "集合的 `.intersection()` 交集",
    "difference": "集合的 `.difference()` 差集",
    "symmetric_difference": "集合的 `.symmetric_difference()` 對稱差集",
    "issubset": "集合的 `.issubset()` 判斷子集合",
    "issuperset": "集合的 `.issuperset()` 判斷超集合",
    "close": "`.close()` 關閉檔案",
    "seek": "`.seek()` 移動檔案讀取位置",
    "center": "`.center()` 置中對齊",
    "ljust": "`.ljust()` 靠左對齊",
    "rjust": "`.rjust()` 靠右對齊",
    "zfill": "`.zfill()` 前面補 0",
}


def spec_notes(code):
    """從格式字串找出對齊、小數位數等格式化規則"""
    notes = []
    specs = re.findall(r"\{[^{}]*?:([^{}]+)\}", code)
    seen = set()
    for sp in specs:
        m = re.match(r"^([<>^])?(\d+)?(?:\.(\d+))?([sdf%]?)$", sp.strip())
        key = sp.strip()
        if key in seen or not m:
            continue
        seen.add(key)
        align, width, prec, typ = m.groups()
        parts = []
        if width:
            parts.append(f"寬度 {width}")
        if align:
            parts.append({"<": "靠左", ">": "靠右", "^": "置中"}[align])
        if prec:
            parts.append(f"小數 {prec} 位")
        if typ == "%":
            parts.append("百分比")
        if parts:
            notes.append(f"`{{:{key}}}` 代表" + "、".join(parts))
    for m in re.finditer(r"%(-)?(\d+)?(?:\.(\d+))?([dfs])", code):
        key = m.group(0)
        if key in seen or key == "%s":
            continue
        seen.add(key)
        left, width, prec, typ = m.groups()
        parts = []
        if width:
            parts.append(f"寬度 {width}")
            parts.append("靠左" if left else "靠右")
        if prec:
            parts.append(f"小數 {prec} 位")
        if not parts:
            parts.append({"d": "整數", "f": "浮點數", "s": "字串"}[typ])
        notes.append(f"`{key}` 代表" + "、".join(parts))
    return notes


def syntax_hint(code):
    tree = ast.parse(code)
    calls, methods, feats = [], [], []

    def add(lst, x):
        if x not in lst:
            lst.append(x)

    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name) and node.func.id in BUILTIN:
                add(calls, node.func.id)
            elif isinstance(node.func, ast.Attribute) and node.func.attr in METHOD:
                add(methods, node.func.attr)
        elif isinstance(node, ast.For):
            add(feats, "`for` 迴圈逐一處理")
        elif isinstance(node, ast.While):
            add(feats, "`while` 迴圈重複執行，記得設定結束條件")
        elif isinstance(node, ast.If):
            add(feats, "`if / elif / else` 依條件判斷")
        elif isinstance(node, ast.Break):
            add(feats, "`break` 提早跳出迴圈")
        elif isinstance(node, ast.Continue):
            add(feats, "`continue` 跳過這一圈")
        elif isinstance(node, ast.FunctionDef):
            add(feats, "`def` 自訂函式，並用 `return` 回傳結果")
        elif isinstance(node, ast.Try):
            add(feats, "`try / except` 處理可能發生的錯誤")
        elif isinstance(node, ast.With):
            add(feats, "`with open(...) as f:` 開啟檔案，結束時自動關閉")
        elif isinstance(node, (ast.ListComp, ast.GeneratorExp)):
            add(feats, "串列生成式 `[運算 for 變數 in 序列]`")
        elif isinstance(node, ast.Lambda):
            add(feats, "`lambda` 簡短的匿名函式")
        elif isinstance(node, (ast.Import, ast.ImportFrom)):
            names = [a.name for a in node.names]
            mod = node.module if isinstance(node, ast.ImportFrom) else ", ".join(names)
            add(feats, f"匯入模組 `{mod}`")
        elif isinstance(node, ast.JoinedStr):
            add(feats, "f-string `f\"...{變數}...\"` 格式化輸出")
        elif isinstance(node, ast.BinOp) and isinstance(node.op, ast.Mod) and isinstance(node.left, ast.Constant) and isinstance(node.left.value, str):
            add(feats, "`%` 格式化字串")
        elif isinstance(node, ast.Subscript) and isinstance(node.slice, ast.Slice):
            add(feats, "切片 `[開始:結束:間隔]` 取出一段")
    lines = []
    if "input" in calls:
        lines.append("讀入資料：" + "、".join(BUILTIN[c] for c in ("input", "int", "float", "eval") if c in calls))
    if feats:
        lines.append("流程控制與語法：" + "；".join(feats))
    others = [BUILTIN[c] for c in calls if c not in ("input", "int", "float", "eval", "print")] + [METHOD[m] for m in methods]
    if others:
        lines.append("會用到的函式／方法：" + "；".join(others))
    sn = spec_notes(code)
    if "print" in calls or sn:
        lines.append("輸出：" + BUILTIN["print"] + ("；" + "；".join(sn) if sn else ""))
    return "\n".join(f"• {x}" for x in lines)


BLANK = "____"


def has_input(node):
    return any(isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "input" for n in ast.walk(node))


def skeleton(code):
    tree = ast.parse(code)
    lines = code.rstrip("\n").split("\n")
    out = list(lines)
    blanks = 0

    def seg(node):
        return ast.get_source_segment(code, node)

    def replace_once(i, old, new):
        nonlocal blanks
        if old and old in out[i]:
            out[i] = out[i].replace(old, new, 1)
            blanks += 1
            return True
        return False

    for node in ast.walk(tree):
        if not hasattr(node, "lineno") or node.lineno != getattr(node, "end_lineno", node.lineno):
            # 跨行的敘述只處理第一行的條件
            if not isinstance(node, (ast.If, ast.While, ast.For)):
                continue
        i = node.lineno - 1
        if isinstance(node, (ast.If, ast.While)):
            t = seg(node.test)
            if t and node.test.lineno == node.lineno:
                replace_once(i, t, BLANK)
        elif isinstance(node, ast.For):
            it = seg(node.iter)
            if it and node.iter.lineno == node.lineno and not isinstance(node.iter, ast.Name):
                replace_once(i, it, BLANK)
        elif isinstance(node, (ast.Assign, ast.AugAssign)):
            v = node.value
            if has_input(v) or isinstance(v, ast.Constant) and not isinstance(node, ast.AugAssign):
                continue
            s = seg(v)
            # 只挖等號右邊
            if s:
                eq = out[i].find("=")
                if eq >= 0 and s in out[i][eq:]:
                    out[i] = out[i][:eq] + out[i][eq:].replace(s, BLANK, 1)
                    blanks += 1
        elif isinstance(node, ast.Return) and node.value is not None:
            replace_once(i, seg(node.value), BLANK)

    # 輸出格式：把 {:>5s} 這類格式規則挖空
    for i, ln in enumerate(out):
        if "print(" in ln or ".format(" in ln or "f'" in ln or 'f"' in ln:
            new = re.sub(r"(\{[^{}:]*:)([^{}]+)(\})", lambda m: m.group(1) + BLANK + m.group(3), ln)
            if new != ln:
                out[i] = new
                blanks += 1
    # 再多挖一些：輸入的型別轉換、split、輸出的變數
    for i, ln in enumerate(out):
        new = re.sub(r"\b(int|float|eval)\((input\()", BLANK + r"(\2", ln)
        new = re.sub(r"\.(split|strip|rstrip|lower|upper|title|swapcase|capitalize)\(", "." + BLANK + "(", new)
        if "print(" in new:
            # .format(a, b) → .format(____)
            new = re.sub(r"\.format\(([^()]*(?:\([^()]*\))?[^()]*)\)", lambda m: ".format(" + (BLANK if m.group(1).strip() else "") + ")", new)
            # f-string 裡的 {變數} → {____}
            new = re.sub(r"\{([A-Za-z_][^{}:]*)(:[^{}]*)?\}", lambda m: "{" + BLANK + (m.group(2) or "") + "}", new)
            # print(變數或運算式) → print(____)
            m = re.match(r"^(\s*print\()([^'\"].*?)(\)\s*)$", new)
            if m and BLANK not in m.group(2) and not re.search(r"['\"]", m.group(2)):
                new = m.group(1) + BLANK + m.group(3)
            # "..." % 變數 → "..." % ____
            new = re.sub(r"(['\"]\s*%\s*)([^%'\"]+?)(\)\s*)$", lambda m: m.group(1) + BLANK + m.group(3) if BLANK not in m.group(2) else m.group(0), new)
        if new != ln:
            blanks += new.count(BLANK) - ln.count(BLANK)
            out[i] = new
    if blanks == 0:
        # 還是沒有可挖的：把 print 括號內容挖掉
        for i, ln in enumerate(out):
            m = re.search(r"print\((.+)\)\s*$", ln)
            if m:
                out[i] = ln[:m.start(1)] + BLANK + ln[m.end(1):]
                blanks += 1
    return "\n".join(out) + "\n", blanks


def make(code):
    sk, n = skeleton(code)
    return [
        {"title": "提示一：需要用到哪些程式", "body": syntax_hint(code), "code": None},
        {"title": "提示二：挖空的程式骨架", "body": f"把 {BLANK} 換成正確的內容（共 {sk.count(BLANK)} 個空格）。這只是其中一種寫法，也可以用自己的方式完成。", "code": sk},
    ]


def main(paths):
    for p in paths:
        data = json.load(open(p, encoding="utf-8"))
        weak = []
        for q in data["questions"]:
            sol = q.get("solution", {}).get("code")
            if not sol:
                continue
            q["hints"] = make(sol)
            if q["hints"][1]["code"].count(BLANK) < 2:
                weak.append(q["code"])
        json.dump(data, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(f"✓ {p}：{len(data['questions'])} 題加上提示" + (f"（空格較少：{', '.join(weak)}）" if weak else ""))
        # 另存一份只有提示的檔案（不含解答），資料庫沒有提示時前端會用它
        import os
        hp = os.path.join(os.path.dirname(p), "hints.json")
        allh = json.load(open(hp, encoding="utf-8")) if os.path.exists(hp) else {}
        for q in data["questions"]:
            if q.get("hints"):
                allh[q["code"]] = q["hints"]
        json.dump(dict(sorted(allh.items())), open(hp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main(sys.argv[1:])
