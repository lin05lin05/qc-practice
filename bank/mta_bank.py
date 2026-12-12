"""MTA 98-381 模擬題（全部不限時：time_limit_min = 0）（老師提供的講義 73 題：第 1～40 題為模擬題 1、第 41～73 題為模擬題 2，答案取自「MTA_Python模擬試題.pdf」）
執行：python3 mta_bank.py ../web/public/bank/its_mta.json
- 填空題的每個空格、配合題的每一項，拆成一題單選；Yes/No 題改成「選出正確的敘述（選 N 項）」
- 會跑程式驗證的題目：verify=True（正解選項 == 實際輸出）
- 原解答有誤的已修正，並在解析註明「已修正原解答的錯誤」
"""
import contextlib
import io
import json
import os
import sys
import tempfile

Q = []


def OUT(s):
    return f"```{s}```"


def M(no, sec, stem, options, answer, expl, code=None, verify=False, sub=None):
    code_id = f"MTA-{no:02d}" + (f"-{sub}" if sub else "")
    Q.append({
        "no": no, "section_code": sec, "code": code_id, "sort_order": 300 + no * 10 + (sub or 0),
        "qtype": "multi" if len(answer) > 1 else "single", "stem": stem, "code_snippet": code,
        "options": options, "answer": answer, "explanation": expl, "verify": verify, "exam_only": True,
    })


# ══════════════ 一、資料類型和運算子 ══════════════
M(1, "1-2", "執行下列程式碼的輸出是？",
  [OUT("[[1, 2, 3], [4, 5, 6], [1, 2, 3], [4, 5, 6]]"), OUT("[4, 10, 18]"), OUT("[1, 2, 3, 4, 5, 6, 1, 2, 3, 4, 5, 6]"), OUT("[[1, 2, 3, 4, 5, 6], [1, 2, 3, 4, 5, 6]]")], [2],
  "串列用 `+` 是串接、用 `* 2` 是重複兩次，不會做數值運算，也不會變成巢狀串列。",
  code="list_1 = [1, 2, 3]\nlist_2 = [4, 5, 6]\nlist_3 = list_1 + list_2\nlist_4 = list_3 * 2\nprint(list_4)", verify=True)

pace = ('# 步速計算器\ndistance = ___(1)___(input("請輸入以公尺為單位的行駛距離"))\ndistance_kms = distance / 1000  # 轉換為公里\n'
        'time_minute = ___(2)___(input("請輸入經過分鐘"))\ntime_sec = ___(3)___(input("請輸入經過秒數"))\n'
        'time = time_minute*60 + time_sec\npace = time / distance_kms\nprint("步速是: ", str((pace//60)) + ":" + str((pace%60)))')
pace_stem = "跑步 App 要計算步速（每公里花的時間），輸出要盡可能精準。距離轉成浮點數，分、秒轉成整數。"
M(2, "1-2", pace_stem + "空格 (1) 應填入？", ["int", "string", "float"], [2], "距離可能有小數，題目要求轉成浮點數，用 `float`。", code=pace, sub=1)
M(2, "1-2", pace_stem + "空格 (2) 應填入？", ["int", "string", "float"], [0], "分鐘要轉成整數，用 `int`。Python 沒有 `string()` 函式（轉字串是 `str()`）。", code=pace, sub=2)
M(2, "1-2", pace_stem + "空格 (3) 應填入？", ["int", "string", "float"], [0], "秒數要轉成整數，用 `int`。", code=pace, sub=3)

M(3, "1-4", "老師要算全班平均分數，並去除小數部分。下列哪兩個寫法都能完成？（選兩項）",
  ["`平均分數 = float(全班總分 // 全班人數)`", "`平均分數 = int(全班總分 / 全班人數)`", "`平均分數 = float(全班總分 ** 全班人數)`", "`平均分數 = 全班總分 // 全班人數`"], [1, 3],
  "`int(a / b)` 會捨去小數；`//` 整數除法直接得到整數商。用 `float()` 包起來又會變回有 .0 的浮點數，`**` 是次方。")

for i, (line, ans) in enumerate([("age = 12", 0), ("minor = False", 1), ('name = "David"', 2), ("weight = 64.5", 3), ('zip = "545"', 2)], 1):
    M(4, "1-1", f"客戶資料程式宣告了變數 `{line}`，它的資料型別是？", ["int", "bool", "str", "float"], [ans],
      {0: "沒有小數點的數字是 int。", 1: "True／False 是 bool。", 2: "用引號包起來的都是 str，即使內容是數字（例如郵遞區號 \"545\"）。", 3: "有小數點的數字是 float。"}[ans],
      code=line, sub=i)

M(5, "1-1", "西元年轉民國年的程式如下，哪一個敘述正確？",
  ["第 01 行中 year 的資料型別是 str", "第 02 行中 born 的資料型別是 float", "第 03 行中 message 的資料型別是 bool"], [0],
  "`input()` 一律得到字串；輸入整數年份時 `eval(year) - 1911` 是 int；字串相加得到的 message 是 str。",
  code='01 year = input("請輸入你出生的西元年份: ")\n02 born = eval(year) - 1911\n03 message = "你出生在民國 " + str(born) + " 年"\n04 print(message)')

M(6, "1-1", "評估下列三個程式碼片段，哪些敘述正確？（選兩項）",
  ["執行片段 1 後，變數 a 的資料型別是 str", "執行片段 2 後，變數 b 的資料型別是 float", "執行片段 3 後，變數 c 的資料型別是 int"], [0, 1],
  "字串乘整數是重複字串（\"5555\"），仍是 str；`/` 的結果一定是 float，所以 b 和 c 都是 float。",
  code='# 程式碼片段 1\nx1 = "5"\ny1 = 4\na = x1 * y1\n# 程式碼片段 2\nx2 = 10\ny2 = 4\nb = x2 / y2\n# 程式碼片段 3\nx3 = 5.5\ny3 = 1\nc = x3 / y3')

M(7, "1-1", "依序用 type() 查詢下列四個值，資料型別分別是？",
  ["int, int, bool, bool", "float, float, str, bool", "int, float, str, bool", "float, int, str, str"], [1],
  "`+1E10` 是科學記號，屬於 float；`5.0` 是 float；`\"True\"` 有引號是 str；`False` 是 bool。",
  code='type(+1E10)\ntype(5.0)\ntype("True")\ntype(False)')

stu = ("01 students = {1: 'John', 2: 'Mary'}\n02 id = input('輸入學生座號: ')\n03 if not id in students:\n04     print('該學生並不存在.')\n"
       "05 else:\n06     print(\"學生姓名為： \" + students[id])")
stu_stem = "用座號查詢學生姓名的程式，同事回報有時結果不正確。"
M(8, "5-1", stu_stem + "(1) 第 01 行的 students 裡有哪兩種資料型別？", ["bool 與 string", "float 與 bool", "int 與 string", "float 與 int"], [2], "字典的鍵 1、2 是 int，值 'John'、'Mary' 是字串。", code=stu, sub=1)
M(8, "5-1", stu_stem + "(2) 第 02 行的 id 是什麼資料型別？", ["bool", "float", "int", "string"], [3], "`input()` 讀進來的一律是字串。", code=stu, sub=2)
M(8, "5-1", stu_stem + "(3) 第 03 行為什麼會在 students 中找不到資料？", ["語法不正確", "資料類型不匹配", "變數命名錯誤"], [1], "id 是字串 \"1\"，字典的鍵是整數 1，型別不同所以找不到。應改成 `id = int(input(...))`。", code=stu, sub=3)

chk = "01 def checkType(value):\n02     dataType = type(value)\n03     return dataType\n04 print(checkType(1))\n05 print(checkType(1.0))\n06 print(checkType(\"True\"))\n07 print(checkType(True))"
cls = [OUT("<class 'bool'>"), OUT("<class 'float'>"), OUT("<class 'int'>"), OUT("<class 'str'>")]
for i, (ln, ans, why) in enumerate([("04", 2, "1 是整數。"), ("05", 1, "1.0 有小數點，是浮點數。"), ("06", 3, "\"True\" 有引號，是字串。"), ("07", 0, "True 沒有引號，是布林值。")], 1):
    M(9, "1-1", f"函式會回傳傳入值的資料型別。第 {ln} 行會輸出什麼？", cls, [ans], why, code=chk, sub=i)

M(10, "1-2", "程式要讓使用者輸入一個數值，即使輸入了小數也必須轉成整數來計算。應該使用哪個程式碼？",
  ['`totalNums = input("總共有幾筆資料？")`', '`totalNums = int(input("總共有幾筆資料？"))`', '`totalNums = str(input("總共有幾筆資料？"))`', '`totalNums = float(input("總共有幾筆資料？"))`'], [1],
  "要轉成整數用 `int()`。（補充：若真的輸入 \"3.5\"，`int(\"3.5\")` 會出錯，實務上要先 `float()` 再 `int()`。）")

rev = ('# 函式會反轉字串中的字元，以相反的順序返回新字串。\ndef reverse_pname(backwards_pname):\n    forward_pname = ""\n'
       '    for index in ___(1)___\n        forward_pname += ___(2)___\n    return forward_pname\n\nprint(reverse_pname("klim"))  # 測試範例')
M(11, "1-2", "產品名稱存進資料庫時字母順序被顛倒了，要寫函式把它反轉回來。空格 (1) 應填入？",
  ["`backwards_pname`", "`len(backwards_pname)`", "`range(0,len(backwards_pname),-1)`", "`range(len(backwards_pname)-1,-1,-1)`"], [3],
  "要從最後一個索引（長度-1）倒數到 0，`range(len-1, -1, -1)`；終止值寫 -1 才會包含 0。", code=rev, sub=1)
M(11, "1-2", "產品名稱存進資料庫時字母順序被顛倒了，要寫函式把它反轉回來。空格 (2) 應填入？",
  ["`backwards_pname[index-1]`", "`backwards_pname[len(forward_pname)-1]`", "`backwards_pname[len(backwards_pname)-len(forward_pname)]`", "`backwards_pname[index]`"], [3],
  "index 已經是由後往前的索引，直接取 `backwards_pname[index]` 接到結果後面即可。", code=rev, sub=2)

M(12, "1-2", "要顯示員工今天已工作的小時數，第 03 行應使用哪個程式碼？",
  ['`print("你已經工作了 " + str(int(end) - int(start)) + " 小時!")`', '`print("你已經工作了 " + (int(end) - int(start)) + " 小時!")`',
   '`print("你已經工作了 " + str(end - start) + " 小時!")`', '`print("你已經工作了 " + int(end - start) + " 小時!")`'], [0],
  "input 得到字串，要先 `int()` 才能相減；相減的結果是整數，要再 `str()` 才能跟字串用 + 串接。",
  code='01 start = input("你今天幾點開始工作?")\n02 end = input("現在幾點?")\n03')

alph_opts = [OUT("zwtqnkheb"), OUT("pmjg"), OUT("defghijklmno"), OUT("ponmlkjihgfe"), OUT("defghijklmnop"), OUT("dgjm"), OUT("olif"), "空字串（什麼都沒有）"]
for i, (expr, ans, why) in enumerate([
        ("alph[3:15]", 2, "從索引 3（d）取到索引 14（o），不含 15。"),
        ("alph[3:15:3]", 5, "從 d 開始每隔 3 個取一個：d、g、j、m。"),
        ("alph[15:3:-3]", 1, "從索引 15（p）往回每次 -3：p、m、j、g，不含索引 3。"),
        ("alph[::-3]", 0, "從最後一個 z 往前每隔 3 個：z、w、t、q、n、k、h、e、b。"),
        ("alph[3:15:-1]", 7, "步長是負數時要由大往小取，但起點 3 比終點 15 小，所以取不到任何字元，得到空字串。")], 1):
    M(13, "1-2", f"`alph = \"abcdefghijklmnopqrstuvwxyz\"`，`{expr}` 的結果是？", alph_opts, [ans], why,
      code=f'alph = "abcdefghijklmnopqrstuvwxyz"\nprint({expr})', verify=ans != 7, sub=i)

M(14, "1-2", "classroom 清單有 60 位同學，最後 3 位是幹部。要取出除了幹部以外的所有同學，可以用哪兩個寫法？（選兩項）",
  ["`classroom[0:-2]`", "`classroom[0:-3]`", "`classroom[1:-3]`", "`classroom[:-3]`"], [1, 3],
  "終止值 -3 代表到倒數第 3 個之前（不含）；起點 0 和省略起點效果相同。`[1:-3]` 會漏掉第 1 位同學。")
M(15, "1-2", "month 清單存了 12 個月份。要從第二個月份開始、每隔一個取一個，應使用哪個程式碼？",
  ["`month[2:2]`", "`month[::2]`", "`month[1::2]`", "`month[1:2]`"], [2], "第二個月份的索引是 1，步長 2 代表每隔一個取一個。")
M(16, "1-3", "公式：b 等於 a 加上 5 之後再平方。第 02 行應如何完成？",
  ["`b = (a + 5)**2`", "`b = a + 5 **2`", "`b = a + 5 * 2`", "`b = a + (5 **2)`"], [0],
  "次方的優先順序比加法高，要先加再平方必須加括號。",
  code='01 a = eval(input("輸入一個數字: "))\n02 b =')
M(17, "1-4", "小朋友或老年人報名可享 10% 折扣（kid、senior 為布林值），其他人沒有折扣。第 03 行應加入什麼？",
  ["`if not (kid or senior):`", "`if (not kid) or senior:`", "`if not (kid and senior):`", "`if (not kid) and senior:`"], [0],
  "「既不是小朋友也不是老年人」才把折扣改成 0，也就是 `not (kid or senior)`。",
  code="01 def get_discount(kid, senior):\n02     discount = 0.1\n03     ________\n04         discount = 0\n05     return discount")
M(18, "1-4", "下列哪兩個運算式的值是 True？（選兩項）", ["`0 or 5`", "`bool(0)`", "`None is None`", "`-5 < 0 < 5`"], [2, 3],
  "`0 or 5` 的結果是 5（不是 True）；`bool(0)` 是 False；`None is None` 是 True；連鎖比較 `-5 < 0 < 5` 成立。")
M(19, "1-3", "下列運算式的結果是？", [OUT("3"), OUT("13"), OUT("15"), OUT("69")], [2],
  "先算括號 (1+2)=3，再算次方 3**2=9、2**2=4，接著乘法 3*9=27、4*3=12，最後 27-12=15。",
  code="print(3 * (1 + 2) ** 2 - 2 ** 2 * 3)", verify=True)

t12 = "a = 'Test1'\nprint(a)\nb = 'Test2'\na += b\nprint(a)\nprint(b)"
for i, (nth, ans, why) in enumerate([("第一次", 0, "第一次印出時 a 還是 'Test1'。"), ("第二次", 1, "`a += b` 把 'Test2' 接在 a 後面，a 變成 'Test1Test2'。"), ("第三次", 2, "b 沒有被改變，仍是 'Test2'。")], 1):
    M(20, "1-4", f"執行下列程式碼，{nth} print 會顯示什麼？", ["Test1", "Test1Test2", "Test2"], [ans], why, code=t12, sub=i)

tst = "01 def test(a, b, c, d):\n02     value = (a + b) * c - d\n03     return value"
M(21, "1-3", "運算式 `(a + b) * c - d` 中，哪個部分第一個計算？", ["a+b", "b*c", "c-d"], [0], "括號優先。", code=tst, sub=1)
M(21, "1-3", "運算式 `(a + b) * c - d` 中，第二個計算的是哪個運算子？", ["加 (+)", "減 (-)", "乘 (*)"], [2], "括號算完後，乘法優先於減法。", code=tst, sub=2)
M(21, "1-3", "哪個運算式等於 `(a + b) * c - d`？", ["`(a+b) * (c-d)`", "`(a + (b*c)) - d`", "`((a + b) * c) - d`"], [2], "先 (a+b)，再乘 c，最後減 d。", code=tst, sub=3)
M(22, "1-3", "下列六類運算，由先到後的正確計算順序是？",
  ["加減 → 乘除 → 正負號與 not → 括弧 → 指數 → and", "括弧 → 指數 → 正負號與 not → 乘除 → 加減 → and",
   "指數 → 乘除 → 正負號與 not → 括弧 → and → 加減", "乘除 → 括弧 → 正負號與 not → 指數 → and → 加減"], [1],
  "括弧最先，接著指數、正負號，再乘除、加減，邏輯運算子 and 最後。（補充：在 Python 中 not 的優先順序其實比比較運算子低，本題依原題的分類作答。）")

cnt = ('def count_letter(letter, letter_list):\n    count = 0\n    for ___(1)___\n        if ___(2)___\n            count += 1\n    return count\n\n'
       'letter_list = []  # 由檔案中取得，程式碼中並未顯示\nletter = input("你想要計算哪個字母的數量?")\nletter_count = count_letter(letter, letter_list)\n'
       'print("一共有: ", letter_count, " 個字母 " + letter)')
M(23, "2-2", "出版社要計算文字清單中含有特定字母的數量。空格 (1) 應填入？", ["`letter_list in word:`", "`word in letter_list:`", "`word == letter_list:`", "`word is letter_list:`"], [1],
  "for 迴圈的寫法是 `for 變數 in 序列:`，逐一取出清單中的每個 word。", code=cnt, sub=1)
M(23, "2-2", "出版社要計算文字清單中含有特定字母的數量。空格 (2) 應填入？", ["`word is letter:`", "`letter is word:`", "`word in letter:`", "`letter in word:`"], [3],
  "要檢查「字母是否出現在這個字裡」，用成員運算子 `letter in word`。", code=cnt, sub=2)

car = ('# 車輛出租計算機\nontime = input("車子是在晚上11點前返還的嗎? y 或 n").lower()\ndays_rented = int(input("車子出租了幾天?"))\n'
       'day_rented = input("車子是在星期幾出租?").capitalize()\ncost_per_day = 100\nif ontime ___(1)___\n    days_rented += 1\n'
       'if day_rented ___(2)___\n    total = (days_rented * cost_per_day) * 0.9\nelif day_rented ___(3)___\n    total = (days_rented * cost_per_day) * 0.8\n'
       'else:\n    total = days_rented * cost_per_day\nprint("車輛的租借費用為 : $", total)')
car_stem = "租車費每天 100 元；晚上 11 點後才還車要多收一天；星期天租打 9 折、星期四租打 8 折。"
M(24, "2-1", car_stem + "空格 (1) 應填入？", ['`!="n":`', '`=="n":`', '`=="y":`'], [1], "問題是「是否在 11 點前返還」，回答 n（沒有準時）才要多收一天。", code=car, sub=1)
M(24, "2-1", car_stem + "空格 (2) 應填入？", ['`=="Sunday":`', '`>="Sunday":`', '`is "Sunday":`'], [0], "比較字串內容要用 `==`；`is` 比較的是是否為同一個物件。", code=car, sub=2)
M(24, "2-1", car_stem + "空格 (3) 應填入？", ['`=="Thursday":`', '`<="Thursday"`', '`is "Thursday":`'], [0], "同樣用 `==` 比較字串，而且結尾要有冒號。", code=car, sub=3)

sd = ('def safe_divide(numerator, denominator):\n    ___(1)___\n        print("你少填了被除數或除數")\n    ___(2)___\n'
      '        print("除數為零會產生錯誤")\n    else:\n        return numerator / denominator')
M(25, "2-1", "安全的除法函式要先檢查參數。空格 (1) 應填入？",
  ["`if numerator is None or denominator is None:`", "`if numerator is None and denominator is None:`", "`if numerator = None or denominator = None:`", "`if numerator = None and denominator = None:`"], [0],
  "任何一個沒填就要提示，用 or；判斷 None 用 `is`，`=` 是指定不能放在 if 裡。", code=sd, sub=1)
M(25, "2-1", "安全的除法函式要先檢查參數。空格 (2) 應填入？",
  ["`elif denominator == 0:`", "`elif denominator = 0:`", "`elif denominator != 0:`", "`elif denominator in 0:`"], [0], "除數等於 0 時要提示錯誤，比較用 `==`。", code=sd, sub=2)

for i, (expr, ans, why) in enumerate([("a / b", 0, "`/` 是真除法：11 / 5 = 2.2。"), ("a // b", 1, "`//` 取整數商：11 // 5 = 2。"), ("a % b", 2, "`%` 取餘數：11 % 5 = 1。")], 1):
    M(26, "1-4", f"`a = 11`、`b = 5`，`print({expr})` 的結果是？", [OUT("2.2"), OUT("2"), OUT("1")], [ans], why,
      code=f"a = 11\nb = 5\nprint({expr})", verify=True, sub=i)

M(27, "2-2", "老闆要求你對下列程式碼除錯，執行後會印出什麼？",
  [OUT("party\ngreeting\nbirthday\ncake"), OUT("party\ncake\nbirthday\nbirthday"), OUT("birthday\nparty\ngreeting\ncake"), OUT("birthday\ngreeting\nparty\ncake")], [1],
  "x=0：0%4==0 印 party；x=1：1-2<0 印 cake；x=2、3：前兩個條件都不成立，2/3、3/3 也不等於 0，印 birthday。",
  code='x = 0\nwhile x < 4:\n    if x % 4 == 0:\n        print("party")\n    elif x - 2 < 0:\n        print("cake")\n    elif x / 3 == 0:\n        print("greeting")\n    else:\n        print("birthday")\n    x = x + 1', verify=True)
M(28, "1-4", "下列程式碼會印出什麼？", [OUT("4"), OUT("5"), OUT("True"), OUT("False")], [2],
  "`in` 檢查元素是否在串列中，回傳布林值；4 在串列裡，所以是 True。", code="aList = [0, 1, 2, 3, 4]\nprint(4 in aList)", verify=True)

isq = 'aList = ["a", "b", "c", "d", "e"]\nbList = [1, 2, 3, 4, 5]\nprint(aList is bList)\nprint(aList == bList)\naList = bList\nprint(aList is bList)\nprint(aList == bList)'
for i, (nth, ans, why) in enumerate([
        ("第一次", 1, "兩個不同的串列物件，`is` 為 False。"), ("第二次", 1, "內容不同，`==` 為 False。"),
        ("第三次", 0, "`aList = bList` 讓兩個名字指向同一個物件，`is` 為 True。"), ("第四次", 0, "同一個物件，內容當然相等。")], 1):
    M(29, "1-4", f"執行下列程式碼，{nth} print 會顯示什麼？", ["True", "False"], [ans], why, code=isq, sub=i)

M(30, "1-4", "比較數字的程式如下，哪些敘述正確？（選三項）",
  ["第 03 行的語法是不正確的比較", "第 06 行只有 n1 小於 n2 時才會印出", "第 08 行只有 n1 大於 n2 時才會印出", "第 09 行的語法是不正確的比較"], [0, 2, 3],
  "第 03 行比較要用 `==`；第 05 行是 `<=`，相等時第 06 行也會印出；第 09 行 `<>` 在 Python 3 已不存在，要用 `!=`。",
  code='01 n1 = eval(input("請輸入第一個數字: "))\n02 n2 = eval(input("請輸入第二個數字: "))\n03 if n1 = n2:\n04     print("這二個數字是相等的.")\n'
       '05 if n1 <= n2:\n06     print("數字1 小於 數字2.")\n07 if n1 > n2:\n08     print("數字1 大於 數字2.")\n09 if n2 <> n1:\n10     print("這二個數字是不相同的.")')

# ══════════════ 二、決策和迴圈 ══════════════
gr = ('# 成績等級轉換器（90 以上甲等、80 以上乙等、70 以上丙等、60 以上丁等，其餘不及格）\ngrade = int(input("請輸入數字等級"))\n___(1)___\n    letter_grade = \'甲等\'\n'
      "___(2)___\n    letter_grade = '乙等'\n___(3)___\n    letter_grade = '丙等'\n___(4)___\n    letter_grade = '丁等'\nelse:\n    letter_grade = '不及格'\n"
      'print("你的成績為 :", letter_grade)')
M(31, "2-1", "依分數顯示等級（輸入 90 是甲等、89 是乙等）。空格 (1) 應填入？", ["`if grade <= 90:`", "`if grade >= 90:`", "`elif grade > 90:`", "`elif grade >= 90:`"], [1], "第一個條件要用 if，90 分也算甲等所以用 `>=`。", code=gr, sub=1)
for i, n in [(2, 80), (3, 70), (4, 60)]:
    M(31, "2-1", f"依分數顯示等級（輸入 90 是甲等、89 是乙等）。空格 ({i}) 應填入？", [f"`if grade > {n}:`", f"`if grade >= {n}:`", f"`elif grade > {n}:`", f"`elif grade >= {n}:`"], [3],
      f"接續前面的條件要用 elif（用 if 會重新判斷、覆蓋結果），{n} 分本身也要包含，所以用 `>=`。", code=gr, sub=i)

rt = 'def get_rating(age):\n    rating = ""\n    if ___(1)___\n    elif ___(2)___\n    elif ___(3)___\n    else ___(4)___\n    return rating'
rt_stem = "電影分級：18 歲以上限制級、13～17 歲輔導級、12 歲以下普通級、年齡未知顯示未知。"
rt_opts = ['`age < 13: rating = "普通級"`', '`age < 18: rating = "輔導級"`', '`: rating = "限制級"`', '`age == None: rating = "未知"`']
for i, (ans, why) in enumerate([(3, "要先判斷年齡未知（None），否則拿 None 和數字比大小會出錯。"), (0, "接著由小到大判斷，先判斷 13 歲以下。"),
                                (1, "已排除 13 歲以下，剩下小於 18 的就是輔導級。"), (2, "其餘（18 歲以上）放在 else，else 後面直接接冒號。")], 1):
    M(32, "2-1", rt_stem + f"空格 ({i}) 應填入？", rt_opts, [ans], why, code=rt, sub=i)

rr = 'def reResult(a):\n    ___(1)___\n        answer = "值是負數"\n    ___(2)___\n        ___(3)___\n            answer = "值是正數"\n        ___(4)___\n            answer = "值是零"\n    return answer'
rr_opts = ["`if a < 0:`", "`if a > 0:`", "`else:`", "`elif:`"]
for i, (ans, why) in enumerate([(0, "先判斷是否為負數。"), (2, "不是負數的情況放在外層 else。"), (1, "在 else 裡再判斷是否大於 0（巢狀判斷）。"), (2, "其餘就是 0；`elif` 後面一定要有條件，不能單獨寫。")], 1):
    M(33, "2-1", f"判斷負數、正數、零的函式（巢狀 if）。空格 ({i}) 應填入？", rr_opts, [ans], why, code=rr, sub=i)

tk = "def ticket_fee(age, school):\n    fee = 0\n    ___(1)___\n        fee = 60\n    ___(2)___\n        ___(3)___\n            fee = 120\n        else:\n            fee = 180\n    return fee"
tk_stem = "電影票：5 歲以下免費；5 歲以上學生 60 元；5～17 歲非學生 120 元；17 歲以上非學生 180 元。"
tk_opts = ["`if age >= 5 and school == True:`", "`if age >= 5 and school == False:`", "`if age <= 17:`"]
for i, (ans, why) in enumerate([(0, "先處理 5 歲以上的學生。"), (1, "再處理 5 歲以上的非學生（5 歲以下都不符合，fee 維持 0）。"), (2, "非學生中 17 歲以下是 120 元，其餘 180 元。")], 1):
    M(34, "2-1", tk_stem + f"空格 ({i}) 應填入？", tk_opts, [ans], why, code=tk, sub=i)

dg = ('num = int(input("請輸入一個正整數:"))\ndigits = "0"\nif num > 0:\n    ___(1)___\n        digits = "1"\n    ___(2)___\n        digits = "2"\n    ___(3)___\n'
      '        digits = ">2"\n    print(digits + " 位數.")\nelse:\n    print("輸入值並不是正整數")')
M(35, "2-1", "判斷正整數是 1 位數、2 位數或 2 位數以上。空格 (1) 應填入？", ["`if num < 10:`", "`if num < 10`", "`if num > -10 and num < 10:`", "`if num > -100 and num < 100:`"], [0],
  "已經確定 num > 0，只要判斷小於 10；if 後面要有冒號。", code=dg, sub=1)
M(35, "2-1", "判斷正整數是 1 位數、2 位數或 2 位數以上。空格 (2) 應填入？", ["`if num < 100:`", "`if num < 100`", "`elif num < 100:`", "`elif num > -100 and num < 100:`"], [2],
  "接續前一個條件用 elif；用 if 的話 5 也會被改成 2 位數。", code=dg, sub=2)
M(35, "2-1", "判斷正整數是 1 位數、2 位數或 2 位數以上。空格 (3) 應填入？", ["`elif num > 100`", "`if:`", "`else:`", "`elif:`"], [2],
  "其餘情況用 else（`elif num > 100` 會漏掉剛好 100，也沒有冒號）。", code=dg, sub=3)

gs = ('01 from random import randint\n02 target = randint(1, 100)\n03 chance = 1\n04 print("猜一個從1到100的整數. 你將有3機會.")\n05 ________\n'
      '06     guess = int(input("請輸入一個整數:"))\n07     if guess > target:\n08         print("數字太大了，猜低一點")\n09     elif guess < target:\n'
      '10         print("數字太小了，猜高一點")\n11     else:\n12         print("猜對了!")\n13         ________\n14     ________')
gs_opts = ["`while chance <= 3:`", "`while chance < 3:`", "`break`", "`pass`", "`chance += 1`", "`while chance < 3`", "`chance = 2`"]
gs_stem = "猜 1～100 的數字，最多猜三次，猜對就停止。"
M(36, "2-2", gs_stem + "第 05 行應使用哪個程式碼？", gs_opts, [0], "chance 從 1 開始，要能猜 1、2、3 次，條件是 `chance <= 3`。", code=gs, sub=1)
M(36, "2-2", gs_stem + "第 13 行應使用哪個程式碼？", gs_opts, [2], "猜對了要離開迴圈，用 break。", code=gs, sub=2)
M(36, "2-2", gs_stem + "第 14 行應使用哪個程式碼？", gs_opts, [4], "每猜一次要把次數加 1（這行和 if 同一層縮排）。", code=gs, sub=3)

ab = 'aList = [1, 2, 3]\nbList = ["a", "b", "c"]\n___(1)___\n    print("aList 中的值等於 bList")\n___(2)___\n    print("aList 中的值不等於 bList")'
ab_opts = ["`if aList == bList :`", "`if aList == bList`", "`else :`", "`else`"]
M(37, "2-1", "要讓下列 print 語法正確執行，空格 (1) 應填入？", ab_opts, [0], "if 條件後面一定要有冒號。", code=ab, sub=1)
M(37, "2-1", "要讓下列 print 語法正確執行，空格 (2) 應填入？", ab_opts, [2], "否則的情況用 else，後面同樣要有冒號。", code=ab, sub=2)

M(38, "2-1", "要檢查輸入的英文姓名是全部大寫、全部小寫或大小寫混合，應該用哪四段程式碼、依什麼順序排列？",
  ["A、E、B、D", "A、E、F、C", "A、B、E、D", "E、A、B、C"], [0],
  "先輸入（A），再判斷全大寫（E）、全小寫（B），其餘是大小寫混合（D）。",
  code='A. name = input("輸入你的英文姓名: ")\nB. elif name.lower() == name:\n       print(name, "是全部小寫.")\nC. else:\n       print(name, "是大寫.")\n'
       'D. else:\n       print(name, "是大小寫混合.")\nE. if name.upper() == name:\n       print(name, "是全部大寫.")\nF. else:\n       print(name, "是小寫.")')

sal = ('# 年薪 50 萬元以上的員工不加薪；其他人：新工資 = 目前工資 × 105% + 10000\n# salary_list 由員工資料庫中取得，程式碼不會顯示\n___(1)___\n'
       '    if salary_list[index] >= 500000:\n        ___(2)___\n    salary_list[index] = (salary_list[index] * 1.05) + 10000')
M(39, "2-2", "幫年薪不到 50 萬的員工加薪。空格 (1) 應填入？",
  ["`for index in range(len(salary_list)+1):`", "`for index in range(len(salary_list)-1):`", "`for index in range(len(salary_list)):`", "`for index in salary_list:`"], [2],
  "要用索引修改清單，索引範圍是 0 到長度-1，也就是 `range(len(salary_list))`。", code=sal, sub=1)
M(39, "2-2", "幫年薪不到 50 萬的員工加薪。空格 (2) 應填入？", ["`exit()`", "`continue`", "`break`", "`end`"], [1],
  "年薪 50 萬以上的人跳過這一圈、繼續處理下一位，用 continue；break 會讓後面的人都不處理。", code=sal, sub=2)

tt = '# 九九乘法表函式\ndef times_tables():\n    ___(1)___\n        ___(2)___\n            print(col * row, end = " ")\n        print()\n\n# 呼叫九九乘法表\ntimes_tables()'
M(40, "2-2", "顯示 2 到 9 所有乘法組合的九九乘法表。空格 (1) 應填入？", ["`for col in range(9):`", "`for col in range(2,10):`", "`for col in range(2,9,1):`", "`for col in range(10):`"], [1], "要產生 2～9，`range(2, 10)`（不含 10）。", code=tt, sub=1)
M(40, "2-2", "顯示 2 到 9 所有乘法組合的九九乘法表。空格 (2) 應填入？", ["`for row in range(9):`", "`for row in range(2,9,1):`", "`for row in range(2,10):`", "`for row in range(10):`"], [2], "內層同樣是 2～9。", code=tt, sub=2)

# ══════════════ 第 41 題起（MTA 模擬題 2） ══════════════
M(41, "2-2", "要顯示 2 到 100 的所有質數。程式中 [1]～[4] 的位置依序應放哪些程式碼片段？",
  ["B、G、C、E", "A、G、C、E", "B、F、C、E", "B、G、D、E"], [0],
  "每個 n 都要重設 is_prime（所以 is_prime = True 要放在 while 裡面，選 B）；整除判斷用 `%`（G）；找到因數就 break（C）；最後 n += 1（E）。",
  code="[1]\n    [2]\n            [3]\n    if is_prime == True:\n        print(n)\n    [4]\n\n程式碼片段：\n"
       "A. n = 2\n   is_prime = True\n   while n <= 100:\nB. n = 2\n   while n <= 100:\n       is_prime = True\nC. break\nD. continue\nE. n += 1\n"
       "F. for i in range(2, n):\n       if n / i == 0:\n           is_prime = False\nG. for i in range(2, n):\n       if n % i == 0:\n           is_prime = False")
M(42, "2-2", "search(nums, num) 要在清單中找出比 num 大的整數：找到就印出訊息並停止，找不到也要印出訊息。程式碼片段的正確順序是？",
  ["E、A、B、D、C", "E、A、B、C、D", "A、E、B、D、C", "E、B、A、D、C"], [0],
  "先定義函式（E），用迴圈逐一比較（A、B），找到就 break（D）；for 迴圈的 else（C）只有在沒有 break、正常跑完時才執行，剛好代表「找不到」。",
  code='A. for i in range(len(nums)):\nB.     if nums[i] > num:\n           print("{0}清單中找到比{1}的大值".format(nums, num))\nC. else:\n       print("{0}清單中找不到比{1}的大值".format(nums, num))\nD.         break\nE. def search(nums, num):')

pn = ('___(1)___\nparts = ""\n___(2)___\n    ___(3)___\n    product_no = input("輸入產品編號 (dd-dddd): ")\n    parts = product_no.split(\'-\')\n'
      "    if len(parts) == 2:\n        if len(parts[0]) == 2 and len(parts[1]) == 4:\n            if parts[0].isdigit() and parts[1].isdigit():\n                ___(4)___\n    print(valid)")
pn_stem = "驗證產品編號格式 dd-dddd（只能有數字和破折號），正確印 True、錯誤印 False，直接按 Enter 結束。"
M(43, "2-2", pn_stem + "空格 (1) 應填入？", ['`product_no = ""`', '`product_no = "sentinel"`'], [1], "先給一個非空字串的「哨兵值」，while 迴圈才會開始執行。", code=pn, sub=1)
M(43, "2-2", pn_stem + "空格 (2) 應填入？", ['`while product_no != "":`', '`while product_no != "sentinel":`'], [0], "使用者輸入空字串（直接按 Enter）時才結束迴圈。", code=pn, sub=2)
M(43, "2-2", pn_stem + "空格 (3) 應填入？", ["`valid = False`", "`valid = True`"], [0], "每一輪先假設格式錯誤，全部檢查都通過才改成 True。", code=pn, sub=3)
M(43, "2-2", pn_stem + "空格 (4) 應填入？", ["`valid = False`", "`valid = True`"], [1], "三層檢查都通過，格式正確。", code=pn, sub=4)

nl = "nList = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9]\nindex = 0\n___(1)___ (index < 10):\n    print(nList[index])\n    if nList[index] == 4:\n        ___(2)___\n    else:\n        ___(3)___"
nl_opts = ["while", "for", "if", "break"]
M(44, "2-2", "逐一查看數字清單，找到 4 時跳出。空格 (1) 應填入？", nl_opts, [0], "依條件重複執行用 while。", code=nl, sub=1)
M(44, "2-2", "逐一查看數字清單，找到 4 時跳出。空格 (2) 應填入？", nl_opts, [3], "找到 4 用 break 跳出迴圈。", code=nl, sub=2)
M(44, "2-2", "逐一查看數字清單，找到 4 時跳出。空格 (3) 應填入？", ["`continue`", "`break`", "`index += 1`", "`index = 1`"], [2], "沒找到就把索引加 1，否則會無窮迴圈。", code=nl, sub=3)

fl = "import os\nif ___(1)___:\n    file = open('theFile.txt')\n    ___(2)___\n    file.close()\nfile = ___(3)___\n___(4)___(\"這是檔案結尾\")\nfile.close()"
fl_stem = "檢查檔案是否存在：存在就顯示內容；不存在就建立；最後在檔案結尾加上「這是檔案結尾」。"
M(45, "3-1", fl_stem + "空格 (1) 應填入？", ["`isfile('theFile.txt')`", "`os.exist('theFile.txt')`", "`os.find('theFile.txt')`", "`os.path.isfile('theFile.txt')`"], [3], "檢查檔案是否存在用 `os.path.isfile()`。", code=fl, sub=1)
M(45, "3-1", fl_stem + "空格 (2) 應填入？", ["`output('theFile.txt')`", "`print(file.get('theFile.txt'))`", "`print(file.read())`", "`print('theFile.txt')`"], [2], "`file.read()` 讀出全部內容再 print。", code=fl, sub=2)
M(45, "3-1", fl_stem + "空格 (3) 應填入？", ["`open('theFile.txt', 'a')`", "`open('theFile.txt', 'a+')`", "`open('theFile.txt', 'w')`", "`open('theFile.txt', 'w+')`"], [0],
  "a 模式：檔案不存在會建立，存在就從結尾接著寫；w 會清空原內容。這裡只需要寫入，用 a 即可。", code=fl, sub=3)
M(45, "3-1", fl_stem + "空格 (4) 應填入？", ["`Append`", "`file.add`", "`file.write`", "`write`"], [2], "寫入檔案用檔案物件的 `write()` 方法。", code=fl, sub=4)

M(46, "3-1", "函式 get_file_message(file)：檔案不存在就回傳「檔案不存在」，存在就回傳第一行。程式碼片段的正確順序是？",
  ["D、A、C、E、B", "A、D、C、E、B", "D、C、A、E、B", "D、A、C、B、E"], [0],
  "先判斷存在（D），開檔（A）並回傳第一行（C）；否則（E）回傳「檔案不存在」（B）。",
  code="import os\ndef get_file_message(file):\n    # 依序放入下列程式碼片段\n\nA. with open(file, 'r') as file:\nB. return \"檔案不存在\"\nC. return file.readline()\nD. if os.path.isfile(file):\nE. else:")
M(47, "3-1", "程式要讀寫文字檔：檔案不存在就建立；已有內容就把文字加到最後。應使用哪個程式碼？",
  ['`open("file_data", "a+")`', '`open("file_data", "w+")`', '`open("file_data", "r+")`', '`open("file_data", "r")`'], [0],
  "a+ 可讀可寫、不存在會建立、寫入接在結尾；w+ 會清空，r+ 和 r 在檔案不存在時會出錯。")
M(48, "3-1", "逐行讀取並印出學生資料檔，遇到空行要忽略，讀完要關閉檔案。第 05、06 行應寫什麼？",
  [OUT("05     if line != '':\n06         if line != \"\\n\":"), OUT("05     if line != '\\n':\n06         if line != \"\":"),
   OUT("05     if line != '\\n':\n06         if line != None:"), OUT("05     if line != '':\n06         if line != \"\":")], [0],
  "readline() 讀到檔尾會回傳空字串 ''（這時要結束，走 else）；空行讀到的是 \"\\n\"（要略過不印）。所以外層判斷不是 ''、內層判斷不是 \"\\n\"。",
  code='01 students = open("students.txt", \'r\')\n02 eof = False\n03 while eof == False:\n04     line = students.readline()\n05\n06\n07             print(line.strip())\n08     else:\n09         print("檔案結束")\n10         eof = True\n11 students.close()')

ht = ('sum = count = done = 0\naverage = 0.0\nwhile (done != -1):\n    rating = ___(1)___\n    if rating == -1:\n        break\n    sum += rating\n    count += 1\n'
      'average = float(sum / count)\n___(2)___ + ___(3)___')
ht_stem = "輸入飯店評等（1～5，輸入 -1 結束），輸出平均星級並四捨五入到小數第二位。"
M(49, "3-2", ht_stem + "空格 (1) 應填入？", ['`print("請輸入評等 (1-5), 完成請輸入-1")`', '`float(input("請輸入評等 (1-5), 完成請輸入-1"))`', '`input("請輸入評等 (1-5), 完成請輸入-1")`', '`input "請輸入評等 (1-5), 完成請輸入-1")`'], [1],
  "要讀入並轉成數字才能和 -1 比較、相加，用 `float(input(...))`。", code=ht, sub=1)
M(49, "3-2", ht_stem + "空格 (2) 應填入？", ['`output("飯店的平均星級評等是:"`', '`console.input("飯店的平均星級評等是: "`', '`printline("飯店的平均星級評等是: "`', '`print("飯店的平均星級評等是: "`'], [3],
  "Python 輸出用 print。", code=ht, sub=2)
M(49, "3-2", ht_stem + "空格 (3) 應填入？", ["`format(average, '.2f'))`", "`format(average, '.2d'))`", "`{average, '.2f'}`", "`format.average.{2d}`"], [0],
  "`format(數值, '.2f')` 會得到小數兩位的字串，可以和前面的字串用 + 串接。", code=ht, sub=3)
M(50, "3-2", "執行下列程式碼，輸出是什麼？",
  [OUT("05-16-18\n1234567.89"), OUT("05-16-2018\n1,234,567.8900"), OUT("05-16-18\n1,234,567.89"), OUT("May-16-18\n1,234,567.89")], [2],
  "%m 月、%d 日、%y 兩位數年份；`,` 千分位、`.2f` 小數兩位。",
  code="import datetime\nd = datetime.datetime(2018, 5, 16)\nprint('{:%m-%d-%y}'.format(d))\nnum = 1234567.89\nprint('{:,.2f}'.format(num))", verify=True)

av = ('name = input("請輸入姓名")\nscore = count = sum = 0\nwhile (score != -1):\n    score = int(input("輸入你的分數: (輸入-1結束程式)"))\n    if score == -1:\n        break\n'
      '    sum += score\n    count += 1\naverage = sum / count\nprint("___(1)___, 你的平均分數是: ___(2)___ " % (name, average))')
av_stem = "輸出姓名與平均分數：姓名靠左對齊、不足 20 字元右側補空白；平均分數格式為 XXX.XX。"
M(51, "3-2", av_stem + "空格 (1) 應填入？", ["`%-20i`", "`%-20d`", "`%-20f`", "`%-20s`"], [3], "姓名是字串用 `%s`，`-20` 代表寬度 20、靠左對齊。", code=av, sub=1)
M(51, "3-2", av_stem + "空格 (2) 應填入？", ["`%1.6s`", "`%6.2f`", "`%6.2d`", "`%2.6f`"], [1], "總寬度 6（3 位整數 + 小數點 + 2 位小數）、小數 2 位：`%6.2f`。", code=av, sub=2)

veg_data = "Potatos,5.4,2.33\nCarrots,2.5,1.50\nCorns,5.2,5.96\n"
veg_ok = 'print("{0:10s}{1:5.1f}{2:7.2f}".format(fields[0], eval(fields[1]), eval(fields[2])))'
M(52, "3-2", "要把蔬菜資料印成表格：名稱 10 格靠左；重量 5 格靠右、小數 1 位；價格 7 格靠右、小數 2 位。第 05 行應寫什麼？",
  [f"`{veg_ok}`", '`print("{10:0}{5:1f}{7:2f}".format(fields[0], eval(fields[1]), eval(fields[2])))`',
   '`print("{0:5.1f}{1:10s}{2:7.2f}".format(fields[0], eval(fields[1]), eval(fields[2])))`', '`print("{0:10s}{1:7.2f}{2:5.1f}".format(fields[0], eval(fields[1]), eval(fields[2])))`'], [0],
  "大括號裡冒號前是第幾個參數（0、1、2），冒號後是格式：`10s` 字串寬 10（字串預設靠左）、`5.1f`、`7.2f`（數字預設靠右）。"
  "已修正原解答的錯誤：原題片段 `{0:-10s}` 在 Python 3 會出現 ValueError（字串不能指定正負號），改用 `{0:10s}`。",
  code="01 def print_table(file):\n02     data = open(file, 'r')\n03     for record in data:\n04         fields = record.split(\",\")\n05         ________\n\n輸出範例：\nPotatos     5.4   2.33\nCarrots     2.5   1.50\nCorns       5.2   5.96")
M(53, "3-2", "電商程式要以逗號分隔輸出：字串用雙引號括起來、數字不加引號。下列哪三個寫法正確？（選三項）",
  ["`print('\"{0}\",{1}'.format(product, qty))`", "`print('\"' + product + '\",' + qty)`", "`print('\"%s\",%s' % (product, qty))`", '`print("{0},{1}".format(product, qty))`', "`print(product + ',' + qty)`"], [0, 1, 2],
  "前三個都會在產品名稱外加上雙引號，後面接逗號和數量；後兩個沒有加雙引號。（qty 是 input 得到的字串，所以可以直接用 + 串接。）",
  code='product = input("輸入產品名稱: ")\nqty = input("輸入數量: ")')
M(54, "3-2", "要接受使用者輸入並印到螢幕上，第 02 行應寫什麼？",
  ["`product_name = input()`", "`input(product_name)`", '`input("product_name")`', "`name = product_input`"], [0],
  "把 input() 的結果指定給 product_name，第 03 行才能印出。", code='01 print("請輸入產品名稱:")\n02\n03 print(product_name)')

# ══════════════ 四、文件和結構 ══════════════
M(55, "4-1", "把舊程式碼轉移到 Python，哪個加註解的寫法正確？",
  [OUT("// 返回公司帳戶的目前營業額\ndef get_saletotal():\n    return saletotal"), OUT("def get_saletotal():\n    /* 返回公司帳戶的目前營業額 */\n    return saletotal"),
   OUT("' 返回公司帳戶的目前營業額\ndef get_saletotal():\n    return saletotal"), OUT("def get_saletotal():\n    # 返回公司帳戶的目前營業額\n    return saletotal")], [3],
  "Python 的單行註解用 `#`；`//`、`/* */` 是其他語言（C、Java）的寫法，`'` 是 VB 的寫法。")
M(56, "4-1", "開發 Python 程式時，如何在程式碼中加入註解？",
  ["把註解放在最後一行程式碼之後，用空行隔開", "把註解放在第一行程式碼之前，用空白行隔開", "把註解放在任何一行的 ' 符號之後", "把註解放在任何一行的 # 符號之後"], [3],
  "`#` 之後到行尾都是註解，可以單獨一行，也可以接在程式碼後面。")
M(57, "4-1", "計算矩形面積的函式加了下列註解，哪些敘述正確？（選兩項）",
  ["01 到 04 行在語法檢查時會被忽略", "02 和 03 行中的 # 可以省略", "06 行中的字串會被當成註解", "07 行包含行內註解"], [0, 3],
  "# 開頭的行會被忽略；拿掉 # 那兩行就變成錯誤的程式碼；06 行是用引號包起來指定給變數的字串，不是註解；07 行 return 後面的 `# x*y` 是行內註解。",
  code='01 # area_rectangle 函式計算矩形面積\n02 # x 是長\n03 # y 是寬\n04 # 返回 x*y 的值\n05 def area_rectangle(x, y):\n06     comment = "# 返回值"\n07     return x*y  # x*y')
M(58, "4-2", "記錄跑步距離的程式需要兩個函式，第 01 行和第 04 行應分別使用哪個寫法？（選兩項）",
  ["`01 def get_name():`", "`01 def get_name(runner):`", "`01 def get_name(name):`", "`04 def calc_calories():`", "`04 def calc_calories(kms, burn_rate):`", "`04 def calc_calories(kms, calories_per_km):`"], [0, 5],
  "第 10 行呼叫 get_name() 沒有傳參數；函式內用到的變數是 kms 和 calories_per_km，所以參數要叫這兩個名字。",
  code='01\n02     name = input("請輸入你的姓名。")\n03     return name\n04\n05     calories = kms * calories_per_km\n06     return calories\n07 distance = int(input("你這週跑了幾公里?"))\n'
       '08 burn_rate = 80\n09 runner = get_name()\n10 calories_burned = calc_calories(distance, burn_rate)\n11 print(runner, ", 你燃燒了大約 ", calories_burned, " 卡路里.")')
M(59, "4-2", "遊戲加分函式的要求：沒有指定 points 時 points 等於 1；plus 為 True 時 points 加倍。下列哪些敘述正確？（選兩項）",
  ["為了符合要求，必須把 01 行改成 `def add_score(score, plus, points = 1):`", "一旦某個參數定義了預設值，它右側的參數也都必須定義預設值",
   "如果只用兩個參數呼叫函式，第三個參數的值會是 None", "03 行的結果會改變 06 行變數 points 的值"], [0, 1],
  "要有預設值就得寫 `points = 1`；有預設值的參數必須放在沒有預設值的參數後面；少傳參數又沒預設值會出現 TypeError；函式內的 points 是區域變數，不影響外面的 points。",
  code="01 def add_score(score, plus, points):\n02     if plus == True:\n03         points = points * 2\n04     score = score + points\n05     return score\n06 points = 5\n07 score = 10\n08 new_score = add_score(score, True, points)")
cs = "___(1)___ ___(2)___\n    current += value\n    ___(3)___"
cs_stem = "函式名為 calc_score，接收目前分數與一個值，把值加到目前分數上並回傳新分數。"
M(60, "4-2", cs_stem + "空格 (1) 應填入？", ["`calc_score`", "`def calc_score`", "`return calc_score`"], [1], "定義函式用 def。", code=cs, sub=1)
M(60, "4-2", cs_stem + "空格 (2) 應填入？", ["`(current, value):`", "`():`", "`(current, value)`", "`()`"], [0], "要接收兩個參數，結尾要有冒號。", code=cs, sub=2)
M(60, "4-2", cs_stem + "空格 (3) 應填入？", ["`pass current`", "`return current`", "`return`", "`pass`"], [1], "用 return 回傳新分數。", code=cs, sub=3)

# ══════════════ 五、疑難排解與錯誤處理 ══════════════
M(61, "5-2", "評估這段敘述：「fileIn.txt 檔不存在。在執行時這個程式碼將執行而不出錯。」若正確請選「不需要改變」，否則選出正確的說法。",
  ["不需要改變", "程式碼執行，但產生邏輯錯誤", "程式碼將產生執行階段錯誤", "程式碼將產生語法錯誤"], [0],
  "開檔失敗引發的 IOError 被 except 接住，只會印出「檔案不存在」，程式不會出錯中止。",
  code="try:\n    file1 = open(\"fileIn.txt\", 'r')\n    file2 = open(\"fileOut.txt\", 'w+')\nexcept IOError:\n    print('檔案不存在')\nelse:\n    i = 1\n    for line in file1:\n"
       "        print(line.rstrip())\n        file2.write(\"line \" + str(i) + \": \" + line)\n        i = i + 1\n    file1.close()\n    file2.close()")
M(62, "5-1", "玩具機器車的程式讓車子沿著圓圈不停的跑。程式碼中存在哪個錯誤？",
  ["05 行導致執行階段錯誤，因為運算式不完整", "05 行有語法錯誤，因為條件式應該為 (fire == True)", "07 行因為除以零引起執行階段錯誤", "08 行有語法錯誤，因為 += 是無效語法"], [2],
  "第 06 行判斷 move == 0 成立後，第 07 行就用 move（0）當除數，產生 ZeroDivisionError。",
  code="01 import math\n02 # default motion for robot car\n03 fire = True\n04 move = 0\n05 while(fire):\n06     if move == 0:\n07         turnValue = math.pi / move\n08         move += 5\n09     else:\n10         turnValue = 0\n11         move = 0")
sc = ('scores = [80, 90, 75, 85]\ncount = 0\nsum = 0\n# 原本有兩個錯誤的程式：\n# for index in range(0, len(scores) - 1)):\n#     ...\n#     average = sum // count\n'
      'for index in range ___(1)___\n    count += 1\n    sum += scores[index]\naverage = ___(2)___\nprint("總計分數是:", sum)\nprint("平均分數是:", average)')
M(63, "5-1", "計算總分與平均的程式有兩個錯誤，空格 (1) 應填入？", ["`(size(scores)):`", "`(size(scores)-1):`", "`(len(scores)+1):`", "`(len(scores)):`"], [3],
  "Python 沒有 size()；索引範圍是 0～長度-1，用 `range(len(scores))` 才不會漏掉最後一個。", code=sc, sub=1)
M(63, "5-1", "計算總分與平均的程式有兩個錯誤，空格 (2) 應填入？", ["`sum/count`", "`sum**count`", "`sum*count`"], [0], "平均要保留小數用 `/`；原本的 `//` 會捨去小數。", code=sc, sub=2)
M(64, "5-1", "讀取並列印檔案每一行的函式有縮排問題，是哪三行？（選三項）",
  ["Line 01", "Line 02", "Line 03", "Line 04", "Line 05", "Line 06", "Line 07", "Line 08"], [5, 6, 7],
  "while 迴圈要在檔案存在（if）的區塊裡才能讀檔，所以 06 行要再縮排一層，07、08 行也要跟著再縮排。",
  code="01 import os\n02 def read_file(filename):\n03   line = None\n04   if os.path.isfile(filename):\n05     datafile = open(filename, 'r')\n06   while line != '':\n07     line = datafile.readline()\n08     print(line)")
nm = "01 numList = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9]\n02 i = 0\n03 while (i < 10)\n04     print(numList[i])\n05\n06     if numList(i) = 6\n07         break\n08     else:\n09         i += 1"
M(65, "5-1", "測試時發現錯誤，第 03 行應改成？", ["`while (i < 10) :`", "`while [i < 10]`", "`while (i < 5) :`", "`while [i < 5]`"], [0], "while 條件後面少了冒號。", code=nm, sub=1)
M(65, "5-1", "測試時發現錯誤，第 06 行應改成？", ["`if numList[i] == 6`", "`if numList[i] == 6 :`", "`if numList(i) = 6 :`", "`if numList(i) != 6`"], [1], "取串列元素用中括號、比較用 `==`，而且要有冒號。", code=nm, sub=2)
M(66, "5-2", "關於 try 敘述，下列哪些正確？（選三項）",
  ["try 中可以有一個或多個 except 子句", "try 中可以有一個沒有 except 子句的 finally 子句", "try 中可以同時有 finally 子句與 except 子句", "try 中可以有一個或多個 finally 子句"], [0, 1, 2],
  "except 可以有多個；`try…finally` 不寫 except 是合法的；except 與 finally 可以同時存在；finally 最多只能有一個。"
  "已修正原解答的錯誤：原解答認為「沒有 except 的 finally」不正確，但 Python 允許 try/finally 的寫法。")
ti = 'while True:\n    ___(1)___\n        x = int(input("請輸入一個數字: "))\n        break\n    ___(2)___ ValueError:\n        print("這不是一個有效的數字. 再試一次...")'
M(67, "5-2", "輸入值無法轉成整數時要正確處理錯誤。空格 (1) 應填入？", ["`try:`", "`else:`", "`except:`", "`raise:`", "`finally:`"], [0], "可能出錯的程式放在 try 區塊。", code=ti, sub=1)
M(67, "5-2", "輸入值無法轉成整數時要正確處理錯誤。空格 (2) 應填入？", ["`try`", "`else`", "`except`", "`raise`", "`finally`"], [2], "`except ValueError:` 接住轉換失敗的錯誤。", code=ti, sub=2)

# ══════════════ 六、模組與工具 ══════════════
M(68, "6-1", "要使用 datetime 模組中的 datetime，並設定替代名稱 dt，應使用哪個寫法？",
  ["`from datetime as dt`", "`from datetime import datetime as dt`", "`import datetime from datetime as dt`", "`import datetime.datetime as dt`"], [1],
  "語法是 `from 模組 import 名稱 as 別名`。")
M(69, "6-1", "執行下列程式時第 03 行出錯，原因是什麼？",
  ["你需要匯入 os 模組", "path 方法並不存在 os 模組中", "path 物件中不存在 isfile 方法", "isfile 方法不接受一個參數"], [0],
  "程式用到 os.path.isfile，但沒有先 `import os`，會出現 NameError。",
  code="01 def print_file(filename):\n02     line = None\n03     if os.path.isfile(filename):\n04         data = open(filename, 'r')\n05         for line in data:\n06             print(line)")
M(70, "6-1", "要產生最小 11、最大 20 的隨機整數，應使用哪兩種寫法？（選兩項）",
  ["`random.randrange(11, 21, 1)`", "`random.randrange(11, 20, 1)`", "`random.randint(11, 20)`", "`random.randint(11, 21)`"], [0, 2],
  "randrange 不包含終止值，要寫 21；randint 包含兩端，寫 20。")
M(71, "6-1", "要產生 0.0 到 1.0 之間的隨機浮點數，應使用哪個寫法？",
  ["`random.random()`", "`random.randrange(0.0, 1.0)`", "`random.randrange()`", "`random.randint(0, 1)`"], [0],
  "random() 回傳 0.0 ≤ x < 1.0 的浮點數；randrange 只能用整數，randint(0, 1) 只會得到 0 或 1。")
M(72, "6-2", "要產生 2 的倍數、最小 2、最大 50 的隨機數，哪兩個寫法符合要求？（選兩項）",
  [OUT("from random import randint\nprint(randint(1, 25) * 2)"), OUT("from random import randint\nprint(randint(1, 50))"),
   OUT("from random import randrange\nprint(randrange(2, 51, 2))"), OUT("from random import randrange\nprint(randrange(2, 51, 1))")], [0, 2],
  "1～25 乘以 2 得到 2～50 的偶數；randrange(2, 51, 2) 從 2 開始每次加 2，到 50 為止。")
M(73, "6-2", "函式要把傳入的浮點數取絕對值，再無條件進位成整數，應使用哪兩個數學函式？（選兩項）",
  ["`math.fabs(x)`", "`math.floor(x)`", "`math.fmod(x)`", "`math.ceil(x)`", "`math.frexp(x)`"], [0, 3],
  "fabs 取絕對值（浮點數）；ceil 無條件進位；floor 是無條件捨去。")


# ══════════════ 驗證 ══════════════
def run(code):
    buf = io.StringIO()
    cwd = os.getcwd()
    with tempfile.TemporaryDirectory() as d:
        os.chdir(d)
        try:
            with contextlib.redirect_stdout(buf):
                exec(compile(code, "<q>", "exec"), {"__name__": "__q__"})
        finally:
            os.chdir(cwd)
    return buf.getvalue().rstrip("\n")


def extra_checks():
    """把幾個「答案就是一段程式」的題目實際組起來跑，確認正解真的能用"""
    errs = []
    # 11：反轉字串
    ns = {}
    exec("def r(b):\n    f = ''\n    for index in range(len(b)-1,-1,-1):\n        f += b[index]\n    return f", ns)
    if ns["r"]("klim") != "milk":
        errs.append("MTA-11 反轉結果錯誤")
    # 52：蔬菜表格（修正後的格式）
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "veg.txt")
        open(p, "w").write(veg_data)
        out = run(f"def print_table(file):\n    data = open(file, 'r')\n    for record in data:\n        fields = record.split(',')\n        {veg_ok}\nprint_table({p!r})")
        if out.split("\n")[0] != "Potatos     5.4   2.33":
            errs.append(f"MTA-52 輸出不符：{out!r}")
        try:
            run('print("{0:-10s}".format("x"))')
            errs.append("MTA-52 原題格式竟然沒出錯")
        except ValueError:
            pass
    # 66：try/finally 沒有 except 是合法的
    compile("try:\n    pass\nfinally:\n    pass", "<t>", "exec")
    # 41：質數程式
    out = run("n = 2\nwhile n <= 30:\n    is_prime = True\n    for i in range(2, n):\n        if n % i == 0:\n            is_prime = False\n            break\n    if is_prime == True:\n        print(n)\n    n += 1")
    if out.split() != ["2", "3", "5", "7", "11", "13", "17", "19", "23", "29"]:
        errs.append("MTA-41 質數程式錯誤")
    # 70、72：隨機數範圍
    import random
    a = {random.randrange(11, 21, 1) for _ in range(3000)} | {random.randint(11, 20) for _ in range(3000)}
    if min(a) != 11 or max(a) != 20:
        errs.append("MTA-70 範圍錯誤")
    b = {random.randint(1, 25) * 2 for _ in range(3000)} | {random.randrange(2, 51, 2) for _ in range(3000)}
    if b != set(range(2, 51, 2)):
        errs.append("MTA-72 範圍錯誤")
    return errs


def main(out_path):
    errors = extra_checks()
    seen = set()
    for x in Q:
        if x["code"] in seen:
            errors.append(f"{x['code']} 重複")
        seen.add(x["code"])
        o, a = x["options"], x["answer"]
        if len(set(o)) != len(o):
            errors.append(f"{x['code']} 選項重複")
        if not a or any(i < 0 or i >= len(o) for i in a):
            errors.append(f"{x['code']} 答案索引錯誤")
        if x["qtype"] == "multi" and f"選{'兩三四'[len(a) - 2]}項" not in x["stem"]:
            errors.append(f"{x['code']} 多選題要寫明選幾項")
        if x["verify"]:
            actual = run(x["code_snippet"])
            outs = [s[3:-3] if s.startswith("```") else s for s in o]
            if outs[a[0]] != actual:
                errors.append(f"{x['code']} 正解 {outs[a[0]]!r} ≠ 實際輸出 {actual!r}")
            if actual in [s for i, s in enumerate(outs) if i != a[0]]:
                errors.append(f"{x['code']} 有其他選項也等於實際輸出")
    nos = sorted({x["no"] for x in Q})
    if nos != list(range(1, 74)):
        errors.append(f"題號不完整：{set(range(1, 74)) - set(nos)}")
    if errors:
        print("\n".join(errors))
        sys.exit(1)

    def codes(pred):
        return [x["code"] for x in Q if pred(x)]

    unit_names = {"1": "資料類型和運算子", "2": "決策和迴圈", "3": "輸入和輸出", "4": "文件和結構", "5": "疑難排解和錯誤處理", "6": "模組和工具"}
    exams = [
        {"code": "MTA1", "title": "MTA 模擬題 1", "sort_order": 11, "time_limit_min": 0,
         "description": "MTA 98-381 模擬題第 1～40 題（填空題的每個空格各算一題）。", "question_codes": codes(lambda x: x["no"] <= 40)},
        {"code": "MTA2", "title": "MTA 模擬題 2", "sort_order": 12, "time_limit_min": 0,
         "description": "MTA 98-381 模擬題第 41～73 題（填空題的每個空格各算一題）。", "question_codes": codes(lambda x: x["no"] > 40)},
    ]
    # 依講義的章節分單元（題號範圍）
    ranges = {"1": (1, 30), "2": (31, 44), "3": (45, 54), "4": (55, 60), "5": (61, 67), "6": (68, 73)}
    for i, (d, nm) in enumerate(unit_names.items(), 1):
        lo, hi = ranges[d]
        cs_ = codes(lambda x, lo=lo, hi=hi: lo <= x["no"] <= hi)
        exams.append({"code": f"U{d}", "title": f"MTA 單元{'一二三四五六'[i - 1]}：{nm}", "sort_order": 20 + i,
                      "time_limit_min": 0, "description": f"MTA 模擬題中屬於「{nm}」的題目，共 {len(cs_)} 題。", "question_codes": cs_})
    # 一併帶入 ITS 小節定義（匯入時以小節代號對應，內容與 its.json 相同）
    its_path = os.path.join(os.path.dirname(out_path), "its.json")
    sections = json.load(open(its_path, encoding="utf-8"))["sections"] if os.path.exists(its_path) else []
    data = {"sections": sections, "questions": [{k: v for k, v in x.items() if k not in ("verify", "no")} for x in Q], "exams": exams}
    json.dump(data, open(out_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    nv = sum(1 for x in Q if x["verify"])
    print(f"✓ MTA 73 題原題 → {len(Q)} 個作答項目（{nv} 題執行驗證、另有 6 組程式組合驗證）")
    for e in exams:
        print(f"  {e['code']} {e['title']}：{len(e['question_codes'])} 題、不限時")
    print(f"→ {out_path}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "its_mta.json")
