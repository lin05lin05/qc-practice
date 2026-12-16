"""TQC ヒント（make_hints.py が作る中国語）を日本語に置き換える対照表"""
import re

BUILTIN = {
    "input": "`input()` で 1 行読み込む（読み込んだ値は文字列）",
    "int": "`int()` で文字列を整数に変換",
    "float": "`float()` で文字列を浮動小数点数に変換",
    "str": "`str()` で文字列に変換",
    "eval": "`eval()` で文字列を式として計算",
    "print": "`print()` で結果を出力",
    "range": "`range()` で数の並びを作る（for ループとよく組み合わせる）",
    "len": "`len()` で長さ（個数）を取得",
    "sum": "`sum()` で合計",
    "max": "`max()` で最大値を求める",
    "min": "`min()` で最小値を求める",
    "abs": "`abs()` で絶対値",
    "round": "`round()` で四捨五入",
    "sorted": "`sorted()` で並べ替えた新しいリストを返す",
    "list": "`list()` でリストを作る",
    "dict": "`dict()` で辞書を作る",
    "set": "`set()` で集合を作る（重複は自動で除かれる）",
    "tuple": "`tuple()` でタプルを作る",
    "map": "`map()` で各要素に同じ関数を適用",
    "open": "`open()` でファイルを開く",
    "ord": "`ord()` で文字のコードを取得",
    "chr": "`chr()` でコードから文字を取得",
    "divmod": "`divmod()` で商と余りを同時に取得",
    "pow": "`pow()` でべき乗",
    "enumerate": "`enumerate()` でインデックスと要素を同時に取得",
    "zip": "`zip()` で複数の並びを 1 対 1 に組み合わせる",
    "format": "`format()` で数値の書式を整える",
    "bin": "`bin()` で 2 進数の文字列に変換",
    "hex": "`hex()` で 16 進数の文字列に変換",
    "oct": "`oct()` で 8 進数の文字列に変換",
    "reversed": "`reversed()` で順序を反転",
    "isinstance": "`isinstance()` で型を判定",
}
METHOD = {
    "format": "文字列の `.format()` で書式付き出力",
    "split": "`.split()` で文字列を分割してリストにする",
    "strip": "`.strip()` で前後の空白や改行を取り除く",
    "rstrip": "`.rstrip()` で右側の空白や改行を取り除く",
    "join": "`.join()` でリストをつないで文字列にする",
    "append": "`.append()` でリストの末尾に要素を追加",
    "insert": "`.insert()` で指定位置に要素を挿入",
    "remove": "`.remove()` で値を指定して要素を削除",
    "pop": "`.pop()` で要素を取り出して削除",
    "sort": "`.sort()` でリストをその場で並べ替え",
    "reverse": "`.reverse()` でリストをその場で反転",
    "index": "`.index()` で要素の位置を探す",
    "count": "`.count()` で出現回数を数える",
    "upper": "`.upper()` で大文字に変換",
    "lower": "`.lower()` で小文字に変換",
    "title": "`.title()` で各単語の先頭を大文字に",
    "swapcase": "`.swapcase()` で大文字と小文字を入れ替える",
    "replace": "`.replace()` で文字を置き換える",
    "find": "`.find()` で部分文字列の位置を探す",
    "startswith": "`.startswith()` で先頭を判定",
    "endswith": "`.endswith()` で末尾を判定",
    "isdigit": "`.isdigit()` ですべて数字かを判定",
    "isalpha": "`.isalpha()` ですべて英字かを判定",
    "read": "`.read()` でファイル全体を読み込む",
    "readline": "`.readline()` で 1 行読み込む",
    "readlines": "`.readlines()` ですべての行をリストとして読み込む",
    "write": "`.write()` でファイルに書き込む",
    "keys": "辞書の `.keys()` ですべてのキーを取得",
    "values": "辞書の `.values()` ですべての値を取得",
    "items": "辞書の `.items()` でキーと値を同時に取得",
    "get": "辞書の `.get()` で安全に値を取得",
    "add": "集合の `.add()` で要素を追加",
    "union": "集合の `.union()` で和集合",
    "intersection": "集合の `.intersection()` で積集合",
    "difference": "集合の `.difference()` で差集合",
    "symmetric_difference": "集合の `.symmetric_difference()` で対称差",
    "issubset": "集合の `.issubset()` で部分集合かを判定",
    "issuperset": "集合の `.issuperset()` で上位集合かを判定",
    "close": "`.close()` でファイルを閉じる",
    "seek": "`.seek()` でファイルの読み込み位置を移動",
    "center": "`.center()` で中央揃え",
    "ljust": "`.ljust()` で左揃え",
    "rjust": "`.rjust()` で右揃え",
    "zfill": "`.zfill()` で先頭を 0 で埋める",
}
FEATS = {
    "`for` 迴圈逐一處理": "`for` ループで 1 つずつ処理",
    "`while` 迴圈重複執行，記得設定結束條件": "`while` ループで繰り返す（終了条件を忘れずに）",
    "`if / elif / else` 依條件判斷": "`if / elif / else` で条件分岐",
    "`break` 提早跳出迴圈": "`break` でループを途中で抜ける",
    "`continue` 跳過這一圈": "`continue` で今回の繰り返しを飛ばす",
    "`def` 自訂函式，並用 `return` 回傳結果": "`def` で関数を定義し、`return` で結果を返す",
    "`try / except` 處理可能發生的錯誤": "`try / except` で起こりうるエラーを処理",
    "`with open(...) as f:` 開啟檔案，結束時自動關閉": "`with open(...) as f:` でファイルを開く（終わると自動で閉じる）",
    "串列生成式 `[運算 for 變數 in 序列]`": "リスト内包表記 `[式 for 変数 in 並び]`",
    "`lambda` 簡短的匿名函式": "`lambda` で短い無名関数",
    "f-string `f\"...{變數}...\"` 格式化輸出": "f-string `f\"...{変数}...\"` で書式付き出力",
    "`%` 格式化字串": "`%` で文字列の書式を整える",
    "切片 `[開始:結束:間隔]` 取出一段": "スライス `[開始:終了:間隔]` で一部を取り出す",
}
PREFIX = {
    "讀入資料：": "データの読み込み：",
    "流程控制與語法：": "制御フローと構文：",
    "會用到的函式／方法：": "使う関数／メソッド：",
    "輸出：": "出力：",
}


def _pairs():
    import importlib.util
    import os
    spec = importlib.util.spec_from_file_location("mh", os.path.join(os.path.dirname(__file__), "..", "make_hints.py"))
    mh = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mh)
    pairs = []
    for k, v in mh.BUILTIN.items():
        if k in BUILTIN:
            pairs.append((v, BUILTIN[k]))
    for k, v in mh.METHOD.items():
        if k in METHOD:
            pairs.append((v, METHOD[k]))
    pairs += list(FEATS.items()) + list(PREFIX.items())
    return sorted(pairs, key=lambda p: -len(p[0]))


PAIRS = None


def spec_note(m):
    """`{:>5s}` 代表寬度 5、靠右 → 日本語"""
    word = {"靠左": "左揃え", "靠右": "右揃え", "置中": "中央揃え", "百分比": "パーセント", "整數": "整数", "浮點數": "浮動小数点数", "字串": "文字列"}
    parts = []
    for p in m.group(2).split("、"):
        if p.startswith("寬度 "):
            parts.append("幅 " + p[3:])
        elif p.startswith("小數 "):
            parts.append("小数 " + p[3:-2] + " 桁")
        else:
            parts.append(word.get(p, p))
    return f"{m.group(1)} は" + "・".join(parts)


def body(text):
    global PAIRS
    PAIRS = PAIRS or _pairs()
    for zh, ja in PAIRS:
        text = text.replace(zh, ja)
    text = re.sub(r"匯入模組 (`[^`]+`)", r"モジュール \1 をインポート", text)
    text = re.sub(r"(`[^`]+`) 代表([^；\n]+)", spec_note, text)
    m = re.match(r"^把 (\S+) 換成正確的內容（共 (\d+) 個空格）。這只是其中一種寫法，也可以用自己的方式完成。$", text)
    if m:
        text = f"{m.group(1)} を正しい内容に置き換えてください（空欄は全部で {m.group(2)} 個）。これは書き方の一例です。自分のやり方で完成させてもかまいません。"
    return text.replace("；", "；")


TITLES = {"提示一：需要用到哪些程式": "ヒント 1：使うプログラム", "提示二：挖空的程式骨架": "ヒント 2：穴あきのコードの骨組み"}
