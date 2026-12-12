# 第 7～9 類題庫原始資料（測資由 Notion 截圖轉錄，參考解答已修復格式）
# 第 9 類的檔案內容：截圖只看得到輸出，檔案內容依輸出反推補上（PY907、PY908 為平台自行撰寫的文章，計數與截圖相同）

DEFAULT_NOTE = "此解答僅為其中一種解題方式，供參考。"

UNITS = [
    {"code": "PY7", "title": "第7類：數組（Tuple）、集合（Set）與詞典（Dictionary）", "sort_order": 7},
    {"code": "PY8", "title": "第8類：字串（String）的運作", "sort_order": 8},
    {"code": "PY9", "title": "第9類：檔案與異常處理", "sort_order": 9},
]

Q = []

# ───────────────────────── 第 7 類 ─────────────────────────
Q.append(dict(
    code="PY701", unit="PY7", title="數組合併與統計",
    description="請撰寫一程式，輸入數個整數並儲存至串列中，以輸入-9999為結束點（串列中不包含-9999），再將此串列轉換成數組，最後顯示該數組以及其長度（Length）、最大值（Max）、最小值（Min）、總和（Sum）。",
    input_spec="數個整數，以 -9999 結束", output_spec="數組、長度、最大值、最小值、總和",
    solution="""nums = []
n = int(input())
while n != -9999:
    nums.append(n)
    n = int(input())
t = tuple(nums)
print(t)
print('Length:', len(t))
print('Max:', max(t))
print('Min:', min(t))
print('Sum:', sum(t))
""",
    samples=[("-4\n0\n37\n19\n26\n-43\n9\n-9999", "(-4, 0, 37, 19, 26, -43, 9)\nLength: 7\nMax: 37\nMin: -43\nSum: 44")],
    hidden=["5\n-9999", "1\n1\n2\n3\n-9999"],
))

Q.append(dict(
    code="PY702", unit="PY7", title="數組合併排序",
    description="請撰寫一程式，輸入並建立兩組數組，各以-9999為結束點（數組中不包含-9999）。將此兩數組合併並從小到大排序之，顯示排序前的數組和排序後的串列。",
    input_spec="兩組整數，各以 -9999 結束", output_spec="合併後排序前的數組、排序後的串列",
    solution="""t1 = ()
print('Create tuple1:')
while True:
    n = int(input())
    if n == -9999:
        break
    t1 += (n,)
t2 = ()
print('Create tuple2:')
while True:
    n = int(input())
    if n == -9999:
        break
    t2 += (n,)
t1 += t2
print('Combined tuple before sorting:', t1)
lst = list(t1)
lst.sort()
print('Combined list after sorting:', lst)
""",
    samples=[("9\n0\n-1\n3\n8\n-9999\n28\n16\n39\n56\n78\n88\n-9999",
              "Create tuple1:\nCreate tuple2:\nCombined tuple before sorting: (9, 0, -1, 3, 8, 28, 16, 39, 56, 78, 88)\nCombined list after sorting: [-1, 0, 3, 8, 9, 16, 28, 39, 56, 78, 88]")],
    hidden=["3\n1\n-9999\n2\n-9999", "5\n5\n-9999\n-5\n0\n-9999"],
))

Q.append(dict(
    code="PY703", unit="PY7", title="數組切片",
    description="請撰寫一程式，輸入一些字串至數組（至少輸入五個字串），以字串\"end\"為結束點（數組中不包含字串\"end\"）。接著輸出該數組，再分別顯示該數組的第一個元素到第三個元素和倒數三個元素。",
    input_spec="至少五個字串，以 end 結束", output_spec="數組、前三個元素、倒數三個元素",
    solution="""t = ()
s = input()
while s != 'end':
    t += (s,)
    s = input()
print(t)
print(t[0:3])
print(t[-3:])
""",
    samples=[("president\ndean\nchair\nstaff\nteacher\nstudent\nend",
              "('president', 'dean', 'chair', 'staff', 'teacher', 'student')\n('president', 'dean', 'chair')\n('staff', 'teacher', 'student')")],
    hidden=["a\nb\nc\nd\ne\nend", "one\ntwo\nthree\nfour\nfive\nsix\nseven\nend"],
))

Q.append(dict(
    code="PY704", unit="PY7", title="集合元素統計",
    description="請撰寫一程式，輸入數個整數並儲存至集合，以輸入-9999為結束點（集合中不包含-9999），最後顯示該集合的長度（Length）、最大值（Max）、最小值（Min）、總和（Sum）。",
    input_spec="數個整數，以 -9999 結束", output_spec="集合的長度、最大值、最小值、總和",
    solution="""s = set()
n = int(input())
while n != -9999:
    s.add(n)
    n = int(input())
print('Length:', len(s))
print('Max:', max(s))
print('Min:', min(s))
print('Sum:', sum(s))
""",
    samples=[("34\n-23\n29\n7\n0\n-1\n-9999", "Length: 6\nMax: 34\nMin: -23\nSum: 46")],
    hidden=["5\n5\n5\n-9999", "1\n2\n2\n3\n3\n3\n-9999"],
))

Q.append(dict(
    code="PY705", unit="PY7", title="子集合與超集合",
    description="請撰寫一程式，依序輸入五個、三個、九個整數，並各自儲存到集合set1、set2、set3中。接著回答：set2是否為set1的子集合（subset）？set3是否為set1的超集合（superset）？",
    input_spec="依序 5、3、9 個整數", output_spec="子集合與超集合的判斷結果",
    solution="""set1 = set()
set2 = set()
set3 = set()
print('Input to set1:')
for i in range(5):
    set1.add(int(input()))
print('Input to set2:')
for i in range(3):
    set2.add(int(input()))
print('Input to set3:')
for i in range(9):
    set3.add(int(input()))
print('set2 is subset of set1:', set2.issubset(set1))
print('set3 is superset of set1:', set3.issuperset(set1))
""",
    samples=[("3\n28\n-2\n7\n39\n2\n77\n0\n3\n28\n12\n99\n39\n7\n-1\n-2\n65",
              "Input to set1:\nInput to set2:\nInput to set3:\nset2 is subset of set1: False\nset3 is superset of set1: True")],
    hidden=["1\n2\n3\n4\n5\n1\n2\n3\n1\n2\n3\n4\n6\n7\n8\n9\n10", "1\n2\n3\n4\n5\n5\n5\n1\n1\n2\n3\n4\n5\n1\n1\n1\n1"],
))

Q.append(dict(
    code="PY706", unit="PY7", title="全字母句",
    description="全字母句（Pangram）是英文字母表所有的字母都出現至少一次（最好只出現一次）的句子。請撰寫一程式，要求使用者輸入一正整數k（代表有k筆測試資料），每一筆測試資料為一句子，程式判斷該句子是否為Pangram，並印出對應結果True（若是）或False（若不是）。\n提示：不區分大小寫字母",
    input_spec="第一行為 k，之後 k 行句子", output_spec="每句是否為 Pangram（True / False）",
    solution="""k = int(input())
for i in range(k):
    sentence = input().lower()
    letters = set(ch for ch in sentence if 'a' <= ch <= 'z')
    print(len(letters) == 26)
""",
    samples=[("3\nThe quick brown fox jumps over the lazy dog\nLearning Python is funny\nPack my box with five dozen liquor jugs", "True\nFalse\nTrue"),
             ("2\nQuick fox jumps nightly above wizard\nThese can be weapons of terror", "True\nFalse")],
    hidden=["1\nABCDEFGHIJKLMNOPQRSTUVWXYZ", "2\nThe five boxing wizards jump quickly\nHello world"],
))

Q.append(dict(
    code="PY707", unit="PY7", title="共同科目",
    description="請撰寫一程式，輸入X組和Y組各自的科目至集合中，以字串\"end\"作為結束點（集合中不包含字串\"end\"）。請依序分行顯示(1) X組和Y組的所有科目、(2)X組和Y組的共同科目、(3)Y組有但X組沒有的科目，以及(4) X組和Y組彼此沒有的科目（不包含相同科目）。\n提示：科目須參考範例輸出樣本，依字母由小至大進行排序。",
    input_spec="X 組科目（end 結束）、Y 組科目（end 結束）", output_spec="四行排序後的科目串列",
    solution="""x = set()
y = set()
print("Enter group X's subjects:")
s = input()
while s != 'end':
    x.add(s)
    s = input()
print("Enter group Y's subjects:")
s = input()
while s != 'end':
    y.add(s)
    s = input()
print(sorted(x | y))
print(sorted(x & y))
print(sorted(y - x))
print(sorted(x ^ y))
""",
    samples=[("Math\nLiterature\nEnglish\nHistory\nGeography\nend\nMath\nLiterature\nChinese\nPhysical\nChemistry\nend",
              "Enter group X's subjects:\nEnter group Y's subjects:\n"
              "['Chemistry', 'Chinese', 'English', 'Geography', 'History', 'Literature', 'Math', 'Physical']\n"
              "['Literature', 'Math']\n['Chemistry', 'Chinese', 'Physical']\n"
              "['Chemistry', 'Chinese', 'English', 'Geography', 'History', 'Physical']")],
    hidden=["Art\nend\nArt\nend", "A\nB\nend\nC\nend"],
))

Q.append(dict(
    code="PY708", unit="PY7", title="詞典合併與排序",
    description="請撰寫一程式，自行輸入兩個詞典（以輸入鍵值\"end\"作為輸入結束點，詞典中將不包含鍵值\"end\"），將此兩詞典合併，並根據key值字母由小到大排序輸出，如有重複key值，後輸入的key值將覆蓋前一key值。",
    input_spec="兩個詞典的 Key / Value，各以 Key 輸入 end 結束", output_spec="合併並依 key 排序的內容",
    io_mode="interactive",
    solution="""d = {}
print('Create dict1:')
while True:
    key = input('Key: ')
    if key == 'end':
        break
    d[key] = input('Value: ')
print('Create dict2:')
while True:
    key = input('Key: ')
    if key == 'end':
        break
    d[key] = input('Value: ')
for k in sorted(d.keys()):
    print(k + ': ' + d[k])
""",
    samples=[("a\napple\nb\nbanana\nd\ndurian\nend\nc\ncat\ne\nelephant\nend",
              "Create dict1:\nKey: a\nValue: apple\nKey: b\nValue: banana\nKey: d\nValue: durian\nKey: end\n"
              "Create dict2:\nKey: c\nValue: cat\nKey: e\nValue: elephant\nKey: end\n"
              "a: apple\nb: banana\nc: cat\nd: durian\ne: elephant")],
    hidden=["x\n1\nend\nx\n2\ny\n3\nend", "end\nk\nv\nend"],
))

Q.append(dict(
    code="PY709", unit="PY7", title="詞典排序輸出",
    description="請撰寫一程式，輸入一顏色詞典color_dict（以輸入鍵值\"end\"作為輸入結束點，詞典中將不包含鍵值\"end\"），再根據key值的字母由小到大排序並輸出。",
    input_spec="顏色名稱與色碼，Key 輸入 end 結束", output_spec="依 key 排序的顏色詞典",
    io_mode="interactive",
    solution="""color_dict = {}
while True:
    key = input('Key: ')
    if key == 'end':
        break
    color_dict[key] = input('Value: ')
for k in sorted(color_dict.keys()):
    print(k + ': ' + color_dict[k])
""",
    samples=[("Green Yellow\n#ADFF2F\nSnow\n#FFFAFA\nGold\n#FFD700\nRed\n#FF0000\nWhite\n#FFFFFF\nGreen\n#008000\nBlack\n#000000\nend",
              "Key: Green Yellow\nValue: #ADFF2F\nKey: Snow\nValue: #FFFAFA\nKey: Gold\nValue: #FFD700\nKey: Red\nValue: #FF0000\n"
              "Key: White\nValue: #FFFFFF\nKey: Green\nValue: #008000\nKey: Black\nValue: #000000\nKey: end\n"
              "Black: #000000\nGold: #FFD700\nGreen: #008000\nGreen Yellow: #ADFF2F\nRed: #FF0000\nSnow: #FFFAFA\nWhite: #FFFFFF")],
    hidden=["Blue\n#0000FF\nend", "b\n2\na\n1\nc\n3\nend"],
))

Q.append(dict(
    code="PY710", unit="PY7", title="詞典鍵值查詢",
    description="請撰寫一程式，為一詞典輸入資料（以輸入鍵值\"end\"作為輸入結束點，詞典中將不包含鍵值\"end\"），再輸入一鍵值並檢視此鍵值是否存在於該詞典中。",
    input_spec="Key / Value 數組（Key 輸入 end 結束），再輸入要查詢的鍵值", output_spec="True 或 False",
    io_mode="interactive",
    solution="""d = {}
while True:
    key = input('Key: ')
    if key == 'end':
        break
    d[key] = input('Value: ')
search = input('Search key: ')
print(search in d)
""",
    samples=[("123-4567-89\nJennifer\n987-6543-21\nTommy\n246-8246-82\nKay\nend\n246-8246-82",
              "Key: 123-4567-89\nValue: Jennifer\nKey: 987-6543-21\nValue: Tommy\nKey: 246-8246-82\nValue: Kay\nKey: end\n"
              "Search key: 246-8246-82\nTrue")],
    hidden=["a\n1\nend\nb", "x\nX\nend\nX"],
))

# ───────────────────────── 第 8 類 ─────────────────────────
Q.append(dict(
    code="PY801", unit="PY8", title="字串索引",
    description="請撰寫一程式，要求使用者輸入一字串，顯示該字串每個字元的索引。",
    input_spec="一個字串", output_spec="每個字元的索引",
    solution="""s = input()
for i in range(len(s)):
    print("Index of '" + s[i] + "': " + str(i))
""",
    samples=[("Sandwich", "Index of 'S': 0\nIndex of 'a': 1\nIndex of 'n': 2\nIndex of 'd': 3\nIndex of 'w': 4\nIndex of 'i': 5\nIndex of 'c': 6\nIndex of 'h': 7")],
    hidden=["A", "TQC 2"],
))

Q.append(dict(
    code="PY802", unit="PY8", title="字元ASCII碼",
    description="請撰寫一程式，要求使用者輸入一字串，顯示該字串每個字元的對應ASCII碼及其總和。",
    input_spec="一個字串", output_spec="每個字元的 ASCII 碼與總和",
    solution="""s = input()
total = 0
for ch in s:
    total += ord(ch)
    print("ASCII code for '" + ch + "' is " + str(ord(ch)))
print(total)
""",
    samples=[("Kingdom", "ASCII code for 'K' is 75\nASCII code for 'i' is 105\nASCII code for 'n' is 110\nASCII code for 'g' is 103\nASCII code for 'd' is 100\nASCII code for 'o' is 111\nASCII code for 'm' is 109\n713")],
    hidden=["a", "Hi!"],
))

Q.append(dict(
    code="PY803", unit="PY8", title="倒數三個詞",
    description="請撰寫一程式，讓使用者輸入一個句子（至少有五個詞，以空白隔開），並輸出該句子倒數三個詞。",
    input_spec="一個句子（至少五個詞）", output_spec="倒數三個詞",
    solution="""words = input().split()
print(words[-3], words[-2], words[-1])
""",
    samples=[("Many foreign students study in FJU", "study in FJU")],
    hidden=["one two three four five", "Python is a very useful programming language"],
))

Q.append(dict(
    code="PY804", unit="PY8", title="大寫轉換",
    description="請撰寫一程式，讓使用者輸入一字串，分別將該字串轉換成全部大寫以及每個字的第一個字母大寫。",
    input_spec="一個字串", output_spec="全部大寫、每個字首字母大寫",
    solution="""s = input()
print(s.upper())
print(s.title())
""",
    samples=[("learning python is funny", "LEARNING PYTHON IS FUNNY\nLearning Python Is Funny")],
    hidden=["hello", "tqc exam is coming"],
))

Q.append(dict(
    code="PY805", unit="PY8", title="字串輸出對齊",
    description="請撰寫一程式，要求使用者輸入一個長度為6的字串，將此字串分別置於10個欄位的寬度的左邊、中間和右邊，並顯示這三個結果，左右皆以直線 |（Vertical bar）作為邊界。",
    input_spec="長度為 6 的字串", output_spec="靠左、置中、靠右三種對齊結果",
    solution="""s = input()
print('|{:<10s}|'.format(s))
print('|{:^10s}|'.format(s))
print('|{:>10s}|'.format(s))
""",
    samples=[("python", "|python    |\n|  python  |\n|    python|")],
    hidden=["abcdef", "123456"],
))

Q.append(dict(
    code="PY806", unit="PY8", title="字元次數計算",
    description="請撰寫一程式，讓使用者輸入一字串和一字元，並將此字串及字元作為參數傳遞給名為compute()的函式，此函式將回傳該字串中指定字元出現的次數，接著再輸出結果。",
    input_spec="一個字串、一個字元", output_spec="字元出現次數",
    solution="""def compute(s, ch):
    return s.count(ch)

s = input()
ch = input()
print(f'{ch} occurs {compute(s, ch)} time(s)')
""",
    samples=[("Our country is beautiful\nu", "u occurs 4 time(s)")],
    hidden=["banana\na", "Hello\nz", "aaa\nA"],
))

Q.append(dict(
    code="PY807", unit="PY8", title="數字加總",
    description="請撰寫一程式，要求使用者輸入一字串，該字串為五個數字，以空白隔開。請將此五個數字加總（Total）並計算平均（Average）。",
    input_spec="一行五個整數，以空白隔開", output_spec="總和與平均",
    solution="""nums = list(map(int, input().split()))
total = sum(nums)
print(f'Total = {total}')
print(f'Average = {total / len(nums)}')
""",
    samples=[("-2 34 18 29 -56", "Total = 23\nAverage = 4.6")],
    hidden=["1 2 3 4 5", "10 10 10 10 11"],
))

Q.append(dict(
    code="PY808", unit="PY8", title="社會安全碼",
    description="請撰寫一程式，提示使用者輸入一個社會安全碼SSN，格式為ddd-dd-dddd，d表示數字。若格式完全符合（正確的SSN）則顯示【Valid SSN】，否則顯示【Invalid SSN】",
    input_spec="一個字串", output_spec="Valid SSN 或 Invalid SSN",
    solution="""s = input()
parts = s.split('-')
if len(parts) == 3 and [len(p) for p in parts] == [3, 2, 4] and all(p.isdigit() for p in parts):
    print('Valid SSN')
else:
    print('Invalid SSN')
""",
    note_extra="【已修正原解答的錯誤】原解答只把「-」拿掉後檢查是否全是數字，像 1234-5-6789 或 123456789 這類位數、位置不對的也會被判為 Valid；已改成依 ddd-dd-dddd 逐段檢查。",
    samples=[("329-48-4977", "Valid SSN"), ("837-a3-3000", "Invalid SSN")],
    hidden=["123456789", "1234-5-6789", "000-00-0000"],
))

Q.append(dict(
    code="PY809", unit="PY8", title="密碼規則",
    description="請撰寫一程式，要求使用者輸入一個密碼（字串），檢查此密碼是否符合規則。密碼規則如下：\na. 必須至少八個字元。\nb. 只包含英文字母和數字。\nc. 至少要有一個大寫英文字母。\nd. 若符合上述三項規則，程式將顯示檢查結果為【Valid password】，否則顯示【Invalid password】。",
    input_spec="一個密碼字串", output_spec="Valid password 或 Invalid password",
    solution="""p = input()
has_upper = any(ch.isupper() for ch in p)
if len(p) >= 8 and p.isalnum() and has_upper:
    print('Valid password')
else:
    print('Invalid password')
""",
    samples=[("39Gfjkd98", "Valid password"), ("39dk8fh", "Invalid password")],
    hidden=["ABCDEFGH", "abcdefg1", "Abc_12345", "Abcdefg"],
))

Q.append(dict(
    code="PY810", unit="PY8", title="最大值與最小值之差",
    description="請撰寫一程式，首先要求使用者輸入正整數k（1 <= k <= 100），代表有k筆測試資料。每一筆測試資料是一串數字，每個數字之間以一空白區隔，請找出此串列數字中最大值和最小值之間的差。\n提示：輸出到小數點後第二位。",
    input_spec="第一行為 k，之後每行一串數字", output_spec="每串數字最大值與最小值的差",
    solution="""k = int(input())
for i in range(k):
    data = list(map(float, input().split()))
    print('{:.2f}'.format(max(data) - min(data)))
""",
    samples=[("4\n94 52.9 3.14 77 46\n-2 0 1000.34 -14.4 89 50\n87.78 33333 29.3\n9998 9996 9999", "90.86\n1014.74\n33303.70\n3.00")],
    hidden=["1\n5", "2\n1 2 3\n-1.5 1.5"],
))

# ───────────────────────── 第 9 類（虛擬檔案） ─────────────────────────
Q.append(dict(
    code="PY901", unit="PY9", title="成績資料寫入",
    description="請撰寫一程式，將使用者輸入的五筆資料寫入到write.txt（若不存在，則讓程式建立它），每一筆資料為一行，包含學生名字和期末總分，以空白隔開。檔案寫入完成後要關閉。\n（本題沒有螢幕輸出，系統會檢查 write.txt 的內容）",
    input_spec="五行資料（名字 分數）", output_spec="write.txt 檔案內容",
    check_files=["write.txt"],
    solution="""f = open('write.txt', 'w')
for i in range(5):
    f.write(input() + '\\n')
f.close()
""",
    samples=[("Leon 87\nBen 90\nSam 77\nKaren 92\nKelena 92", "", None,
              {"write.txt": "Leon 87\nBen 90\nSam 77\nKaren 92\nKelena 92\n"})],
    hidden=["A 1\nB 2\nC 3\nD 4\nE 5", "Amy 100\nBob 0\nCat 59\nDan 60\nEve 99"],
))

Q.append(dict(
    code="PY902", unit="PY9", title="數字加總（讀檔）",
    description="請撰寫一程式，讀取read.txt的內容（內容為數字，以空白分隔）並將這些數字加總後輸出。檔案讀取完成後要關閉。",
    input_spec="無（讀取 read.txt）", output_spec="數字總和",
    files_before={"read.txt": "10 20 30 40 50 60 70 80 90 100 110"},
    solution="""f = open('read.txt')
nums = f.read().split()
f.close()
total = 0
for x in nums:
    total += eval(x)
print(total)
""",
    samples=[("", "660")],
    hidden=[("", {"read.txt": "1 2 3"}), ("", {"read.txt": "-5 5 100"})],
))

Q.append(dict(
    code="PY903", unit="PY9", title="資料附加",
    description="請撰寫一程式，要求使用者輸入五個人的名字並加入到data.txt的尾端。之後再顯示此檔案的內容。\n（data.txt 原本的內容為 Ben、Cathy、Tony 三行）",
    input_spec="五個名字", output_spec="附加完成訊息與檔案內容",
    files_before={"data.txt": "Ben\nCathy\nTony"},
    check_files=["data.txt"],
    solution="""with open('data.txt', 'a+', encoding='utf-8') as file:
    for i in range(5):
        file.write('\\n' + input())
    print('Append completed!')
    print('Content of "data.txt":')
    file.seek(0)
    print(file.read())
""",
    samples=[("Daisy\nKelvin\nTom\nJoyce\nSarah", 'Append completed!\nContent of "data.txt":\nBen\nCathy\nTony\nDaisy\nKelvin\nTom\nJoyce\nSarah')],
    hidden=["A\nB\nC\nD\nE", ("Zed\nYan\nXu\nWu\nVi", {"data.txt": "Amy"})],
))

Q.append(dict(
    code="PY904", unit="PY9", title="身高體重統計",
    description="請撰寫一程式，讀取read.txt（每一列的格式為名字和身高、體重，以空白分隔）並顯示檔案內容、所有人的平均身高、平均體重以及最高者、最重者。\n提示：輸出浮點數到小數點後第二位。\n（範例輸出中檔案內容各行之間的空行，是直接 print 每一行（含換行字元）的結果）",
    input_spec="無（讀取 read.txt）", output_spec="檔案內容、平均身高、平均體重、最高者、最重者",
    files_before={"read.txt": "Ben 175 65\nCathy 155 55\nTony 172 75"},
    solution="""heights = []
weights = []
max_h = max_w = 0
f = open('read.txt', 'r')
for line in f.readlines():
    print(line)
    name, h, w = line.split()
    h, w = eval(h), eval(w)
    heights.append(h)
    weights.append(w)
    if h > max_h:
        max_h, h_name = h, name
    if w > max_w:
        max_w, w_name = w, name
f.close()
print('Average height: {:.2f}'.format(sum(heights) / len(heights)))
print('Average weight: {:.2f}'.format(sum(weights) / len(weights)))
print('The tallest is {} with {:.2f}cm'.format(h_name, max_h))
print('The heaviest is {} with {:.2f}kg'.format(w_name, max_w))
""",
    samples=[("", "Ben 175 65\n\nCathy 155 55\n\nTony 172 75\nAverage height: 167.33\nAverage weight: 65.00\nThe tallest is Ben with 175.00cm\nThe heaviest is Tony with 75.00kg")],
    hidden=[("", {"read.txt": "Amy 160 50\nBob 180 90"}), ("", {"read.txt": "Solo 170.5 60.25"})],
))

Q.append(dict(
    code="PY905", unit="PY9", title="刪除字串",
    description="請撰寫一程式，要求使用者輸入檔案名稱data.txt和一字串s，顯示該檔案的內容。接著刪除檔案中的字串s，顯示刪除後的檔案內容並存檔。",
    input_spec="檔名、要刪除的字串", output_spec="刪除前後的檔案內容（並存檔）",
    files_before={"data.txt": "Apple Kiwi Banana\nTomato Pear Durian\n"},
    check_files=["data.txt"],
    solution="""fname = input()
s = input()
with open(fname, 'r+', encoding='utf-8') as file:
    data = file.read()
    print('=== Before the deletion')
    print(data)
    print('=== After the deletion')
    data = data.replace(s, '')
    print(data)
    file.seek(0)
    file.write(data)
    file.truncate()
""",
    note_extra="【已修正原解答的錯誤】原解答寫回檔案前沒有 truncate()，新內容比舊內容短時，檔案尾端會殘留舊的文字；已補上 file.truncate()。",
    samples=[("data.txt\nTomato", "=== Before the deletion\nApple Kiwi Banana\nTomato Pear Durian\n\n=== After the deletion\nApple Kiwi Banana\n Pear Durian"),
             ("data.txt\nKiwi", "=== Before the deletion\nApple Kiwi Banana\nTomato Pear Durian\n\n=== After the deletion\nApple  Banana\nTomato Pear Durian")],
    hidden=["data.txt\nApple Kiwi Banana\n", ("data.txt\nan", {"data.txt": "banana and mango\n"})],
))

Q.append(dict(
    code="PY906", unit="PY9", title="取代字串",
    description="請撰寫一程式，要求使用者輸入檔名data.txt、字串s1和字串s2。程式將檔案中的字串s1以s2取代之，並顯示取代前後的內容。",
    input_spec="檔名、字串 s1、字串 s2", output_spec="取代前後的檔案內容",
    files_before={"data.txt": "watch shoes skirt\npen trunks pants"},
    solution="""fname = input()
s1 = input()
s2 = input()
f = open(fname, 'r')
content = f.read()
f.close()
print('=== Before the replacement')
print(content)
print('=== After the replacement')
print(content.replace(s1, s2))
""",
    samples=[("data.txt\npen\nsneakers", "=== Before the replacement\nwatch shoes skirt\npen trunks pants\n=== After the replacement\nwatch shoes skirt\nsneakers trunks pants")],
    hidden=["data.txt\ns\nS", ("data.txt\ncat\ndog", {"data.txt": "cat and cat"})],
))

Q.append(dict(
    code="PY907", unit="PY9", title="計算行數、單字數與字元數",
    description="請撰寫一程式，要求使用者輸入檔名read.txt，顯示該檔案的行數、單字數（簡單起見，單字以空白隔開即可，忽略其它標點符號）以及字元數（不含空白）。",
    input_spec="檔名", output_spec="行數、單字數、字元數",
    files_before={"read.txt": open(__file__.rsplit('/', 1)[0] + '/files/read907.txt', encoding='utf-8').read()},
    solution="""fname = input()
lines = words = chars = 0
with open(fname, 'r') as file:
    for line in file:
        lines += 1
        words += len(line.split())
        chars += sum(len(w) for w in line.split())
print('%d line(s)' % lines)
print('%d word(s)' % words)
print('%d character(s)' % chars)
""",
    samples=[("read.txt", "6 line(s)\n102 word(s)\n614 character(s)")],
    hidden=[("read.txt", {"read.txt": "one two\nthree"}), ("read.txt", {"read.txt": "Hello, world!"})],
))

Q.append(dict(
    code="PY908", unit="PY9", title="單字次數",
    description="請撰寫一程式，要求使用者輸入檔名read.txt，以及檔案中某單字出現的次數。輸出符合次數的單字，並依單字的第一個字母大小排序。（單字的判斷以空白隔開即可）",
    input_spec="檔名、出現次數", output_spec="出現次數符合的單字（排序後每行一個）",
    files_before={"read.txt": "Python is a programming language\nprogramming is fun and Python is easy\nlearning a programming language takes a little time"},
    solution="""fname = input()
num = int(input())
with open(fname, 'r') as f:
    words = f.read().split()
for w in sorted(set(words)):
    if words.count(w) == num:
        print(w)
""",
    samples=[("read.txt\n3", "a\nis\nprogramming")],
    hidden=["read.txt\n2", "read.txt\n1"],
))

Q.append(dict(
    code="PY909", unit="PY9", title="聯絡人資料",
    description="請撰寫一程式，將使用者輸入的五個人的資料寫入data.dat檔，每一個人的資料為姓名和電話號碼，以空白分隔。再將檔案加以讀取並顯示檔案內容。\n（範例輸出中各行之間的空行，是直接 print 每一行（含換行字元）的結果）",
    input_spec="五行資料（姓名 電話）", output_spec="檔案內容（並寫入 data.dat）",
    check_files=["data.dat"],
    solution="""with open('data.dat', 'w', encoding='utf-8') as fp:
    for i in range(5):
        fp.write(input() + '\\n')
print('The content of "data.dat":')
with open('data.dat', 'r', encoding='utf-8') as fp:
    for line in fp:
        print(line)
""",
    samples=[("Karen 123456789\nBonnie 235689147\nSimon 987612345\nLouis 675489321\nAndy 019238475",
              'The content of "data.dat":\nKaren 123456789\n\nBonnie 235689147\n\nSimon 987612345\n\nLouis 675489321\n\nAndy 019238475')],
    hidden=["A 1\nB 2\nC 3\nD 4\nE 5"],
))

Q.append(dict(
    code="PY910", unit="PY9", title="性別人數統計",
    description="請撰寫一程式，要求使用者讀入read.dat（以UTF-8編碼格式讀取），第一列為欄位名稱，第二列之後是個人記錄。請輸出檔案內容並顯示男生人數和女生人數（根據\"性別\"欄位，0為女性、1為男性）。\n（範例輸出中各行之間的空行，是直接 print 每一行（含換行字元）的結果）",
    input_spec="無（讀取 read.dat）", output_spec="檔案內容、男生人數、女生人數",
    files_before={"read.dat": "學號 姓名 性別 科系\n101 陳小華 0 餐旅管理\n202 李小安 1 廣告\n303 張小威 1 英文\n404 羅小美 0 法文\n505 陳小凱 1 日文"},
    solution="""males = females = 0
with open('read.dat', 'r', encoding='utf-8') as f:
    for line in f.readlines():
        print(line)
        cols = line.split()
        if cols[2] == '1':
            males += 1
        elif cols[2] == '0':
            females += 1
print('Number of males: {}'.format(males))
print('Number of females: {}'.format(females))
""",
    samples=[("", "學號 姓名 性別 科系\n\n101 陳小華 0 餐旅管理\n\n202 李小安 1 廣告\n\n303 張小威 1 英文\n\n404 羅小美 0 法文\n\n505 陳小凱 1 日文\nNumber of males: 3\nNumber of females: 2")],
    hidden=[("", {"read.dat": "學號 姓名 性別 科系\n1 甲 0 中文\n2 乙 0 數學"}), ("", {"read.dat": "學號 姓名 性別 科系\n9 丙 1 物理"})],
))
