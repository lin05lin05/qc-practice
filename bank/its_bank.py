"""ITS Python 觀念選擇題（原創題目，依 ITS Python 官方考試目標分類）
執行：python3 its_bank.py ../web/public/bank/its.json
- OUT(...)：選項是「執行結果」，驗證程式會真的執行 code，確認正解選項 == 實際輸出
- 單選 answer=[i]；多選 answer=[i, j]（題目會標示選幾項）
"""
import contextlib
import io
import json
import sys

DOMAINS = {
    1: "資料型別與運算子",
    2: "流程控制：判斷與迴圈",
    3: "輸入與輸出",
    4: "程式文件與結構",
    5: "除錯與例外處理",
    6: "模組與工具",
}

SECTIONS = []   # (code, domain, title)
QUESTIONS = []  # dict


def section(code, domain, title):
    SECTIONS.append((code, domain, title))


def OUT(s):
    """執行結果類選項：用 ``` 包起來，前端顯示成等寬字"""
    return f"```{s}```"


def q(stem, options, answer, explanation, code=None, verify=False, sec=None, exam_only=False):
    sec = sec or SECTIONS[-1][0]
    n = sum(1 for x in QUESTIONS if x["section_code"] == sec and x.get("exam_only") == exam_only) + 1
    QUESTIONS.append({
        "section_code": sec, "code": f"{sec}-X{n}" if exam_only else f"{sec}-{n:02d}", "sort_order": (100 + n) if exam_only else n,
        "exam_only": exam_only,
        "qtype": "multi" if len(answer) > 1 else "single",
        "stem": stem, "code_snippet": code, "options": options, "answer": answer,
        "explanation": explanation, "verify": verify,
    })


# ════════════════════════ 1 資料型別與運算子 ════════════════════════
section("1-1", 1, "判斷變數的資料型別")
q("執行下列程式後，變數 x 的資料型別是？", ["int", "float", "str", "bool"], [1],
  "`/` 是「真除法」，結果一定是 float，即使剛好整除（10 / 2 得到 5.0）。", code="x = 10 / 2")
q("下列程式會輸出什麼？", [OUT("<class 'int'>"), OUT("<class 'float'>"), OUT("<class 'str'>"), OUT("<class 'bool'>")], [2],
  "用引號包起來的都是字串，即使內容看起來像數字。", code='n = "2026"\nprint(type(n))', verify=True)
q("下列程式會輸出什麼？", [OUT("<class 'int'>"), OUT("<class 'float'>"), OUT("<class 'bool'>"), OUT("<class 'NoneType'>")], [2],
  "比較運算 `==`、`>` 等的結果是布林值 True 或 False，型別為 bool。", code="ok = 3 > 2\nprint(type(ok))", verify=True)
q("下列哪兩個運算式的結果是 int？（選兩項）", ["`7 // 2`", "`7 / 2`", "`int(\"7\") * 2`", "`7 * 1.0`", "`str(7)`"], [0, 2],
  "`//` 兩個 int 相除取整數商仍是 int；`int(\"7\")` 轉成整數再乘 2 也是 int。`/` 與乘上 1.0 都會得到 float，`str()` 得到字串。")
q("執行下列程式後，變數 y 的型別與值為何？", ["int，值為 7", "float，值為 7.0", "str，值為 '34'", "會發生錯誤"], [1],
  "int 和 float 一起運算時，結果會自動變成 float。", code="y = 3 + 4.0")
q("下列程式會輸出什麼？", [OUT("True"), OUT("False"), OUT("1"), OUT("TypeError")], [0],
  "bool 是 int 的子類別，True 可以當成 1 參與運算，所以 `True + True` 是 2，型別是 int。", code="print(type(True + True) is int)", verify=True)
q("關於 Python 變數，下列敘述何者正確？", ["變數宣告時必須指定型別", "同一個變數可以先存整數、之後改存字串",
                                   "變數名稱可以用數字開頭", "`True` 可以當作變數名稱"], [1],
  "Python 是動態型別，變數只是名字，可以重新指向不同型別的值。變數名稱不能用數字開頭，也不能用關鍵字 True。")

section("1-2", 1, "型別轉換、索引與切片")
q("下列程式會輸出什麼？", [OUT("Pyt"), OUT("Pyth"), OUT("yth"), OUT("ytho")], [0],
  "切片 `s[a:b]` 取索引 a 到 b-1；`s[:3]` 就是索引 0、1、2。", code='s = "Python"\nprint(s[:3])', verify=True)
q("下列程式會輸出什麼？", [OUT("n"), OUT("o"), OUT("P"), OUT("IndexError")], [1],
  "負數索引從尾端算起：-1 是最後一個字元 n，-2 是 o。", code='s = "Python"\nprint(s[-2])', verify=True)
q("下列程式會輸出什麼？", [OUT("nohtyP"), OUT("Python"), OUT("Pto"), OUT("nhy")], [0],
  "步長 -1 代表從尾巴往前取，`[::-1]` 是反轉字串的常見寫法。", code='s = "Python"\nprint(s[::-1])', verify=True)
q("下列程式會輸出什麼？", [OUT("[2, 4]"), OUT("[1, 3, 5]"), OUT("[2, 3, 4]"), OUT("[1, 3]")], [1],
  "`[::2]` 從索引 0 開始，每隔一個取一個：索引 0、2、4。", code="nums = [1, 2, 3, 4, 5]\nprint(nums[::2])", verify=True)
q("執行 `int(\"3.5\")` 會發生什麼事？", ["得到 3", "得到 4", "得到 3.5", "發生 ValueError"], [3],
  "`int()` 只能直接轉換「整數樣子」的字串；含小數點的字串要先 `float(\"3.5\")` 再 `int()`，結果才是 3。")
q("下列程式會輸出什麼？", [OUT("[1, 2, 3, 4]"), OUT("[1, 2, 3, [4]]"), OUT("[4, 1, 2, 3]"), OUT("[1, 2, 4]")], [0],
  "`append()` 把一個元素加到串列尾端。", code="a = [1, 2, 3]\na.append(4)\nprint(a)", verify=True)
q("下列程式會輸出什麼？", [OUT("[10, 30]"), OUT("[20, 30]"), OUT("[10, 20]"), OUT("[30]")], [0],
  "`remove(20)` 移除第一個值等於 20 的元素（依值刪除，不是依索引）。", code="a = [10, 20, 30]\na.remove(20)\nprint(a)", verify=True)
q("下列哪兩個寫法可以把字串 \"42\" 變成可以做加法的數值？（選兩項）", ["`int(\"42\")`", "`float(\"42\")`", "`str(\"42\")`", "`\"42\" + 0`", "`list(\"42\")`"], [0, 1],
  "`int()`、`float()` 都能把數字字串轉成數值；`\"42\" + 0` 會發生 TypeError，`list(\"42\")` 得到 ['4', '2']。")

section("1-3", 1, "運算子的優先順序")
q("下列程式會輸出什麼？", [OUT("20"), OUT("14"), OUT("16"), OUT("11")], [1],
  "乘法優先於加法：2 + 3 * 4 = 2 + 12 = 14。", code="print(2 + 3 * 4)", verify=True)
q("下列程式會輸出什麼？", [OUT("64"), OUT("512"), OUT("36"), OUT("12")], [1],
  "次方 `**` 是「右結合」：2 ** 3 ** 2 = 2 ** (3 ** 2) = 2 ** 9 = 512。", code="print(2 ** 3 ** 2)", verify=True)
q("下列程式會輸出什麼？", [OUT("9"), OUT("-9"), OUT("0.111"), OUT("TypeError")], [1],
  "次方的優先順序比負號高：-3 ** 2 = -(3 ** 2) = -9。要得到 9 必須寫成 (-3) ** 2。", code="print(-3 ** 2)", verify=True)
q("下列程式會輸出什麼？", [OUT("True"), OUT("False"), OUT("None"), OUT("SyntaxError")], [0],
  "優先順序是 not > and > or：先算 `not False` = True，再算 `False and True` = False，最後 `True or False` = True。",
  code="print(True or False and not False)", verify=True)
q("下列程式會輸出什麼？", [OUT("2.0"), OUT("8.0"), OUT("4.5"), OUT("2")], [0],
  "括號最優先：先算 10 - 4 = 6，再算 6 / 3 = 2.0（`/` 的結果一定是 float）。",
  code="print((10 - 4) / 3)", verify=True)
q("下列程式會輸出什麼？", [OUT("1"), OUT("2"), OUT("3"), OUT("0")], [0],
  "括號內先算：5 % 3 = 2，再算 17 % 2 = 1。",
  code="print(17 % (5 % 3))", verify=True)

section("1-4", 1, "選擇適當的運算子")
q("想判斷整數 n 是不是偶數，下列哪個條件正確？", ["`n / 2 == 0`", "`n % 2 == 0`", "`n // 2 == 0`", "`n ** 2 == 0`"], [1],
  "`%` 取餘數，偶數除以 2 餘數為 0。")
q("下列程式會輸出什麼？", [OUT("True"), OUT("False"), OUT("[1, 2]"), OUT("TypeError")], [1],
  "`is` 比較兩個變數是不是「同一個物件」；a 和 b 雖然內容相同（`a == b` 為 True），但是兩個不同的串列。",
  code="a = [1, 2]\nb = [1, 2]\nprint(a is b)", verify=True)
q("想檢查字元 \"@\" 有沒有出現在字串 email 中，最適合的寫法是？", ["`\"@\" == email`", "`\"@\" in email`", "`\"@\" is email`", "`email.has(\"@\")`"], [1],
  "`in` 是成員運算子，可檢查子字串或元素是否存在；字串沒有 has() 方法。")
q("執行下列程式後 x 的值是？", ["5", "15", "50", "3"], [1],
  "`x += 10` 等同 `x = x + 10`。", code="x = 5\nx += 10")
q("下列程式會輸出什麼？", [OUT("3 1"), OUT("3.4 1"), OUT("3 2"), OUT("4 1")], [0],
  "`//` 取整數商，`%` 取餘數：13 // 4 = 3，13 % 4 = 1。", code="print(13 // 4, 13 % 4)", verify=True)
q("想判斷 age 是否介於 13 到 18 之間（含兩端），下列哪兩個寫法正確？（選兩項）",
  ["`13 <= age <= 18`", "`age >= 13 and age <= 18`", "`age >= 13 or age <= 18`", "`13 < age < 18`", "`not age < 13 or age > 18`"], [0, 1],
  "Python 支援連鎖比較 `13 <= age <= 18`，與用 and 連接兩個條件相同。用 or 會讓幾乎所有數字都成立。")
q("下列程式會輸出什麼？", [OUT("True"), OUT("False"), OUT("1"), OUT("None")], [1],
  "`!=` 是「不等於」：5 != 5 為 False。", code="print(5 != 5)", verify=True)

# ════════════════════════ 2 流程控制 ════════════════════════
section("2-1", 2, "if / elif / else 判斷")
q("下列程式會輸出什麼？", [OUT("A"), OUT("B"), OUT("C"), OUT("D")], [1],
  "條件由上往下檢查，第一個成立的就執行並跳過其餘：85 >= 90 不成立，85 >= 80 成立，輸出 B。",
  code='score = 85\nif score >= 90:\n    print("A")\nelif score >= 80:\n    print("B")\nelif score >= 70:\n    print("C")\nelse:\n    print("D")', verify=True)
q("下列程式會輸出什麼？", [OUT("big"), OUT("big\neven"), OUT("even"), OUT("（什麼都不輸出）")], [1],
  "兩個獨立的 if 會各自判斷，兩個都成立就兩個都輸出。",
  code='n = 12\nif n > 10:\n    print("big")\nif n % 2 == 0:\n    print("even")', verify=True)
q("下列程式會輸出什麼？", [OUT("x"), OUT("y"), OUT("z"), OUT("x\nz")], [2],
  "a > 0 成立進入外層 if；內層 b > 0 不成立，所以執行內層的 else，輸出 z。",
  code='a, b = 3, -1\nif a > 0:\n    if b > 0:\n        print("x")\n    else:\n        print("z")\nelse:\n    print("y")', verify=True)
q("下列哪一個值放在 `if value:` 中會被當成 True？", ["`0`", "`\"\"`（空字串）", "`[]`（空串列）", "`\"0\"`"], [3],
  "0、空字串、空串列、None 都視為 False；\"0\" 是一個非空字串，所以是 True。")
q("下列程式會輸出什麼？", [OUT("open"), OUT("closed"), OUT("True"), OUT("SyntaxError")], [0],
  "這是條件運算式（三元運算）：`值1 if 條件 else 值2`，條件成立取值1。",
  code='hour = 10\nprint("open" if 9 <= hour < 18 else "closed")', verify=True)
q("以下程式要在年齡未滿 12 歲或 65 歲以上時印出「優待票」，空格應填入？", ["`age < 12 and age >= 65`", "`age < 12 or age >= 65`", "`not age < 12`", "`12 <= age < 65`"], [1],
  "兩種情況「任一成立」就優待，要用 or；and 要求同時成立，不可能發生。", code='if ______:\n    print("優待票")')
q("下列程式有什麼問題？", ["沒有問題，會輸出 yes", "缺少 else 會出錯", "`=` 應該改成 `==`，否則會發生 SyntaxError", "if 後面不能放數字"], [2],
  "`=` 是指定，`==` 才是比較；在 if 條件中寫 `=` 是語法錯誤。", code='x = 5\nif x = 5:\n    print("yes")')

section("2-2", 2, "while / for 迴圈")
q("下列程式會輸出什麼？", [OUT("0 1 2 3 4"), OUT("1 2 3 4 5"), OUT("0 1 2 3 4 5"), OUT("1 2 3 4")], [0],
  "`range(5)` 產生 0、1、2、3、4，不包含 5。",
  code='print(" ".join(str(i) for i in range(5)))', verify=True)
q("下列程式會輸出什麼？", [OUT("[2, 5, 8]"), OUT("[2, 5, 8, 11]"), OUT("[2, 4, 6, 8]"), OUT("[5, 8, 11]")], [0],
  "`range(start, stop, step)`：從 2 開始每次加 3，不包含 11。", code="print(list(range(2, 11, 3)))", verify=True)
q("下列程式會輸出什麼？", [OUT("10"), OUT("15"), OUT("6"), OUT("5")], [0],
  "迴圈加總 1+2+3+4 = 10（range(1, 5) 不含 5）。", code="total = 0\nfor i in range(1, 5):\n    total += i\nprint(total)", verify=True)
q("下列程式會輸出什麼？", [OUT("1\n2"), OUT("1\n2\n3"), OUT("1\n2\n4\n5"), OUT("1\n2\n3\n4\n5")], [0],
  "遇到 3 時執行 break，整個迴圈立刻結束，所以只印出 1、2。",
  code="for n in [1, 2, 3, 4, 5]:\n    if n == 3:\n        break\n    print(n)", verify=True)
q("下列程式會輸出什麼？", [OUT("1\n2"), OUT("1\n2\n4\n5"), OUT("3"), OUT("1\n2\n3\n4\n5")], [1],
  "continue 只跳過「這一圈」剩下的程式，直接進入下一圈，所以只有 3 沒印。",
  code="for n in [1, 2, 3, 4, 5]:\n    if n == 3:\n        continue\n    print(n)", verify=True)
q("下列程式會輸出什麼？", [OUT("3"), OUT("4"), OUT("5"), OUT("無窮迴圈")], [1],
  "n 依序變成 10 → 5 → 2 → 1 → 0，共執行 4 次後 n > 0 不成立而停止。",
  code="n = 10\ncount = 0\nwhile n > 0:\n    n //= 2\n    count += 1\nprint(count)", verify=True)
q("下列程式共會印出幾個 *？", ["3", "5", "6", "9"], [2],
  "外層 i = 0、1、2；內層執行 i + 1 次：1 + 2 + 3 = 6。", code='for i in range(3):\n    for j in range(i + 1):\n        print("*", end="")')
q("關於 `pass` 敘述，下列何者正確？", ["會讓迴圈立即結束", "會跳到下一圈", "什麼都不做，用來佔位讓語法完整", "會讓函式回傳 None 並結束"], [2],
  "pass 是空敘述，當語法上需要一行程式、但還不想寫內容時使用。")
q("下列程式會輸出什麼？", [OUT("found"), OUT("not found"), OUT("found\nnot found"), OUT("（什麼都不輸出）")], [1],
  "for 迴圈的 else 會在迴圈「沒有被 break 中斷、正常跑完」時執行。這裡沒找到 7，迴圈正常結束，執行 else。",
  code='for x in [1, 3, 5]:\n    if x == 7:\n        print("found")\n        break\nelse:\n    print("not found")', verify=True)

# ════════════════════════ 3 輸入與輸出 ════════════════════════
section("3-1", 3, "檔案的讀取與寫入")
q("想在檔案 log.txt 的最後面加上新內容、保留原本的內容，應使用哪個模式？", ["`\"r\"`", "`\"w\"`", "`\"a\"`", "`\"x\"`"], [2],
  "a（append）會把游標放在檔案結尾；w 會先清空檔案，r 只能讀，x 只在檔案不存在時建立新檔。")
q("用 `open(\"data.txt\", \"r\")` 開啟一個不存在的檔案，會發生什麼事？", ["自動建立空檔案", "回傳 None", "發生 FileNotFoundError", "發生 PermissionError"], [2],
  "讀取模式不會建立檔案，找不到檔案會引發 FileNotFoundError。")
q("使用 `with open(...) as f:` 的主要好處是？", ["讀檔速度比較快", "區塊結束時會自動關閉檔案，即使中途發生例外", "可以同時讀和寫", "檔案會自動備份"], [1],
  "with 敘述（context manager）離開區塊時會自動呼叫 f.close()。")
q("檔案 a.txt 的內容有三行：apple、banana、cherry。下列程式會輸出什麼？", [OUT("3"), OUT("1"), OUT("apple"), OUT("19")], [0],
  "readlines() 回傳串列，每一行是一個元素，所以長度是 3。",
  code='with open("a.txt", "w") as f:\n    f.write("apple\\nbanana\\ncherry\\n")\nwith open("a.txt") as f:\n    print(len(f.readlines()))', verify=True)
q("下列程式執行後，b.txt 的內容是？", [OUT("Hi"), OUT("Hello\nHi"), OUT("HelloHi"), OUT("Hello")], [0],
  "第二次用 w 模式開啟時，原內容會先被清空，只剩最後寫入的 Hi。",
  code='with open("b.txt", "w") as f:\n    f.write("Hello")\nwith open("b.txt", "w") as f:\n    f.write("Hi")\nprint(open("b.txt").read())', verify=True)
q("想在刪除檔案前先確認它存在，下列哪兩個寫法正確？（選兩項）",
  ["`os.path.exists(\"x.txt\")`", "`os.path.isfile(\"x.txt\")`", "`os.exists(\"x.txt\")`", "`open(\"x.txt\").exists()`", "`os.remove(\"x.txt\") == True`"], [0, 1],
  "os.path.exists() 檢查路徑是否存在，os.path.isfile() 檢查是否為存在的檔案；刪除檔案用 os.remove()。")
q("下列程式會輸出什麼？", [OUT("['3', '5']"), OUT("8"), OUT("35"), OUT("[3, 5]")], [1],
  "逐行讀出的是字串，要先 strip() 去掉換行再轉 int 才能相加：3 + 5 = 8。",
  code='with open("n.txt", "w") as f:\n    f.write("3\\n5\\n")\ntotal = 0\nwith open("n.txt") as f:\n    for line in f:\n        total += int(line.strip())\nprint(total)', verify=True)

section("3-2", 3, "主控台輸入輸出與格式化")
q("`input()` 讀進來的資料型別是？", ["int", "float", "str", "依使用者輸入而定"], [2],
  "input() 一律回傳字串，需要數字時要自己用 int() 或 float() 轉換。")
q("下列程式會輸出什麼？", [OUT("3.14"), OUT("3.142"), OUT("3.1416"), OUT("3")], [0],
  "`:.2f` 代表保留兩位小數（四捨五入）。", code="pi = 3.14159\nprint(f\"{pi:.2f}\")", verify=True)
q("下列程式會輸出什麼？", [OUT("a-b-c"), OUT("a b c"), OUT("abc"), OUT("a-b-c-")], [0],
  "`sep` 參數決定多個值之間的分隔字。", code='print("a", "b", "c", sep="-")', verify=True)
q("下列程式會輸出什麼？（· 代表空白）", [OUT("···42"), OUT("42···"), OUT("·42·"), OUT("00042")], [0],
  "`:>5` 代表寬度 5、靠右對齊；這裡把空白換成 · 方便觀察。", code='print(f"{42:>5}".replace(" ", "·"))', verify=True)
q("下列程式會輸出什麼？", [OUT("Amy is 12 years old"), OUT("{name} is {age} years old"), OUT("Amy is age years old"), OUT("TypeError")], [0],
  "`str.format()` 依序把參數放進 {} 中；具名參數放進同名的 {name}。",
  code='print("{name} is {age} years old".format(name="Amy", age=12))', verify=True)
q("下列程式會輸出幾行？", ["1 行", "2 行", "3 行", "0 行"], [0],
  "第一個 print 用 end=\"\" 結尾不換行，第二個接在同一行，最後才換行，所以共 1 行（AB）。", code='print("A", end="")\nprint("B")')
q("執行 `python app.py red 5` 時，在 app.py 中取得 \"red\" 的寫法是？", ["`sys.argv[0]`", "`sys.argv[1]`", "`sys.argv[2]`", "`input(1)`"], [1],
  "sys.argv[0] 是程式檔名本身，之後的參數依序是 argv[1]、argv[2]，而且都是字串。")
q("下列哪兩個寫法會輸出 `Total: 1,234.50`？（選兩項）",
  ["`print(f\"Total: {1234.5:,.2f}\")`", "`print(\"Total: {:,.2f}\".format(1234.5))`", "`print(\"Total:\", 1234.5)`", "`print(f\"Total: {1234.5:.2}\")`", "`print(\"Total: %d\" % 1234.5)`"], [0, 1],
  "`,` 加上千分位、`.2f` 保留兩位小數；f-string 與 format() 的格式規則相同。")

# ════════════════════════ 4 程式文件與結構 ════════════════════════
section("4-1", 4, "註解與說明文件")
q("在 Python 中，單行註解以哪個符號開頭？", ["`//`", "`#`", "`--`", "`/*`"], [1], "# 之後到行尾都是註解，不會被執行。")
q("下列關於 docstring 的敘述，何者正確？", ["寫在函式的最後一行", "是函式定義下方第一個用三引號包住的字串", "會被當成程式碼執行並印出", "只能用單引號"], [1],
  "docstring 放在 def 下一行，以三引號包住，可用 help() 或 `函式.__doc__` 讀取。")
q("下列程式會輸出什麼？", [OUT("回傳兩數相加的結果"), OUT("None"), OUT("add"), OUT("3")], [0],
  "`__doc__` 屬性就是 docstring 的內容。", code='def add(a, b):\n    """回傳兩數相加的結果"""\n    return a + b\nprint(add.__doc__)', verify=True)
q("想查看模組或函式的說明文件，可以使用下列哪兩種方式？（選兩項）", ["`help(函式名)`", "`python -m pydoc 模組名`", "`print(函式名)`", "`dir.doc(函式名)`", "`#help`"], [0, 1],
  "help() 在互動環境中顯示說明；pydoc 工具可在命令列產生說明文件。")
q("下列程式會輸出什麼？", [OUT("1"), OUT("2"), OUT("3"), OUT("SyntaxError")], [1],
  "第三行以 # 開頭，是註解不會執行；x 最後一次被指定的值是 2。",
  code="x = 1\nx = 2\n# x = 3\nprint(x)", verify=True)
q("關於撰寫註解，下列何者是比較好的習慣？", ["每一行都加註解，越多越好", "說明「為什麼」這樣寫，而不是重複程式本身在做什麼", "把不用的程式碼都留著用註解包起來", "註解只能用英文"], [1],
  "好的註解補充程式碼看不出來的意圖與原因；過多重複性的註解反而難以維護。")

section("4-2", 4, "函式的定義與呼叫")
q("下列程式會輸出什麼？", [OUT("Hi, Tom"), OUT("Hello, Tom"), OUT("Hello, name"), OUT("TypeError")], [1],
  "沒有傳入 greeting 時使用預設值 \"Hello\"。", code='def greet(name, greeting="Hello"):\n    return f"{greeting}, {name}"\nprint(greet("Tom"))', verify=True)
q("下列程式會輸出什麼？", [OUT("None"), OUT("6"), OUT("0"), OUT("（什麼都不輸出）")], [0],
  "函式沒有 return 敘述時，回傳值是 None。函式內只是計算，沒有回傳。", code="def calc(x):\n    y = x * 2\nprint(calc(3))", verify=True)
q("下列程式會輸出什麼？", [OUT("2 3"), OUT("(2, 3)"), OUT("5"), OUT("[2, 3]")], [0],
  "函式可以用逗號回傳多個值（其實是一個 tuple），並一次指定給兩個變數。",
  code="def divmod2(a, b):\n    return a // b, a % b\nq, r = divmod2(11, 4)\nprint(q, r)", verify=True)
q("下列哪一個函式定義會發生 SyntaxError？", ["`def f(a, b=1):`", "`def f(a=1, b):`", "`def f(*args):`", "`def f(a, *, b):`"], [1],
  "有預設值的參數必須放在沒有預設值的參數後面。")
q("下列程式會輸出什麼？", [OUT("10"), OUT("5"), OUT("15"), OUT("UnboundLocalError")], [1],
  "函式內的 x 是區域變數，指定新值不影響全域的 x。", code="x = 5\ndef change():\n    x = 10\nchange()\nprint(x)", verify=True)
q("下列程式會輸出什麼？", [OUT("6"), OUT("(1, 2, 3)"), OUT("3"), OUT("TypeError")], [0],
  "`*nums` 收集任意數量的位置參數成為 tuple，sum 加總為 6。", code="def total(*nums):\n    return sum(nums)\nprint(total(1, 2, 3))", verify=True)
q("下列程式會輸出什麼？", [OUT("3"), OUT("1"), OUT("TypeError"), OUT("-1")], [3],
  "使用關鍵字參數時可以不照順序：a=1、b=2，所以 1 - 2 = -1。", code="def sub(a, b):\n    return a - b\nprint(sub(b=2, a=1))", verify=True)
q("關於 return，下列哪兩項敘述正確？（選兩項）", ["執行到 return 時函式立即結束", "一個函式只能寫一個 return", "return 後面可以不接任何值", "return 會把結果印在螢幕上", "沒有 return 的函式不能被呼叫"], [0, 2],
  "return 會結束函式並把值交回呼叫端；單獨寫 return 等於回傳 None。印出結果要用 print。")

# ════════════════════════ 5 除錯與例外處理 ════════════════════════
section("5-1", 5, "找出並修正錯誤")
q("下列程式執行時會發生哪一種錯誤？", ["SyntaxError", "TypeError", "NameError", "ValueError"], [1],
  "字串和整數不能直接用 + 相加，應寫成 `\"Age: \" + str(12)` 或用 f-string。", code='print("Age: " + 12)')
q("下列程式執行時會發生哪一種錯誤？", ["IndexError", "KeyError", "NameError", "ZeroDivisionError"], [0],
  "串列只有 3 個元素，合法索引是 0~2，索引 3 超出範圍。", code="a = [1, 2, 3]\nprint(a[3])")
q("下列程式執行時會發生哪一種錯誤？", ["SyntaxError", "NameError", "TypeError", "AttributeError"], [1],
  "變數名稱有大小寫之分，Total 和 total 是不同的名字，Total 沒有定義過。", code="total = 10\nprint(Total)")
q("下列程式想計算 1 到 10 的總和，卻得到 45。這屬於哪種錯誤、該怎麼改？",
  ["語法錯誤，加上冒號", "邏輯錯誤，改成 range(1, 11)", "執行期錯誤，改成 while", "沒有錯誤，1 到 10 總和就是 45"], [1],
  "程式能執行但結果不對是邏輯錯誤；range(1, 10) 不包含 10，應改成 range(1, 11)。",
  code="s = 0\nfor i in range(1, 10):\n    s += i\nprint(s)")
q("下列哪兩個程式片段會產生 SyntaxError？（選兩項）", ["`if x > 3 print(x)`", "`print(\"hi\"`", "`x = int(\"abc\")`", "`[1, 2][5]`", "`10 / 0`"], [0, 1],
  "缺少冒號、括號沒成對都是語法錯誤，程式根本無法開始執行；其他三個是執行時才發生的錯誤。")
q("下列程式執行時會發生哪一種錯誤？", ["KeyError", "IndexError", "ValueError", "TypeError"], [0],
  "字典沒有 \"c\" 這個鍵；想安全取值可用 `d.get(\"c\")`。", code='d = {"a": 1, "b": 2}\nprint(d["c"])')

section("5-2", 5, "例外處理 try / except")
q("使用者輸入 abc 時，下列程式會輸出什麼？", [OUT("請輸入數字"), OUT("abc"), OUT("0"), OUT("ValueError")], [0],
  "int(\"abc\") 引發 ValueError，被 except 接住並印出提示。",
  code='s = "abc"\ntry:\n    n = int(s)\n    print(n)\nexcept ValueError:\n    print("請輸入數字")', verify=True)
q("下列程式會輸出什麼？", [OUT("A\nC"), OUT("A\nB\nC"), OUT("B\nC"), OUT("A\nB")], [0],
  "沒有發生例外時會執行 else，而 finally 無論如何都會執行；except 區塊不會執行。",
  code='try:\n    x = 1\nexcept Exception:\n    print("B")\nelse:\n    print("A")\nfinally:\n    print("C")', verify=True)
q("下列程式會輸出什麼？", [OUT("zero"), OUT("value"), OUT("other"), OUT("zero\nother")], [0],
  "10 / 0 引發 ZeroDivisionError，對應第一個 except；只會執行第一個符合的 except。",
  code='try:\n    print(10 / 0)\nexcept ZeroDivisionError:\n    print("zero")\nexcept ValueError:\n    print("value")\nexcept Exception:\n    print("other")', verify=True)
q("關於 finally 區塊，下列何者正確？", ["只有發生例外時才執行", "只有沒發生例外時才執行", "不論有沒有發生例外都會執行", "必須和 else 一起使用"], [2],
  "finally 常用來做收尾工作，例如關閉檔案或釋放資源。")
q("下列程式會輸出什麼？", [OUT("年齡不可為負數"), OUT("-5"), OUT("ValueError"), OUT("（什麼都不輸出）")], [0],
  "raise 主動引發例外，訊息會存在例外物件中，`except ... as e` 取得後印出。",
  code='def set_age(n):\n    if n < 0:\n        raise ValueError("年齡不可為負數")\n    return n\ntry:\n    set_age(-5)\nexcept ValueError as e:\n    print(e)', verify=True)
q("下列程式會輸出什麼？", [OUT("1\n3"), OUT("1\n2\n3"), OUT("1"), OUT("1\n2")], [0],
  "第二行引發 IndexError 後，try 剩下的程式（print(2)）不會執行，直接跳到 except。",
  code='try:\n    print(1)\n    [][0]\n    print(2)\nexcept IndexError:\n    print(3)', verify=True)
q("想用同一個 except 同時處理 ValueError 和 TypeError，下列哪兩種寫法正確？（選兩項）",
  ["`except (ValueError, TypeError):`", "`except ValueError or TypeError:`", "`except Exception:`", "`except ValueError, TypeError:`", "`except [ValueError, TypeError]:`"], [0, 2],
  "多種例外要寫成 tuple；Exception 是兩者的父類別，也能一併接住（但範圍更大）。`ValueError or TypeError` 其實只等於 ValueError。")

section("5-3", 5, "單元測試 unittest")
q("使用 unittest 撰寫測試時，測試類別通常要繼承哪個類別？", ["`unittest.Test`", "`unittest.TestCase`", "`unittest.Case`", "`object`"], [1],
  "測試類別繼承 unittest.TestCase，才能使用 assertEqual 等方法。")
q("unittest 會自動執行哪些方法作為測試？", ["所有方法", "名稱以 test 開頭的方法", "名稱以 check 結尾的方法", "有 @test 裝飾器的方法"], [1],
  "unittest 預設只執行名稱以 test 開頭的方法，例如 test_add。")
q("想確認 `add(2, 3)` 的結果等於 5，應使用哪個斷言方法？", ["`assertTrue(add(2, 3), 5)`", "`assertEqual(add(2, 3), 5)`", "`assertIs(add, 5)`", "`assertIn(5, add)`"], [1],
  "assertEqual(a, b) 檢查 a == b。")
q("想確認呼叫 `int(\"x\")` 會引發 ValueError，應使用哪個斷言？", ["`assertRaises(ValueError, int, \"x\")`", "`assertEqual(int(\"x\"), ValueError)`", "`assertFalse(int(\"x\"))`", "`assertIsNone(int(\"x\"))`"], [0],
  "assertRaises 可傳入例外類別、函式與參數，或搭配 with 使用。")
q("下列哪兩個斷言會「通過」？（選兩項）", ["`self.assertIn(3, [1, 2, 3])`", "`self.assertIsNone(None)`", "`self.assertEqual(\"1\", 1)`", "`self.assertTrue(0)`", "`self.assertIs([1], [1])`"], [0, 1],
  "3 在串列中、None 就是 None；\"1\" 不等於 1，0 為假，兩個不同串列不是同一個物件。")
q("關於 setUp() 方法，下列敘述何者正確？", ["整個測試類別只執行一次", "每個測試方法執行前都會先執行一次", "每個測試方法執行後才執行", "必須手動呼叫"], [1],
  "setUp() 在每個 test 方法前執行，用來準備測試資料；tearDown() 則在每個 test 方法之後執行。")

# ════════════════════════ 6 模組與工具 ════════════════════════
section("6-1", 6, "常用內建模組")
q("下列程式會輸出什麼？", [OUT("4"), OUT("3"), OUT("3.7"), OUT("4.0")], [0],
  "math.ceil() 無條件進位到整數；math.floor() 則是無條件捨去。", code="import math\nprint(math.ceil(3.2))", verify=True)
q("`random.randint(1, 6)` 可能回傳哪些值？", ["1 到 5 的整數", "1 到 6 的整數（含 6）", "0 到 6 的整數", "1 到 6 之間的小數"], [1],
  "randint(a, b) 包含兩端；randrange(1, 6) 才不包含 6。")
q("想從串列 colors 中隨機挑出一個元素，最適合的函式是？", ["`random.choice(colors)`", "`random.shuffle(colors)`", "`random.random(colors)`", "`random.sample(colors)`"], [0],
  "choice 回傳一個隨機元素；shuffle 是把整個串列原地打亂、沒有回傳值。")
q("下列程式會輸出什麼？", [OUT("5.0"), OUT("25"), OUT("5"), OUT("2.5")], [0],
  "math.sqrt() 回傳 float。", code="import math\nprint(math.sqrt(25))", verify=True)
q("想取得「今天的日期」，下列哪個寫法正確？", ["`datetime.date.today()`", "`datetime.today.date()`", "`date.now(today)`", "`time.date()`"], [0],
  "在 `import datetime` 之後，datetime.date.today() 回傳今天的 date 物件；datetime.datetime.now() 則含時間。")
q("下列程式會輸出什麼？", [OUT("2026-03-01"), OUT("2026-02-29"), OUT("2026-02-30"), OUT("ValueError")], [0],
  "2026 年不是閏年，2 月只有 28 天，加一天變成 3 月 1 日。date 物件印出的格式是 YYYY-MM-DD。",
  code="import datetime\nd = datetime.date(2026, 2, 28) + datetime.timedelta(days=1)\nprint(d)", verify=True)
q("下列哪兩個寫法可以使用 math 模組中的 pi？（選兩項）", ["`import math` 後寫 `math.pi`", "`from math import pi` 後寫 `pi`", "`import pi from math`", "`import math` 後直接寫 `pi`", "`include math`"], [0, 1],
  "import 模組後要用「模組.名稱」；from 模組 import 名稱 則可以直接使用該名稱。")

section("6-2", 6, "用模組解決問題")
q("下列程式會輸出什麼？", [OUT("3"), OUT("2"), OUT("4"), OUT("2.5")], [1],
  "Python 的 round() 遇到剛好 .5 時採「銀行家捨入」，取最接近的偶數：round(2.5) = 2。若要一律四捨五入可用 math.floor(x + 0.5)。",
  code="print(round(2.5))", verify=True)
q("下列程式會輸出什麼？", [OUT("6"), OUT("5"), OUT("3"), OUT("2")], [0],
  "math.gcd() 求最大公因數：12 與 18 的最大公因數是 6。", code="import math\nprint(math.gcd(12, 18))", verify=True)
q("下列程式會輸出什麼？", [OUT("10"), OUT("9"), OUT("11"), OUT("1")], [0],
  "兩個 date 相減得到 timedelta，.days 取得相差天數：3/11 - 3/1 = 10 天。",
  code="import datetime\na = datetime.date(2026, 3, 1)\nb = datetime.date(2026, 3, 11)\nprint((b - a).days)", verify=True)
q("下列程式會輸出什麼？", [OUT("2026/12/25"), OUT("25/12/2026"), OUT("2026-12-25"), OUT("12/25/2026")], [0],
  "strftime 依格式碼輸出：%Y 四位數年、%m 月、%d 日。",
  code='import datetime\nprint(datetime.date(2026, 12, 25).strftime("%Y/%m/%d"))', verify=True)
q("設定 `random.seed(1)` 的作用是？", ["讓每次產生的亂數完全不重複", "讓亂數序列可以重現，方便測試", "讓 random 只產生 1", "加快亂數產生速度"], [1],
  "設定相同的種子，之後產生的亂數序列都會一樣，常用於測試與除錯。")
q("下列程式會輸出什麼？", [OUT("True"), OUT("False"), OUT("6"), OUT("TypeError")], [0],
  "random.sample 從 1~49 中不重複地取 6 個數，所以轉成 set 後仍有 6 個。",
  code="import random\nnums = random.sample(range(1, 50), 6)\nprint(len(set(nums)) == 6)", verify=True)


# ════════════════════════ 模擬試題專用題（exam_only，不出現在小節練習）════════════════════════
def X(sec, *a, **k):
    q(*a, sec=sec, exam_only=True, **k)


# ── 單元 1 ──
X("1-1", "下列程式會輸出什麼？", [OUT("<class 'list'>"), OUT("<class 'tuple'>"), OUT("<class 'int'>"), OUT("<class 'str'>")], [1],
  "只要有逗號就會建立 tuple，括號可以省略：`t = 1, 2` 就是 (1, 2)。", code="t = 1, 2\nprint(type(t))", verify=True)
X("1-1", "下列程式會輸出什麼？", [OUT("hi\n<class 'str'>"), OUT("hi\nNone"), OUT("<class 'NoneType'>"), OUT("hi\n<class 'NoneType'>")], [3],
  "第一行先印出 hi；print() 的回傳值是 None，所以 x 的型別是 NoneType。", code='x = print("hi")\nprint(type(x))', verify=True)
X("1-2", "下列程式會輸出什麼？", [OUT("ell"), OUT("ello"), OUT("hel"), OUT("llo")], [0],
  "s[1:4] 取索引 1、2、3。", code='s = "hello"\nprint(s[1:4])', verify=True)
X("1-2", "下列程式會輸出什麼？", [OUT("[1, 2, 3, 4, 5]"), OUT("[1, 2, 3, [4, 5]]"), OUT("[4, 5, 1, 2, 3]"), OUT("[1, 2, 3, 9]")], [0],
  "extend() 把另一個串列的元素逐一加到尾端；append([4, 5]) 才會把整個串列當成一個元素。", code="a = [1, 2, 3]\na.extend([4, 5])\nprint(a)", verify=True)
X("1-2", "下列程式會輸出什麼？", [OUT("[0, 1, 99, 3]"), OUT("[0, 99, 2, 3]"), OUT("[0, 1, 2, 99]"), OUT("[99, 1, 2, 3]")], [0],
  "串列可以用索引直接修改元素：a[2] 是第三個元素。", code="a = [0, 1, 2, 3]\na[2] = 99\nprint(a)", verify=True)
X("1-2", "下列程式會輸出什麼？", [OUT("5"), OUT("4"), OUT("3"), OUT("12")], [0],
  "len() 回傳元素個數；字串 \"a,b,c\" 有 5 個字元（含 2 個逗號）。", code='print(len("a,b,c"))', verify=True)
X("1-2", "下列程式會輸出什麼？", [OUT("['a', 'b', 'c']"), OUT("['a,b,c']"), OUT("abc"), OUT("('a', 'b', 'c')")], [0],
  "split(\",\") 以逗號切開字串，得到字串串列。", code='print("a,b,c".split(","))', verify=True)
X("1-3", "下列程式會輸出什麼？", [OUT("10"), OUT("16"), OUT("7"), OUT("13")], [0],
  "先算括號：(1 + 4) = 5，再 5 * 2 = 10。", code="print((1 + 4) * 2)", verify=True)
X("1-3", "下列程式會輸出什麼？", [OUT("False"), OUT("True"), OUT("1"), OUT("TypeError")], [0],
  "比較運算子比 not 優先：`not 3 > 2` = not True = False。", code="print(not 3 > 2)", verify=True)
X("1-4", "下列程式會輸出什麼？", [OUT("True"), OUT("False"), OUT("None"), OUT("TypeError")], [0],
  "`not in` 檢查元素「不在」容器中；4 不在串列裡，所以是 True。", code="print(4 not in [1, 2, 3])", verify=True)
X("1-4", "執行下列程式後 x 的值是？", ["16", "8", "6", "64"], [0],
  "`x **= 2` 等同 `x = x ** 2`，4 的平方是 16。", code="x = 4\nx **= 2")
X("1-4", "下列哪兩個運算式的結果是 True？（選兩項）", ["`\"py\" in \"python\"`", "`3 == 3.0`", "`\"3\" == 3`", "`[] is None`", "`1 > 2 or 0`"], [0, 1],
  "\"py\" 是 \"python\" 的子字串；整數 3 和浮點數 3.0 數值相等。字串與整數不相等，空串列不是 None，`1 > 2 or 0` 的結果是 0。")

# ── 單元 2 ──
X("2-1", "下列程式會輸出什麼？", [OUT("C"), OUT("A"), OUT("B"), OUT("A\nB")], [0],
  "x = 0 時 `x > 0` 和 `x < 0` 都不成立，執行 else。", code='x = 0\nif x > 0:\n    print("A")\nelif x < 0:\n    print("B")\nelse:\n    print("C")', verify=True)
X("2-1", "下列程式會輸出什麼？", [OUT("empty"), OUT("has data"), OUT("None"), OUT("（什麼都不輸出）")], [0],
  "空串列被視為 False，`not items` 為 True。", code='items = []\nif not items:\n    print("empty")\nelse:\n    print("has data")', verify=True)
X("2-1", "下列程式會輸出什麼？", [OUT("pass"), OUT("fail"), OUT("pass\nfail"), OUT("SyntaxError")], [1],
  "and 需要兩邊都成立；math 是 50，不滿足 >= 60。", code='chinese, math = 80, 50\nif chinese >= 60 and math >= 60:\n    print("pass")\nelse:\n    print("fail")', verify=True)
X("2-2", "下列程式會輸出什麼？", [OUT("3 2 1"), OUT("3 2 1 0"), OUT("2 1 0"), OUT("1 2 3")], [0],
  "range(3, 0, -1) 從 3 往下數，不包含 0。", code='print(*range(3, 0, -1))', verify=True)
X("2-2", "下列程式會輸出什麼？", [OUT("6"), OUT("3"), OUT("12"), OUT("abc")], [0],
  "for 迴圈可以直接走訪字串中的每個字元，共 3 個字元，每次加 2。", code='n = 0\nfor ch in "abc":\n    n += 2\nprint(n)', verify=True)
X("2-2", "下列程式會輸出什麼？", [OUT("0 a\n1 b"), OUT("a 0\nb 1"), OUT("1 a\n2 b"), OUT("a\nb")], [0],
  "enumerate() 同時給出索引（從 0 開始）與元素。", code='for i, v in enumerate(["a", "b"]):\n    print(i, v)', verify=True)
X("2-2", "下列程式會輸出什麼？", [OUT("4"), OUT("5"), OUT("3"), OUT("無窮迴圈")], [0],
  "i 為 1～4 時 count 各加 1；i 變成 5 時先執行 break 離開迴圈，所以 count 是 4。",
  code="i = 0\ncount = 0\nwhile True:\n    i += 1\n    if i == 5:\n        break\n    count += 1\nprint(count)", verify=True)

# ── 單元 3 ──
X("3-1", "想讀取檔案的「全部內容」成為一個字串，應使用哪個方法？", ["`f.read()`", "`f.readline()`", "`f.readlines()`", "`f.write()`"], [0],
  "read() 回傳整個檔案內容；readline() 只讀一行，readlines() 回傳每行組成的串列。")
X("3-1", "下列程式會輸出什麼？", [OUT("one"), OUT("one\ntwo"), OUT("two"), OUT("['one', 'two']")], [0],
  "readline() 讀取一行（含換行字元），strip() 去掉換行後印出 one。",
  code='with open("t.txt", "w") as f:\n    f.write("one\\ntwo\\n")\nwith open("t.txt") as f:\n    print(f.readline().strip())', verify=True)
X("3-1", "下列程式執行後，c.txt 的內容是？", [OUT("AB"), OUT("B"), OUT("A"), OUT("A\nB")], [0],
  "第二次用 a 模式開啟會接在原內容後面寫入，沒有自動換行。",
  code='with open("c.txt", "w") as f:\n    f.write("A")\nwith open("c.txt", "a") as f:\n    f.write("B")\nprint(open("c.txt").read())', verify=True)
X("3-1", "想刪除檔案 old.txt，應該使用哪個函式？", ["`os.remove(\"old.txt\")`", "`os.delete(\"old.txt\")`", "`file.remove(\"old.txt\")`", "`open(\"old.txt\", \"d\")`"], [0],
  "os.remove()（或 os.unlink()）刪除檔案；os 模組沒有 delete()。")
X("3-2", "下列程式會輸出什麼？", [OUT("07"), OUT("7"), OUT("7.0"), OUT("70")], [0],
  "`:02d` 表示整數至少兩位、不足補 0。", code='print(f"{7:02d}")', verify=True)
X("3-2", "下列程式會輸出什麼？", [OUT("25.0%"), OUT("0.25%"), OUT("25%"), OUT("0.25")], [0],
  "`:.1%` 會把數值乘以 100、加上百分比符號並保留一位小數。", code='print(f"{0.25:.1%}")', verify=True)
X("3-2", "使用者輸入 `3 5` 後，下列程式會輸出什麼？", [OUT("8"), OUT("35"), OUT("['3', '5']"), OUT("ValueError")], [0],
  "split() 以空白切開得到 ['3', '5']，map(int, ...) 把每個元素轉成整數再拆給 a、b。",
  code='line = "3 5"  # 代表 input() 讀到的內容\na, b = map(int, line.split())\nprint(a + b)', verify=True)

# ── 單元 4 ──
X("4-1", "下列哪一個是正確的多行 docstring 寫法？", ['`"""計算面積\n回傳 float"""`', "`# 計算面積 # 回傳 float`", "`/* 計算面積 */`", "`<!-- 計算面積 -->`"], [0],
  "docstring 用三個雙引號（或單引號）包住，可以跨多行。")
X("4-1", "下列程式會輸出什麼？", [OUT("5"), OUT("說明文字"), OUT("None"), OUT("SyntaxError")], [0],
  "沒有指定給變數的字串（包含三引號字串）不會影響執行，程式照常計算 2 + 3。", code='"""說明文字"""\nprint(2 + 3)', verify=True)
X("4-2", "下列程式會輸出什麼？", [OUT("[1, 2]"), OUT("[2]"), OUT("[]"), OUT("[1]")], [0],
  "預設值只在定義函式時建立一次；用可變的串列當預設值時，多次呼叫會共用同一個串列。這是常見陷阱，建議改用 `items=None`。",
  code="def add(x, items=[]):\n    items.append(x)\n    return items\nadd(1)\nprint(add(2))", verify=True)
X("4-2", "下列程式會輸出什麼？", [OUT("8"), OUT("6"), OUT("9"), OUT("TypeError")], [0],
  "power(2) 使用預設的 n=3，2 的 3 次方為 8。", code="def power(x, n=3):\n    return x ** n\nprint(power(2))", verify=True)
X("4-2", "下列程式會輸出什麼？", [OUT("start"), OUT("start\nend"), OUT("end"), OUT("None")], [0],
  "執行到 return 時函式立刻結束，後面的 print(\"end\") 不會執行。",
  code='def f():\n    print("start")\n    return\n    print("end")\nf()', verify=True)
X("4-2", "下列程式會輸出什麼？", [OUT("{'a': 1, 'b': 2}"), OUT("(1, 2)"), OUT("['a', 'b']"), OUT("TypeError")], [0],
  "`**kwargs` 收集所有關鍵字參數成為字典。", code="def info(**kwargs):\n    return kwargs\nprint(info(a=1, b=2))", verify=True)
X("4-2", "下列程式會輸出什麼？", [OUT("11"), OUT("10"), OUT("1"), OUT("UnboundLocalError")], [0],
  "global 宣告讓函式內可以修改全域變數 count。", code="count = 10\ndef inc():\n    global count\n    count += 1\ninc()\nprint(count)", verify=True)

# ── 單元 5 ──
X("5-1", "下列程式執行時會發生哪一種錯誤？", ["AttributeError", "TypeError", "NameError", "SyntaxError"], [0],
  "串列沒有 push() 方法，要加入元素請用 append()。", code="a = [1, 2]\na.push(3)")
X("5-1", "下列程式執行時會發生哪一種錯誤？", ["ZeroDivisionError", "ValueError", "TypeError", "沒有錯誤，結果是 0"], [0],
  "len([]) 是 0，除以 0 會引發 ZeroDivisionError。計算平均前應先檢查串列是否為空。", code="scores = []\navg = sum(scores) / len(scores)")
X("5-1", "下列程式執行時會發生哪一種錯誤？", ["IndentationError", "NameError", "TypeError", "沒有錯誤"], [0],
  "if 底下的程式區塊必須縮排；沒有縮排會產生 IndentationError（屬於語法錯誤的一種）。", code='if True:\nprint("yes")')
X("5-2", "下列程式會輸出什麼？", [OUT("錯誤：division by zero"), OUT("0"), OUT("錯誤："), OUT("ZeroDivisionError")], [0],
  "`except ... as e` 取得例外物件，印出 e 會顯示錯誤訊息 division by zero。",
  code='try:\n    1 / 0\nexcept ZeroDivisionError as e:\n    print(f"錯誤：{e}")', verify=True)
X("5-2", "下列程式會輸出什麼？", [OUT("B\nC"), OUT("A\nB\nC"), OUT("B"), OUT("A\nC")], [0],
  "int(\"x\") 引發 ValueError，所以 print(\"A\") 與 else 都不會執行；except 印出 B，finally 一定印出 C。",
  code='try:\n    n = int("x")\n    print("A")\nexcept ValueError:\n    print("B")\nelse:\n    print("D")\nfinally:\n    print("C")', verify=True)
X("5-3", "下列哪兩個方法屬於 unittest.TestCase 的斷言方法？（選兩項）", ["`assertNotEqual`", "`assertIsInstance`", "`assertSame`", "`checkEqual`", "`expectTrue`"], [0, 1],
  "assertNotEqual 檢查兩值不相等，assertIsInstance 檢查物件型別；其他三個並不存在。")
X("5-3", "在命令列執行 test_math.py 中的測試，下列哪個指令正確？", ["`python -m unittest test_math`", "`python unittest test_math.py`", "`unittest run test_math`", "`python -test test_math.py`"], [0],
  "`python -m unittest 模組名稱` 會找出並執行該模組中的測試；也可以在檔案最後寫 `unittest.main()` 後直接執行。")

# ── 單元 6 ──
X("6-1", "下列程式會輸出什麼？", [OUT("3"), OUT("4"), OUT("3.0"), OUT("-4")], [0],
  "math.floor() 無條件捨去到不大於該數的最大整數：3.9 → 3。", code="import math\nprint(math.floor(3.9))", verify=True)
X("6-1", "`random.random()` 回傳的值範圍是？", ["0.0 ≤ x < 1.0 的浮點數", "0 到 1 的整數", "0.0 ≤ x ≤ 100.0", "-1.0 到 1.0"], [0],
  "random() 回傳大於等於 0、小於 1 的浮點數。")
X("6-1", "想取得目前程式所在的工作目錄，應使用哪個函式？", ["`os.getcwd()`", "`os.path.cwd()`", "`sys.path()`", "`os.listdir()`"], [0],
  "os.getcwd() 回傳目前工作目錄；os.listdir() 列出某個目錄中的檔案名稱。")
X("6-1", "下列程式會輸出什麼？", [OUT("report.txt"), OUT("data"), OUT("data/report.txt"), OUT(".txt")], [0],
  "os.path.basename() 取出路徑最後的檔名部分；os.path.dirname() 才是取出資料夾部分。",
  code='import os\nprint(os.path.basename("data/report.txt"))', verify=True)
X("6-2", "下列程式會輸出什麼？", [OUT("120"), OUT("24"), OUT("15"), OUT("720")], [0],
  "math.factorial(5) = 5 × 4 × 3 × 2 × 1 = 120。", code="import math\nprint(math.factorial(5))", verify=True)
X("6-2", "下列程式會輸出什麼？", [OUT("Friday"), OUT("Thursday"), OUT("Saturday"), OUT("5")], [0],
  "%A 輸出完整的英文星期名稱；2026/1/2 是星期五。", code='import datetime\nprint(datetime.date(2026, 1, 2).strftime("%A"))', verify=True)
X("6-2", "下列程式會輸出什麼？", [OUT("True"), OUT("False"), OUT("[1, 2, 3, 4, 5]"), OUT("None")], [0],
  "shuffle() 只打亂順序、不會增減元素，排序後仍和原本相同。shuffle 本身回傳 None。",
  code="import random\nnums = [1, 2, 3, 4, 5]\nrandom.shuffle(nums)\nprint(sorted(nums) == [1, 2, 3, 4, 5])", verify=True)
X("6-2", "下列程式會輸出什麼？", [OUT("3.14"), OUT("3.1416"), OUT("3"), OUT("3.141592653589793")], [0],
  "round(x, 2) 四捨五入到小數第二位。", code="import math\nprint(round(math.pi, 2))", verify=True)


# ════════════════════════ 模擬試題（單元混合）════════════════════════
def build_exams(n_exams=4, practice_per_exam=13):
    import random
    exams = []
    xs = [x for x in QUESTIONS if x["exam_only"]]
    by_dom = {}
    for x in xs:
        by_dom.setdefault(x["section_code"].split("-")[0], []).append(x["code"])
    new_lists = [[] for _ in range(n_exams)]
    k = 0
    for d in sorted(by_dom):
        for code in by_dom[d]:
            new_lists[k % n_exams].append(code)
            k += 1
    secs = [c for c, _, _ in SECTIONS]
    for e in range(n_exams):
        practice = []
        for i, sc in enumerate(secs):
            if (i + e) % len(secs) >= practice_per_exam:
                continue
            pool = [x["code"] for x in QUESTIONS if x["section_code"] == sc and not x["exam_only"]]
            practice.append(pool[(e * 2 + i) % len(pool)])
        codes = new_lists[e] + practice
        # 依單元排序後打散，讓各單元交錯出現
        rnd = random.Random(100 + e)
        rnd.shuffle(codes)
        exams.append({
            "code": f"M{e + 1}", "title": f"ITS 模擬試題 第 {e + 1} 回", "sort_order": e + 1, "time_limit_min": 40,
            "description": f"{len(codes)} 題、6 個單元混合，建議 40 分鐘內完成。",
            "question_codes": codes,
        })
    return exams


# ════════════════════════ 驗證並輸出 ════════════════════════
def strip_out(opt):
    return opt[3:-3] if opt.startswith("```") and opt.endswith("```") else None


def run(code):
    buf = io.StringIO()
    import os, tempfile
    cwd = os.getcwd()
    with tempfile.TemporaryDirectory() as d:
        os.chdir(d)
        try:
            with contextlib.redirect_stdout(buf):
                exec(compile(code, "<q>", "exec"), {"__name__": "__q__"})
        finally:
            os.chdir(cwd)
    return buf.getvalue().rstrip("\n")


def main(out_path):
    errors = []
    codes = set()
    for x in QUESTIONS:
        c = x["code"]
        assert c not in codes
        codes.add(c)
        opts, ans = x["options"], x["answer"]
        if len(set(opts)) != len(opts):
            errors.append(f"{c} 選項重複")
        if not ans or any(a < 0 or a >= len(opts) for a in ans):
            errors.append(f"{c} 答案索引錯誤")
        if x["qtype"] == "multi" and f"選{'兩三四'[len(ans) - 2]}項" not in x["stem"]:
            errors.append(f"{c} 多選題題目要寫明選幾項")
        if x["verify"]:
            actual = run(x["code_snippet"])
            outs = [strip_out(o) for o in opts]
            if outs[ans[0]] != actual:
                errors.append(f"{c} 正解 {outs[ans[0]]!r} ≠ 實際輸出 {actual!r}")
            others = [o for i, o in enumerate(outs) if i != ans[0]]
            if actual in others:
                errors.append(f"{c} 有其他選項也等於實際輸出")
    per = {}
    for x in QUESTIONS:
        if not x["exam_only"]:
            per[x["section_code"]] = per.get(x["section_code"], 0) + 1
    for s, n in per.items():
        if not 5 <= n <= 10:
            errors.append(f"小節 {s} 有 {n} 題（應為 5~10）")
    if errors:
        print("\n".join(errors))
        sys.exit(1)
    data = {
        "sections": [{"code": c, "domain_no": d, "domain_title": DOMAINS[d], "title": t, "sort_order": i}
                     for i, (c, d, t) in enumerate(SECTIONS)],
        "questions": [{k: v for k, v in x.items() if k != "verify"} for x in QUESTIONS],
        "exams": build_exams(),
    }
    for e in data["exams"]:
        assert len(set(e["question_codes"])) == len(e["question_codes"])
        doms = {c.split("-")[0] for c in e["question_codes"]}
        assert doms == {"1", "2", "3", "4", "5", "6"}, e["code"]
    json.dump(data, open(out_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    nv = sum(1 for x in QUESTIONS if x["verify"])
    nx = sum(1 for x in QUESTIONS if x["exam_only"])
    print(f"✓ {len(SECTIONS)} 小節、{len(QUESTIONS)} 題（練習 {len(QUESTIONS) - nx}、考卷專用 {nx}；{nv} 題執行驗證），每節 {min(per.values())}~{max(per.values())} 題")
    for e in data["exams"]:
        print(f"  {e['code']} {e['title']}：{len(e['question_codes'])} 題")
    print(f"→ {out_path}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "its.json")
