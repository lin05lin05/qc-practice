# 第 1～3 類題庫原始資料（測資由 Notion 截圖轉錄，參考解答已修復格式）
# samples: [(輸入, 截圖上的預期輸出)]  -> 驗證時會用參考解答重跑比對
# hidden : [輸入]                        -> 預期輸出由驗證過的參考解答產生

DEFAULT_NOTE = "此解答僅為其中一種解題方式，供參考。"

UNITS = [
    {"code": "PY1", "title": "第1類：基本程式設計", "sort_order": 1},
    {"code": "PY2", "title": "第2類：選擇結構", "sort_order": 2},
    {"code": "PY3", "title": "第3類：迴圈結構", "sort_order": 3},
]

Q = []

# ───────────────────────── 第 1 類 ─────────────────────────
Q.append(dict(
    code="PY101", unit="PY1", title="整數格式化輸出",
    description="請撰寫一程式，輸入四個整數，然後將這四個整數以欄寬為5、欄與欄間隔一個空白字元，再以每列印兩個的方式，先列印向右靠齊，再列印向左靠齊，左右皆以直線 |（Vertical bar）作為邊界。",
    input_spec="四個整數", output_spec="格式化輸出結果",
    solution="""a = input()
b = input()
c = input()
d = input()
print('|{:>5s} {:>5s}|'.format(a, b))
print('|{:>5s} {:>5s}|'.format(c, d))
print('|{:<5s} {:<5s}|'.format(a, b))
print('|{:<5s} {:<5s}|'.format(c, d))
""",
    samples=[("85\n4\n299\n478", "|   85     4|\n|  299   478|\n|85    4    |\n|299   478  |")],
    hidden=["7\n1234\n56\n9", "12345\n1\n0\n999"],
))

Q.append(dict(
    code="PY102", unit="PY1", title="浮點數格式化輸出",
    description="請撰寫一程式，輸入四個分別含有小數1到4位的浮點數，然後將這四個浮點數以欄寬為7、欄與欄間隔一個空白字元、每列印兩個的方式，先列印向右靠齊，再列印向左靠齊，左右皆以直線 |（Vertical bar）作為邊界。輸出浮點數到小數點後第二位。",
    input_spec="四個浮點數", output_spec="格式化輸出結果",
    solution="""a = float(input())
b = float(input())
c = float(input())
d = float(input())
print("|%7.2f %7.2f|" % (a, b))
print("|%7.2f %7.2f|" % (c, d))
print("|{:<7.2f} {:<7.2f}|".format(a, b))
print("|{:<7.2f} {:<7.2f}|".format(c, d))
""",
    samples=[("23.12\n395.3\n100.4617\n564.329", "|  23.12  395.30|\n| 100.46  564.33|\n|23.12   395.30 |\n|100.46  564.33 |")],
    hidden=["1.5\n22.75\n333.123\n4.9876", "0.1\n9.99\n1000.5\n12.3456"],
))

Q.append(dict(
    code="PY103", unit="PY1", title="字串格式化輸出",
    description="請撰寫一程式，輸入四個單字，然後將這四個單字以欄寬為10、欄與欄間隔一個空白字元、每列印兩個的方式，先列印向右靠齊，再列印向左靠齊，左右皆以直線 |（Vertical bar）作為邊界。",
    input_spec="四個單字", output_spec="格式化輸出結果",
    solution="""a = input()
b = input()
c = input()
d = input()
print('|{:>10s} {:>10s}|'.format(a, b))
print('|{:>10s} {:>10s}|'.format(c, d))
print('|{:<10s} {:<10s}|'.format(a, b))
print('|{:<10s} {:<10s}|'.format(c, d))
""",
    samples=[("I\nenjoy\nlearning\nPython", "|         I      enjoy|\n|  learning     Python|\n|I          enjoy     |\n|learning   Python    |")],
    hidden=["TQC\nis\nvery\nfun", "Hello\nWorld\nab\nprogramming"],
))

Q.append(dict(
    code="PY104", unit="PY1", title="圓形面積計算",
    description="請撰寫一程式，輸入一圓的半徑，並加以計算此圓之面積和周長，最後請印出此圓的半徑（Radius）、周長（Perimeter）和面積（Area）。\n提示1：需 import math 模組，並使用 math.pi。\n提示2：輸出浮點數到小數點後第二位。",
    input_spec="半徑", output_spec="半徑、周長、面積",
    solution="""import math

r = eval(input())
print("Radius = %.2f" % r)
print("Perimeter = %.2f" % (r * 2 * math.pi))
print("Area = %.2f" % (r * r * math.pi))
""",
    samples=[("10", "Radius = 10.00\nPerimeter = 62.83\nArea = 314.16"),
             ("2.5", "Radius = 2.50\nPerimeter = 15.71\nArea = 19.63")],
    hidden=["1", "7.25"],
))

Q.append(dict(
    code="PY105", unit="PY1", title="矩形面積計算",
    description="請撰寫一程式，輸入兩個正數，代表一矩形之寬和高，計算並輸出此矩形之高（Height）、寬（Width）、周長（Perimeter）及面積（Area）。\n提示：輸出浮點數到小數點後第二位。",
    input_spec="高、寬", output_spec="高、寬、周長、面積",
    solution="""h = eval(input())
w = eval(input())
print('Height = %.2f' % h)
print('Width = %.2f' % w)
print('Perimeter = %.2f' % (w * 2 + h * 2))
print('Area = %.2f' % (w * h))
""",
    samples=[("23.5\n19", "Height = 23.50\nWidth = 19.00\nPerimeter = 85.00\nArea = 446.50")],
    hidden=["3\n4", "10.25\n0.5"],
))

Q.append(dict(
    code="PY106", unit="PY1", title="公里英哩換算",
    description="假設一賽跑選手在x分y秒的時間跑完z公里，請撰寫一程式，輸入x、y、z數值，最後顯示此選手每小時的平均英哩速度（1英哩等於1.6公里）。\n提示：輸出浮點數到小數點後第一位。",
    input_spec="x（min）、y（sec）、z（km）數值", output_spec="速度",
    solution="""x = float(input())
y = float(input())
z = float(input())
s = (z / 1.6) / ((60 * x + y) / (60 * 60))
print("Speed = %.1f" % s)
""",
    samples=[("10\n25\n3", "Speed = 10.8")],
    hidden=["60\n0\n16", "42\n30\n10"],
))

Q.append(dict(
    code="PY107", unit="PY1", title="數值計算",
    description="請撰寫一程式，讓使用者輸入五個數字，計算並輸出這五個數字之數值、總和及平均數。\n提示：總和與平均數皆輸出到小數點後第1位。",
    input_spec="五個數字", output_spec="輸出五個數字、總和、平均數",
    solution="""l = [0] * 5
l[0] = eval(input())
l[1] = eval(input())
l[2] = eval(input())
l[3] = eval(input())
l[4] = eval(input())
print(l[0], l[1], l[2], l[3], l[4])
print('Sum = %.1f' % sum(l))
print('Average = %.1f' % (sum(l) / len(l)))
""",
    samples=[("20\n40\n60\n80\n100", "20 40 60 80 100\nSum = 300.0\nAverage = 60.0")],
    hidden=["1\n2\n3\n4\n6", "-5\n10\n2.5\n0\n7"],
))

Q.append(dict(
    code="PY108", unit="PY1", title="座標距離計算",
    description="請撰寫一程式，讓使用者輸入四個數字x1、y1、x2、y2，分別代表兩個點的座標(x1, y1)、(x2, y2)。計算並輸出這兩點的座標與其歐式距離。\n提示1：歐式距離 = ((x1−x2)^2 + (y1−y2)^2)^0.5\n提示2：兩座標的歐式距離，輸出到小數點後第4位",
    input_spec="四個數字 x1、y1、x2、y2", output_spec="座標1、座標2、兩座標的歐式距離",
    solution="""x1 = eval(input())
y1 = eval(input())
x2 = eval(input())
y2 = eval(input())
print(f'( {x1} , {y1} )')
print(f'( {x2} , {y2} )')
print('Distance = %.4f' % (((x1 - x2) ** 2 + (y1 - y2) ** 2) ** 0.5))
""",
    samples=[("2\n1\n5.5\n8", "( 2 , 1 )\n( 5.5 , 8 )\nDistance = 7.8262")],
    hidden=["0\n0\n3\n4", "-1\n2.5\n4\n-3"],
))

Q.append(dict(
    code="PY109", unit="PY1", title="正五邊形面積計算",
    description="請撰寫一程式，讓使用者輸入一個正數s，代表正五邊形之邊長，計算並輸出此正五邊形之面積（Area）。\n提示1：建議使用 import math 模組的 math.pow 及 math.tan\n提示2：正n邊形面積的公式如下：Area = (n * s**2) / (4 * tan(pi/n))\n提示3：輸出浮點數到小數點後第四位",
    input_spec="正數 s", output_spec="正五邊形面積",
    solution="""import math

s = eval(input())
print('Area = %.4f' % ((5 * s ** 2) / (4 * math.tan(math.pi / 5))))
""",
    samples=[("5", "Area = 43.0119")],
    hidden=["1", "12.5"],
))

Q.append(dict(
    code="PY110", unit="PY1", title="正n邊形面積計算",
    description="請撰寫一程式，讓使用者輸入兩個正數n、s，代表正n邊形之邊長為s，計算並輸出此正n邊形之面積（Area）。\n提示1：建議使用 import math 模組的 math.pow 及 math.tan\n提示2：正n邊形面積的公式如下：Area = (n * s**2) / (4 * tan(pi/n))\n提示3：輸出浮點數到小數點後第四位",
    input_spec="正數 n、s", output_spec="正n邊形面積",
    solution="""import math

n = eval(input())
s = eval(input())
print('Area = %.4f' % ((n * s ** 2) / (4 * math.tan(math.pi / n))))
""",
    samples=[("8\n6", "Area = 173.8234")],
    hidden=["3\n2", "6\n10"],
))

# ───────────────────────── 第 2 類 ─────────────────────────
Q.append(dict(
    code="PY201", unit="PY2", title="偶數判斷",
    description="請使用選擇敘述撰寫一程式，讓使用者輸入一個正整數，然後判斷它是否為偶數（even）。",
    input_spec="一個正整數", output_spec="判斷結果",
    solution="""n = int(input())
if n % 2 == 0:
    print(f'{n} is an even number.')
else:
    print(f'{n} is not an even number.')
""",
    samples=[("56", "56 is an even number."), ("21", "21 is not an even number.")],
    hidden=["1", "1000"],
))

Q.append(dict(
    code="PY202", unit="PY2", title="倍數判斷",
    description="請使用選擇敘述撰寫一程式，讓使用者輸入一個正整數，然後判斷它是3或5的倍數，顯示【x is a multiple of 3.】或【x is a multiple of 5.】；若此數值同時為3與5的倍數，顯示【x is a multiple of 3 and 5.】；如此數值皆不屬於3或5的倍數，顯示【x is not a multiple of 3 or 5.】，將使用者輸入的數值代入x。",
    input_spec="一個正整數", output_spec="判斷結果",
    solution="""x = int(input())
if x % 3 == 0 and x % 5 != 0:
    print(f'{x} is a multiple of 3.')
elif x % 3 != 0 and x % 5 == 0:
    print(f'{x} is a multiple of 5.')
elif x % 3 == 0 and x % 5 == 0:
    print(f'{x} is a multiple of 3 and 5.')
else:
    print(f'{x} is not a multiple of 3 or 5.')
""",
    samples=[("55", "55 is a multiple of 5."), ("36", "36 is a multiple of 3."),
             ("92", "92 is not a multiple of 3 or 5."), ("15", "15 is a multiple of 3 and 5.")],
    hidden=["1", "90", "9"],
))

Q.append(dict(
    code="PY203", unit="PY2", title="閏年判斷",
    description="請使用選擇敘述撰寫一程式，讓使用者輸入一個西元年份，然後判斷它是否為閏年（leap year）或平年。其判斷規則為：每四年一閏，每百年不閏，但每四百年也一閏。",
    input_spec="西元年份", output_spec="判斷結果",
    solution="""n = int(input())
if n % 4 == 0 and (n % 400 == 0 or n % 100 != 0):
    print(f'{n} is a leap year.')
else:
    print(f'{n} is not a leap year.')
""",
    samples=[("1992", "1992 is a leap year."), ("2010", "2010 is not a leap year.")],
    hidden=["1900", "2000", "2024"],
))

Q.append(dict(
    code="PY204", unit="PY2", title="算術運算",
    description="請使用選擇敘述撰寫一程式，讓使用者輸入兩個整數a、b，然後再輸入一算術運算子（+、-、*、/、//、%），輸出經過運算後的結果。",
    input_spec="兩個整數 a、b，以及一個算術運算子", output_spec="運算結果",
    solution="""a = eval(input())
b = eval(input())
c = input()
if c == '+':
    print(a + b)
elif c == '-':
    print(a - b)
elif c == '*':
    print(a * b)
elif c == '/':
    print(a / b)
elif c == '//':
    print(a // b)
elif c == '%':
    print(a % b)
""",
    samples=[("30\n20\n*", "600")],
    hidden=["7\n2\n/", "17\n5\n//", "17\n5\n%", "3\n10\n-"],
))

Q.append(dict(
    code="PY205", unit="PY2", title="字元判斷",
    description="請使用選擇敘述撰寫一程式，讓使用者輸入一個字元，判斷它是包括大、小寫的英文字母（alphabet）、數字（number）、或者其它字元（symbol）。例如：a為英文字母、9為數字、$為其它字元。",
    input_spec="一個字元", output_spec="判斷結果",
    solution="""n = input()
if n.isdigit():
    print(f'{n} is a number.')
elif n.isalpha():
    print(f'{n} is an alphabet.')
else:
    print(f'{n} is a symbol.')
""",
    samples=[("P", "P is an alphabet."), ("@", "@ is a symbol."), ("7", "7 is a number.")],
    hidden=["z", "0", "#"],
))

Q.append(dict(
    code="PY206", unit="PY2", title="等級判斷",
    description="請使用選擇敘述撰寫一程式，根據使用者輸入的分數顯示對應的等級。標準如下：\n80 ~ 100：A\n70 ~ 79：B\n60 ~ 69：C\n<= 59：F",
    input_spec="分數", output_spec="等級",
    solution="""n = int(input())
if 80 <= n <= 100:
    print('A')
elif 70 <= n < 80:
    print('B')
elif 60 <= n < 70:
    print('C')
else:
    print('F')
""",
    samples=[("79", "B")],
    hidden=["100", "80", "60", "59", "0"],
))

Q.append(dict(
    code="PY207", unit="PY2", title="折扣方案",
    description="請使用選擇敘述撰寫一程式，要求使用者輸入購物金額，購物金額需大於8,000（含）以上，並顯示折扣優惠後的實付金額。購物金額折扣方案如下：\n8,000（含）以上：9.5折\n18,000（含）以上：9折\n28,000（含）以上：8折\n38,000（含）以上：7折",
    input_spec="購物金額", output_spec="實付金額",
    solution="""n = int(input())
if n >= 38000:
    print(n * 0.7)
elif n >= 28000:
    print(n * 0.8)
elif n >= 18000:
    print(n * 0.9)
elif n >= 8000:
    print(n * 0.95)
""",
    note_extra="原 Notion 頁面沒有這題的測資截圖，範例測資由平台補上。",
    samples=[("8000", None), ("38000", None)],
    hidden=["18000", "28000", "20000"],
))

Q.append(dict(
    code="PY208", unit="PY2", title="十進位換算",
    description="請使用選擇敘述撰寫一程式，讓使用者輸入一個十進位整數num(0 ≤ num ≤ 15)，將num轉換成十六進位值。\n提示：轉換規則 = 十進位0~9的十六進位值為其本身，十進位10~15的十六進位值為A~F。",
    input_spec="十進位整數 num（0 ≤ num ≤ 15）", output_spec="十六進位值",
    solution="""n = eval(input())
if 0 <= n < 10:
    print(n)
elif n == 10:
    print('A')
elif n == 11:
    print('B')
elif n == 12:
    print('C')
elif n == 13:
    print('D')
elif n == 14:
    print('E')
elif n == 15:
    print('F')
""",
    samples=[("13", "D"), ("8", "8")],
    hidden=["0", "10", "15"],
))

Q.append(dict(
    code="PY209", unit="PY2", title="距離判斷",
    description="請使用選擇敘述撰寫一程式，讓使用者輸入一個點的平面座標x和y值，判斷此點是否與點(5, 6)的距離小於或等於15，如距離小於或等於15顯示【Inside】，反之顯示【Outside】。",
    input_spec="座標 x、y", output_spec="Inside 或 Outside",
    solution="""x = eval(input())
y = eval(input())
d = ((x - 5) ** 2 + (y - 6) ** 2) ** 0.5
if d <= 15:
    print('Inside')
else:
    print('Outside')
""",
    samples=[("7\n20", "Inside"), ("30\n35", "Outside")],
    hidden=["5\n21", "20\n6.1", "-4\n-5"],
))

Q.append(dict(
    code="PY210", unit="PY2", title="三角形判斷",
    description="請使用選擇敘述撰寫一程式，讓使用者輸入三個邊長，檢查這三個邊長是否可以組成一個三角形。若可以，則輸出該三角形之周長；否則顯示【Invalid】。\n提示：檢查方法 = 任意兩個邊長之總和大於第三邊長。",
    input_spec="三個邊長", output_spec="周長或 Invalid",
    solution="""a = int(input())
b = int(input())
c = int(input())
if a + b > c and a + c > b and b + c > a:
    print(a + b + c)
else:
    print('Invalid')
""",
    note_extra="【已修正原解答的錯誤】原解答的條件寫了兩次 a+b>c、漏掉 b+c>a，且 print(Invalid) 少了引號會造成 NameError。",
    samples=[("5\n6\n13", "Invalid"), ("1\n1\n1", "3")],
    hidden=["13\n5\n6", "5\n13\n6", "3\n4\n5", "1\n2\n3"],
))

# ───────────────────────── 第 3 類 ─────────────────────────
Q.append(dict(
    code="PY301", unit="PY3", title="迴圈整數連加",
    description="請使用迴圈敘述撰寫一程式，讓使用者輸入兩個正整數a、b（a < b），利用迴圈計算從a開始連加到b的總和。例如：輸入a=1、b=100，則輸出結果為5050（1 + 2 + … + 100 = 5050）。",
    input_spec="兩個正整數 a、b（a < b）", output_spec="總和",
    solution="""a = int(input())
b = int(input())
total = 0
for i in range(a, b + 1):
    total += i
print(total)
""",
    samples=[("66\n666", "219966")],
    hidden=["1\n100", "5\n6"],
))

Q.append(dict(
    code="PY302", unit="PY3", title="迴圈偶數連加",
    description="請使用迴圈敘述撰寫一程式，讓使用者輸入兩個正整數a、b（a < b），利用迴圈計算從a開始的偶數連加到b的總和。例如：輸入a=1、b=100，則輸出結果為2550（2 + 4 + … + 100 = 2550）。",
    input_spec="兩個正整數 a、b（a < b）", output_spec="偶數總和",
    solution="""a = int(input())
b = int(input())
total = 0
for i in range(a, b + 1):
    if i % 2 == 0:
        total += i
print(total)
""",
    samples=[("14\n1144", "327714")],
    hidden=["1\n100", "3\n9", "7\n8"],
))

Q.append(dict(
    code="PY303", unit="PY3", title="迴圈數值相乘",
    description="請使用迴圈敘述撰寫一程式，讓使用者輸入一個正整數（<100），然後以三角形的方式依序輸出此數的相乘結果。\n提示：輸出欄寬為4，且需靠右對齊。",
    input_spec="一個正整數（<100）", output_spec="三角形相乘結果",
    solution="""a = int(input())
for i in range(1, a + 1):
    for j in range(1, i + 1):
        print("%4d" % (i * j), end='')
    print()
""",
    samples=[("5", "   1\n   2   4\n   3   6   9\n   4   8  12  16\n   5  10  15  20  25")],
    hidden=["1", "9"],
))

Q.append(dict(
    code="PY304", unit="PY3", title="迴圈倍數總和",
    description="請使用迴圈敘述撰寫一程式，讓使用者輸入一個正整數a，利用迴圈計算從1到a之間，所有5之倍數數字總和。",
    input_spec="一個正整數 a", output_spec="5 的倍數總和",
    solution="""n = int(input())
total = 0
for i in range(1, n + 1):
    if i % 5 == 0:
        total += i
print(total)
""",
    samples=[("21", "50")],
    hidden=["4", "5", "100"],
))

Q.append(dict(
    code="PY305", unit="PY3", title="數字反轉",
    description="請撰寫一程式，讓使用者輸入一個正整數，將此數值以反轉的順序輸出。",
    input_spec="一個正整數", output_spec="反轉後的數字",
    solution="""# 解一：用迴圈取餘數
a = int(input())
if a == 0:
    print(0)
while a != 0:
    print(a % 10, end="")
    a = a // 10
print()

# 解二：用字串反轉
# a = input()
# print(a[::-1])
""",
    samples=[("31283", "38213")],
    hidden=["7", "12345", "120"],
))

Q.append(dict(
    code="PY306", unit="PY3", title="迴圈階乘計算",
    description="請使用迴圈敘述撰寫一程式，讓使用者輸入一個正整數n，利用迴圈計算並輸出n!的值。",
    input_spec="一個正整數 n", output_spec="n! 的值",
    solution="""n = int(input())
result = 1
for i in range(1, n + 1):
    result *= i
print(result)
""",
    samples=[("15", "1307674368000")],
    hidden=["1", "5", "20"],
))

Q.append(dict(
    code="PY307", unit="PY3", title="乘法表",
    description="(1) 請使用迴圈敘述撰寫一程式，要求使用者輸入一個正整數n（n<10），顯示n*n乘法表。\n(2) 每項運算式需進行格式化排列整齊，每個運算子及運算元輸出的欄寬為2，而每項乘積輸出的欄寬為4，皆靠左對齊不跳行。",
    input_spec="一個正整數 n（n<10）", output_spec="n*n 乘法表",
    solution="""n = int(input())
for i in range(1, n + 1):
    for j in range(1, n + 1):
        print('{} * {} = {:<4}'.format(j, i, j * i), end='')
    print()
""",
    samples=[("3", "1 * 1 = 1   2 * 1 = 2   3 * 1 = 3\n1 * 2 = 2   2 * 2 = 4   3 * 2 = 6\n1 * 3 = 3   2 * 3 = 6   3 * 3 = 9")],
    hidden=["1", "5"],
))

Q.append(dict(
    code="PY308", unit="PY3", title="迴圈位數加總",
    description="請使用迴圈敘述撰寫一程式，要求使用者輸入一個數字，此數字代表後面測試資料的數量。每一筆測試資料是一個正整數（由使用者輸入），將此正整數的每位數全部加總起來。",
    input_spec="第一行為測試資料筆數，之後每行一個正整數", output_spec="每筆資料的位數總和",
    solution="""n = int(input())
for _ in range(n):
    num = input()
    total = 0
    for ch in num:
        total += int(ch)
    print("Sum of all digits of " + num + " is " + str(total))
""",
    samples=[("1\n98765", "Sum of all digits of 98765 is 35")],
    hidden=["3\n5\n100\n9999", "2\n1234567890\n11"],
))

Q.append(dict(
    code="PY309", unit="PY3", title="存款總額",
    description="請使用迴圈敘述撰寫一程式，提示使用者輸入金額（如10,000）、年收益率（如5.75），以及經過的月份數（如5），接著顯示每個月的存款總額。\n提示：四捨五入，輸出浮點數到小數點後第二位。\n舉例：假設您存款$10,000，年收益為5.75%。\n過了一個月，存款會是：10000 + 10000 * 5.75 / 1200 = 10047.92\n過了兩個月，存款會是：10047.92 + 10047.92 * 5.75 / 1200 = 10096.06\n過了三個月，存款將是：10096.06 + 10096.06 * 5.75 / 1200 = 10144.44\n以此類推。\n（本題比對時忽略空白與 Tab 的數量，只檢查內容與順序）",
    input_spec="金額、年收益率、月份數", output_spec="每月存款總額表",
    compare="tokens",
    solution="""total = eval(input())
y = eval(input())
m = eval(input())
print('%s \\t  %s' % ('Month', 'Amount'))
for i in range(1, m + 1):
    total += total * y / 1200
    print('%3d \\t %.2f' % (i, total))
""",
    samples=[("50000\n1.3\n5", "Month      Amount\n  1        50054.17\n  2        50108.39\n  3        50162.68\n  4        50217.02\n  5        50271.42")],
    hidden=["10000\n5.75\n3", "2000\n12\n12"],
))

Q.append(dict(
    code="PY310", unit="PY3", title="迴圈公式計算",
    description="請使用迴圈敘述撰寫一程式，讓使用者輸入正整數n (1 < n)，計算以下公式的總和並顯示結果：\n1/(1+√2) + 1/(√2+√3) + 1/(√3+√4) + … + 1/(√(n−1)+√n)\n提示：輸出結果至小數點後四位。",
    input_spec="正整數 n（1 < n）", output_spec="公式總和",
    solution="""n = int(input())
total = 0
for i in range(1, n):
    total += 1 / (i ** 0.5 + (i + 1) ** 0.5)
print('%.4f' % total)
""",
    samples=[("8", "1.8284")],
    hidden=["2", "100"],
))
