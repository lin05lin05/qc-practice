# 第 4～6 類題庫原始資料（測資由 Notion 截圖轉錄，參考解答已修復格式）
# 截圖中「輸入與輸出交雜、輸出以粗體表示」但程式沒有提示字的題目，實際 stdout 只有粗體部分 → 用分開式
# 有 input('提示字') 且提示字屬於輸出的題目（PY609、PY610）→ 用互動式

DEFAULT_NOTE = "此解答僅為其中一種解題方式，供參考。"

UNITS = [
    {"code": "PY4", "title": "第4類：進階流程控制", "sort_order": 4},
    {"code": "PY5", "title": "第5類：函式（Function）", "sort_order": 5},
    {"code": "PY6", "title": "第6類：串列（List）的運作", "sort_order": 6},
]

Q = []

# ───────────────────────── 第 4 類 ─────────────────────────
Q.append(dict(
    code="PY401", unit="PY4", title="最小值",
    description="請撰寫一程式，由使用者輸入十個數字，然後找出其最小值，最後輸出最小值。",
    input_spec="十個數字", output_spec="最小值",
    solution="""num = []
for i in range(10):
    num.append(eval(input()))
print(min(num))
""",
    samples=[("23\n57\n48\n2\n99\n70\n9\n65\n35\n88", "2")],
    hidden=["5\n4\n3\n2\n1\n0\n-1\n-2\n-3\n-4", "7\n7\n7\n7\n7\n7\n7\n7\n7\n7", "1.5\n2\n0.5\n3\n4\n5\n6\n7\n8\n9"],
))

Q.append(dict(
    code="PY402", unit="PY4", title="不定數迴圈-最小值",
    description="請撰寫一程式，讓使用者輸入數字，輸入的動作直到輸入值為9999才結束，然後找出其最小值，並輸出最小值。",
    input_spec="數個數字，以 9999 結束", output_spec="最小值",
    solution="""n = []
while True:
    value = eval(input())
    if value == 9999:
        break
    n.append(value)
print(min(n))
""",
    samples=[("29\n100\n948\n377\n-28\n0\n-388\n9999", "-388")],
    hidden=["5\n9999", "-1\n-1\n3\n9999", "10000\n20000\n9998\n9999"],
))

Q.append(dict(
    code="PY403", unit="PY4", title="倍數總和計算",
    description="請撰寫一程式，讓使用者輸入兩個正整數a、b（a<=b），輸出從a到b（包含a和b）之間4或9的倍數（一列輸出十個數字、欄寬為4、靠左對齊）以及倍數之個數、總和。",
    input_spec="兩個正整數 a、b（a<=b）", output_spec="4 或 9 的倍數（每列十個）、個數、總和",
    solution="""a = int(input())
b = int(input())
total = 0
count = 0
for i in range(a, b + 1):
    if i % 4 == 0 or i % 9 == 0:
        count += 1
        print("{:<4d}".format(i), end="")
        if count % 10 == 0:
            print()
        total += i
print()
print(count)
print(total)
""",
    samples=[("5\n55", "8   9   12  16  18  20  24  27  28  32\n36  40  44  45  48  52  54\n17\n513")],
    hidden=["4\n4", "1\n100", "30\n40"],
))

Q.append(dict(
    code="PY404", unit="PY4", title="數字反轉判斷",
    description="請撰寫一程式，讓使用者輸入一個正整數，將此正整數以反轉的順序輸出，並判斷如輸入0，則輸出為0。",
    input_spec="一個正整數（或 0）", output_spec="反轉後的數字",
    solution="""n = input()
print(n[::-1])
""",
    samples=[("31283", "38213")],
    hidden=["0", "7", "987654321"],
))

Q.append(dict(
    code="PY405", unit="PY4", title="不定數迴圈-分數等級",
    description="請撰寫一程式，以不定數迴圈的方式輸入一個正整數（代表分數），之後根據以下分數與GPA的對照表，印出其所對應的GPA。假設此不定數迴圈輸入-9999則會結束此迴圈。標準如下：\n90 ~ 100：A\n80 ~ 89：B\n70 ~ 79：C\n60 ~ 69：D\n0 ~ 59：E",
    input_spec="數個分數，以 -9999 結束", output_spec="每個分數對應的 GPA",
    solution="""while True:
    n = int(input())
    if n == -9999:
        break
    if 0 <= n < 60:
        print('E')
    elif 60 <= n < 70:
        print('D')
    elif 70 <= n < 80:
        print('C')
    elif 80 <= n < 90:
        print('B')
    elif 90 <= n <= 100:
        print('A')
""",
    note_extra="【已修正原解答的錯誤】原解答的條件寫成 n>0，輸入 0 分時什麼都不會印；題目規定 0～59 為 E，已改為 n>=0。",
    samples=[("75\n39\n100\n85\n65\n-9999", "C\nE\nA\nB\nD")],
    hidden=["0\n59\n60\n90\n-9999", "89\n79\n69\n-9999", "-9999"],
))

Q.append(dict(
    code="PY406", unit="PY4", title="不定數迴圈-BMI計算",
    description="請撰寫一程式，以不定數迴圈的方式輸入身高與體重，計算出BMI之後再根據以下對照表，印出BMI及相對應的BMI代表意義（State）。假設此不定數迴圈輸入-9999則會結束此迴圈。標準如下：\nBMI < 18.5：under weight\n18.5 <= BMI < 25：normal\n25.0 <= BMI < 30：over weight\n30 <= BMI：fat\n提示：輸出浮點數到小數點後第二位。不需考慮男性或女性標準。\nBMI = 體重(kg) / 身高²(m)",
    input_spec="身高（公分）、體重（公斤），重複輸入，身高輸入 -9999 結束", output_spec="BMI 與代表意義",
    solution="""while True:
    h = float(input())
    if h == -9999:
        break
    w = float(input())
    bmi = w / (h / 100) ** 2
    print(f'BMI: {bmi:.2f}')
    if bmi < 18.5:
        print("State: under weight")
    elif bmi < 25:
        print("State: normal")
    elif bmi < 30:
        print("State: over weight")
    else:
        print("State: fat")
""",
    samples=[("176\n80\n170\n100\n-9999", "BMI: 25.83\nState: over weight\nBMI: 34.60\nState: fat")],
    hidden=["160\n40\n-9999", "170\n60\n150\n70\n-9999"],
))

Q.append(dict(
    code="PY407", unit="PY4", title="不定數迴圈-閏年判斷",
    description="(1) 請撰寫一程式，以不定數迴圈的方式讓使用者輸入西元年份，然後判斷它是否為閏年（leap year）或平年。其判斷規則如下：每四年一閏，每百年不閏，但每四百年也一閏。\n(2) 假設此不定數迴圈輸入-9999則會結束此迴圈。",
    input_spec="數個西元年份，以 -9999 結束", output_spec="每個年份的判斷結果",
    solution="""year = int(input())
while year != -9999:
    if (year % 4 == 0 and year % 100 != 0) or year % 400 == 0:
        print('%d is a leap year.' % year)
    else:
        print('%d is not a leap year.' % year)
    year = int(input())
""",
    samples=[("2017\n2000\n2016\n2009\n2018\n-9999",
              "2017 is not a leap year.\n2000 is a leap year.\n2016 is a leap year.\n2009 is not a leap year.\n2018 is not a leap year.")],
    hidden=["1900\n2400\n-9999", "2024\n-9999"],
))

Q.append(dict(
    code="PY408", unit="PY4", title="奇偶數個數計算",
    description="請撰寫一程式，讓使用者輸入十個整數，計算並輸出偶數和奇數的個數。",
    input_spec="十個整數", output_spec="偶數與奇數的個數",
    solution="""even = odd = 0
for _ in range(10):
    if int(input()) % 2 == 0:
        even += 1
    else:
        odd += 1
print(f'Even numbers: {even}')
print(f'Odd numbers: {odd}')
""",
    samples=[("69\n48\n19\n91\n83\n22\n18\n37\n82\n40", "Even numbers: 5\nOdd numbers: 5")],
    hidden=["2\n4\n6\n8\n10\n12\n14\n16\n18\n0", "1\n3\n5\n7\n9\n11\n13\n15\n17\n-1"],
))

Q.append(dict(
    code="PY409", unit="PY4", title="得票數計算",
    description="某次選舉有兩位候選人，分別是No.1: Nami、No.2: Chopper。請撰寫一程式，輸入五張選票，輸入值如為1即表示針對1號候選人投票；輸入值如為2即表示針對2號候選人投票，如輸入其他值則視為廢票。每次投完後需印出目前每位候選人的得票數，最後印出最高票者為當選人；如最終計算有相同的最高票數者或無法選出最高票者，顯示【=> No one won the election.】。",
    input_spec="五張選票", output_spec="每次投票後的得票數，以及當選結果",
    solution="""count1 = 0
count2 = 0
null = 0
for i in range(5):
    vote = int(input())
    if vote == 1:
        count1 += 1
    elif vote == 2:
        count2 += 1
    else:
        null += 1
    print("Total votes of No.1: Nami =  %d" % count1)
    print("Total votes of No.2: Chopper =  %d" % count2)
    print("Total null votes =  %d" % null)
if count1 > count2:
    print("=> No.1 Nami won the election.")
elif count1 < count2:
    print("=> No.2 Chopper won the election.")
else:
    print("=> No one won the election.")
""",
    samples=[("2\n1\n8\n2\n2",
              "Total votes of No.1: Nami =  0\nTotal votes of No.2: Chopper =  1\nTotal null votes =  0\n"
              "Total votes of No.1: Nami =  1\nTotal votes of No.2: Chopper =  1\nTotal null votes =  0\n"
              "Total votes of No.1: Nami =  1\nTotal votes of No.2: Chopper =  1\nTotal null votes =  1\n"
              "Total votes of No.1: Nami =  1\nTotal votes of No.2: Chopper =  2\nTotal null votes =  1\n"
              "Total votes of No.1: Nami =  1\nTotal votes of No.2: Chopper =  3\nTotal null votes =  1\n"
              "=> No.2 Chopper won the election.")],
    hidden=["1\n1\n2\n3\n2", "1\n1\n1\n2\n0", "0\n0\n0\n0\n0"],
))

Q.append(dict(
    code="PY410", unit="PY4", title="繪製等腰三角形",
    description="請撰寫一程式，依照使用者輸入的n，畫出對應的等腰三角形。",
    input_spec="正整數 n", output_spec="n 層的等腰三角形",
    solution="""n = int(input())
for i in range(n, 0, -1):
    print(' ' * (i - 1) + '*' * (1 + 2 * (n - i)))
""",
    samples=[("7", "      *\n     ***\n    *****\n   *******\n  *********\n ***********\n*************")],
    hidden=["1", "3"],
))

# ───────────────────────── 第 5 類 ─────────────────────────
Q.append(dict(
    code="PY501", unit="PY5", title="訊息顯示",
    description="請撰寫一程式，呼叫函式compute()，該函式功能為讓使用者輸入系別（Department）、學號（Student ID）和姓名（Name）並顯示這些訊息。",
    input_spec="系別、學號、姓名", output_spec="格式化的個人資訊",
    solution="""def compute():
    department = input()
    student_id = input()
    name = input()
    print('Department:', department)
    print('Student ID:', student_id)
    print('Name:', name)

compute()
""",
    samples=[("Information Management\n123456789\nTina Chen", "Department: Information Management\nStudent ID: 123456789\nName: Tina Chen")],
    hidden=["Computer Science\nA1100001\nLin", "Math\n0\nWang Xiao Ming"],
))

Q.append(dict(
    code="PY502", unit="PY5", title="乘積",
    description="請撰寫一程式，將使用者輸入的兩個整數作為參數傳遞給一個名為compute(x, y)的函式，此函式將回傳x和y的乘積。",
    input_spec="兩個整數 x、y", output_spec="乘積",
    solution="""def compute(x, y):
    return x * y

x = int(input())
y = int(input())
print(compute(x, y))
""",
    samples=[("56\n11", "616")],
    hidden=["0\n99", "-7\n8", "12345\n6789"],
))

Q.append(dict(
    code="PY503", unit="PY5", title="連加計算",
    description="請撰寫一程式，讓使用者輸入兩個整數，接著呼叫函式compute()，此函式接收兩個參數a、b，並回傳從a連加到b的和。",
    input_spec="兩個整數 a、b", output_spec="a 連加到 b 的和",
    solution="""def compute(a, b):
    ans = 0
    for i in range(a, b + 1):
        ans += i
    return ans

x = int(input())
y = int(input())
print(compute(x, y))
""",
    samples=[("33\n66", "1683")],
    hidden=["1\n100", "-5\n5", "7\n7"],
))

Q.append(dict(
    code="PY504", unit="PY5", title="次方計算",
    description="請撰寫一程式，讓使用者輸入兩個整數，接著呼叫函式compute()，此函式接收兩個參數a、b，並回傳a^b的值。",
    input_spec="兩個整數 a、b", output_spec="a 的 b 次方",
    solution="""def compute(a, b):
    return a ** b

x = int(input())
y = int(input())
print(compute(x, y))
""",
    samples=[("14\n3", "2744")],
    hidden=["2\n10", "5\n0", "-3\n3"],
))

Q.append(dict(
    code="PY505", unit="PY5", title="依參數格式化輸出",
    description="請撰寫一程式，將使用者輸入的三個參數，變數名稱分別為a（代表字元character）、x（代表個數）、y（代表列數），作為參數傳遞給一個名為compute()的函式，該函式功能為：一列印出x個a字元，總共印出y列。\n提示：輸出的每一個字元後方有一空格。",
    input_spec="字元 a、個數 x、列數 y", output_spec="y 列、每列 x 個字元",
    solution="""def compute(a, x, y):
    for i in range(y):
        for j in range(x):
            print('%c ' % a, end='')
        print()

a = input()
x = int(input())
y = int(input())
compute(a, x, y)
""",
    samples=[("e\n5\n4", "e e e e e\ne e e e e\ne e e e e\ne e e e e")],
    hidden=["#\n1\n1", "*\n3\n2"],
))

Q.append(dict(
    code="PY506", unit="PY5", title="一元二次方程式",
    description="請撰寫一程式，將使用者輸入的三個整數（代表一元二次方程式 ax^2+bx+c=0 的三個係數a、b、c）作為參數傳遞給一個名為compute()的函式，該函式回傳方程式的解，如無解則輸出【Your equation has no root.】\n提示：輸出有順序性，回傳方程式的解，無須考慮小數點位數",
    input_spec="三個整數 a、b、c", output_spec="方程式的解（兩解時先大後小，以「, 」分隔），或無解訊息",
    solution="""def compute(a, b, c):
    d = b ** 2 - 4 * a * c
    if d < 0:
        print("Your equation has no root.")
    elif d == 0:
        print(-b / (2 * a))
    else:
        x1 = (-b + d ** 0.5) / (2 * a)
        x2 = (-b - d ** 0.5) / (2 * a)
        print('{}, {}'.format(x1, x2))

a = int(input())
b = int(input())
c = int(input())
compute(a, b, c)
""",
    note_extra="【已修正原解答的錯誤】原解一、解二在重根時都寫成 -b/2*a（運算順序會變成 (-b/2)*a），應為 -b/(2*a)；另原解一固定輸出到小數點後一位，與「無須考慮小數點位數」不符，改以解二為準。",
    samples=[("2\n-3\n1", "1.0, 0.5")],
    hidden=["1\n2\n5", "1\n-2\n1", "2\n4\n2", "1\n0\n-4"],
))

Q.append(dict(
    code="PY507", unit="PY5", title="質數",
    description="請撰寫一程式，讓使用者輸入一個整數x，並將x傳遞給名為compute()的函式，此函式將回傳x是否為質數（Prime number）的布林值，接著再將判斷結果輸出。如輸入值為質數顯示【Prime】，否則顯示【Not Prime】。",
    input_spec="一個整數 x", output_spec="Prime 或 Not Prime",
    solution="""def compute(x):
    if x <= 1:
        return False
    for i in range(2, x):
        if x % i == 0:
            return False
    return True

x = int(input())
if compute(x):
    print('Prime')
else:
    print('Not Prime')
""",
    samples=[("3", "Prime"), ("6", "Not Prime")],
    hidden=["1", "2", "97", "91"],
))

Q.append(dict(
    code="PY508", unit="PY5", title="最大公因數",
    description="請撰寫一程式，讓使用者輸入兩個正整數x、y，並將x與y傳遞給名為compute()的函式，此函式回傳x和y的最大公因數。",
    input_spec="兩個正整數，以逗號分隔（例如 12,8）", output_spec="最大公因數",
    solution="""def compute(x, y):
    while y != 0:
        x, y = y, x % y
    return x

x, y = eval(input())
print(compute(x, y))
""",
    samples=[("12,8", "4")],
    hidden=["7,13", "100,75", "9,9"],
))

Q.append(dict(
    code="PY509", unit="PY5", title="最簡分數相加",
    description="請撰寫一程式，讓使用者輸入二個分數，分別是x/y和m/n（其中x、y、m、n皆為正整數），計算這兩個分數的和為p/q，接著將p和q傳遞給名為compute()函式，此函式回傳p和q的最大公因數（Greatest Common Divisor, GCD）。再將p和q各除以其最大公因數，最後輸出的結果必須以最簡分數表示。",
    input_spec="兩行，每行一個分數的分子與分母，以逗號分隔（例如 1,2）", output_spec="x/y + m/n = 最簡分數",
    solution="""import math

def compute(x, y):
    return math.gcd(x, y)

x, y = eval(input())
m, n = eval(input())
q = y * n
p = m * y + x * n
g = compute(p, q)
print(f'{x}/{y} + {m}/{n} = {p // g}/{q // g}')
""",
    samples=[("1,2\n1,6", "1/2 + 1/6 = 2/3")],
    hidden=["1,3\n1,6", "2,3\n3,4", "1,2\n1,2"],
))

Q.append(dict(
    code="PY510", unit="PY5", title="費氏數列",
    description="請撰寫一程式，計算費氏數列（Fibonacci numbers），使用者輸入一正整數num (num>=2)，並將它傳遞給名為compute()的函式，此函式將輸出費氏數列前num個的數值。\n提示：費氏數列的某一項數字是其前兩項的和，而且第0項為0，第一項為1，表示方式如下：\nF0 = 0\nF1 = 1\nFn = Fn−1 + Fn−2",
    input_spec="正整數 num（num>=2）", output_spec="費氏數列前 num 項，以空白分隔",
    solution="""def compute(n):
    pre, curr = 0, 1
    print(0, 1, end=' ')
    for i in range(2, n):
        pre, curr = curr, pre + curr
        print(curr, end=' ')
    print()

num = int(input())
compute(num)
""",
    samples=[("10", "0 1 1 2 3 5 8 13 21 34")],
    hidden=["2", "3", "30"],
))

# ───────────────────────── 第 6 類 ─────────────────────────
Q.append(dict(
    code="PY601", unit="PY6", title="偶數索引值加總",
    description="請撰寫一程式，利用一維串列存放使用者輸入的12個正整數（範圍1~99）。顯示這些數字，接著將串列索引為偶數的數字相加並輸出結果。\n提示：輸出每一個數字欄寬設定為3，每3個一列，靠右對齊。",
    input_spec="12 個正整數（1～99）", output_spec="每列 3 個數字，最後輸出索引為偶數的總和",
    solution="""nums = []
for i in range(12):
    nums.append(int(input()))
for i in range(12):
    print('{:>3d}'.format(nums[i]), end='')
    if i % 3 == 2:
        print()
print(sum(nums[0::2]))
""",
    samples=[("56\n45\n43\n22\n3\n1\n39\n20\n93\n18\n44\n83", " 56 45 43\n 22  3  1\n 39 20 93\n 18 44 83\n278")],
    hidden=["1\n2\n3\n4\n5\n6\n7\n8\n9\n10\n11\n12", "99\n99\n99\n99\n99\n99\n99\n99\n99\n99\n99\n99"],
))

Q.append(dict(
    code="PY602", unit="PY6", title="撲克牌總和",
    description="請撰寫一程式，讓使用者輸入52張牌中的5張，計算並輸出其總和。\n提示：J、Q、K以及A分別代表11、12、13以及1。",
    input_spec="5 張牌（2～10、J、Q、K、A）", output_spec="總和",
    solution="""face = {'J': 11, 'Q': 12, 'K': 13, 'A': 1}
total = 0
for i in range(5):
    card = input()
    total += face[card] if card in face else int(card)
print(total)
""",
    samples=[("5\n10\nK\n3\nA", "32")],
    hidden=["J\nQ\nK\nA\n2", "10\n10\n10\n10\n10", "A\nA\nA\nA\nA"],
))

Q.append(dict(
    code="PY603", unit="PY6", title="最大的三個數",
    description="請撰寫一程式，要求使用者輸入十個數字並存放在串列中。接著由大到小的順序顯示最大的3個數字。",
    input_spec="十個數字", output_spec="最大的 3 個數字（由大到小，以空白分隔）",
    solution="""m = []
for i in range(10):
    m.append(int(input()))
m.sort(reverse=True)
print(m[0], m[1], m[2])
""",
    samples=[("40\n32\n12\n29\n20\n19\n38\n48\n57\n44", "57 48 44")],
    hidden=["1\n2\n3\n4\n5\n6\n7\n8\n9\n10", "5\n9\n9\n1\n2\n3\n4\n0\n-1\n7"],
))

Q.append(dict(
    code="PY604", unit="PY6", title="眾數",
    description="請撰寫一程式，讓使用者輸入十個整數作為樣本數，輸出眾數（樣本中出現最多次的數字）及其出現的次數。\n提示：假設樣本中只有一個眾數。",
    input_spec="十個整數", output_spec="眾數、出現次數",
    solution="""nums = []
for i in range(10):
    nums.append(int(input()))
mode = max(nums, key=nums.count)
print(mode)
print(nums.count(mode))
""",
    samples=[("34\n18\n22\n32\n18\n29\n30\n38\n42\n18", "18\n3")],
    hidden=["1\n2\n3\n4\n5\n6\n7\n8\n9\n9", "50\n50\n50\n50\n50\n50\n50\n1\n2\n3"],
))

Q.append(dict(
    code="PY605", unit="PY6", title="去除最大最小值求平均",
    description="請撰寫一程式，讓使用者輸入十個成績，接下來將十個成績中最小和最大值（最小、最大值不重複）以外的成績作加總及平均，並輸出結果。\n提示：平均值輸出到小數點後第二位。",
    input_spec="十個成績", output_spec="總和、平均",
    solution="""n = []
for i in range(10):
    n.append(eval(input()))
s = sum(n) - max(n) - min(n)
print(s)
print("%.2f" % (s / 8))
""",
    samples=[("89\n78\n67\n80\n75\n98\n77\n89\n76\n60", "631\n78.88")],
    hidden=["1\n2\n3\n4\n5\n6\n7\n8\n9\n10", "100\n0\n50\n50\n50\n50\n50\n50\n50\n51"],
))

Q.append(dict(
    code="PY606", unit="PY6", title="二維串列行列數",
    description="請撰寫一程式，讓使用者輸入兩個正整數rows、cols，分別表示二維串列lst 的「第一個維度大小」與「第二個維度大小」。\n串列元素[row][col]所儲存的數字，其規則為：row、col 的交點值 = 第二個維度的索引col – 第一個維度的索引row。\n接著以該串列作為參數呼叫函式compute()輸出串列。\n提示：每個數字欄寬為4，靠右對齊。",
    input_spec="兩個正整數 rows、cols", output_spec="二維串列內容",
    solution="""def compute(lst):
    for row in lst:
        for v in row:
            print("%4d" % v, end='')
        print()

rows = int(input())
cols = int(input())
lst = [[c - r for c in range(cols)] for r in range(rows)]
compute(lst)
""",
    note_extra="【已修正原解答的錯誤】原解答沒有建立二維串列，而是把 rows、cols 直接傳給 compute()；已改成依題意先建立串列 lst 再傳入。",
    samples=[("5\n10", "   0   1   2   3   4   5   6   7   8   9\n  -1   0   1   2   3   4   5   6   7   8\n  -2  -1   0   1   2   3   4   5   6   7\n  -3  -2  -1   0   1   2   3   4   5   6\n  -4  -3  -2  -1   0   1   2   3   4   5")],
    hidden=["1\n1", "3\n2"],
))

Q.append(dict(
    code="PY607", unit="PY6", title="成績計算",
    description="請撰寫一程式，讓使用者輸入三位學生各五筆成績，接著再計算並輸出每位學生的總分及平均分數。\n提示：平均分數輸出到小數點後第二位",
    input_spec="三位學生，每位五筆成績", output_spec="每位學生的總分與平均",
    solution="""names = ["1st", "2nd", "3rd"]
scores = []
for i in range(3):
    print("The {} student:".format(names[i]))
    scores.append([int(input()) for j in range(5)])
for i in range(3):
    print("Student %d" % (i + 1))
    print("#Sum %d" % sum(scores[i]))
    print("#Average %.2f" % (sum(scores[i]) / 5))
""",
    samples=[("78\n89\n88\n70\n60\n90\n78\n66\n68\n78\n69\n97\n70\n89\n90",
              "The 1st student:\nThe 2nd student:\nThe 3rd student:\n"
              "Student 1\n#Sum 385\n#Average 77.00\nStudent 2\n#Sum 380\n#Average 76.00\nStudent 3\n#Sum 415\n#Average 83.00")],
    hidden=["100\n100\n100\n100\n100\n0\n0\n0\n0\n0\n1\n2\n3\n4\n6"],
))

Q.append(dict(
    code="PY608", unit="PY6", title="最大最小值索引",
    description="請撰寫一程式，讓使用者建立一個3*3的矩陣，其內容為從鍵盤輸入的整數（不重複），接著輸出矩陣最大值與最小值的索引。",
    input_spec="9 個不重複的整數（依列輸入）", output_spec="最大值與最小值的索引",
    solution="""n = []
for i in range(9):
    n.append(int(input()))
big = max(n)
bi = n.index(big)
small = min(n)
si = n.index(small)
print("Index of the largest number {} is: ({}, {})".format(big, bi // 3, bi % 3))
print("Index of the smallest number {} is: ({}, {})".format(small, si // 3, si % 3))
""",
    samples=[("6\n4\n8\n39\n12\n3\n-3\n49\n33", "Index of the largest number 49 is: (2, 1)\nIndex of the smallest number -3 is: (2, 0)")],
    hidden=["1\n2\n3\n4\n5\n6\n7\n8\n9", "90\n-1\n5\n6\n7\n8\n9\n10\n11"],
))

Q.append(dict(
    code="PY609", unit="PY6", title="矩陣相加",
    description="請撰寫一程式，讓使用者建立兩個2*2的矩陣，其內容為從鍵盤輸入的整數，接著輸出這兩個矩陣的內容以及它們相加的結果。",
    input_spec="兩個 2*2 矩陣，共 8 個整數", output_spec="兩個矩陣與相加結果",
    io_mode="interactive",
    solution="""L1 = [[0, 0], [0, 0]]
L2 = [[0, 0], [0, 0]]
print('Enter matrix 1:')
for i in range(2):
    for j in range(2):
        L1[i][j] = int(input('[%d, %d]: ' % (i + 1, j + 1)))
print('Enter matrix 2:')
for i in range(2):
    for j in range(2):
        L2[i][j] = int(input('[%d, %d]: ' % (i + 1, j + 1)))
print('Matrix 1:')
for i in range(2):
    for j in range(2):
        print(L1[i][j], end=' ')
    print()
print('Matrix 2:')
for i in range(2):
    for j in range(2):
        print(L2[i][j], end=' ')
    print()
print('Sum of 2 matrices:')
for i in range(2):
    for j in range(2):
        print(L1[i][j] + L2[i][j], end=' ')
    print()
""",
    samples=[("3\n5\n7\n5\n6\n9\n8\n3",
              "Enter matrix 1:\n[1, 1]: 3\n[1, 2]: 5\n[2, 1]: 7\n[2, 2]: 5\n"
              "Enter matrix 2:\n[1, 1]: 6\n[1, 2]: 9\n[2, 1]: 8\n[2, 2]: 3\n"
              "Matrix 1:\n3 5\n7 5\nMatrix 2:\n6 9\n8 3\nSum of 2 matrices:\n9 14\n15 8")],
    hidden=["0\n0\n0\n0\n0\n0\n0\n0", "-1\n2\n-3\n4\n1\n-2\n3\n-4"],
))

Q.append(dict(
    code="PY610", unit="PY6", title="溫度統計",
    description="請撰寫一程式，讓使用者輸入四週各三天的溫度，接著計算並輸出這四週的平均溫度及最高、最低溫度。\n提示1：平均溫度輸出到小數點後第二位。\n提示2：最高溫度及最低溫度的輸出，如為31時，則輸出31，如為31.1時，則輸出31.1。\n（注意：「Day 1:」冒號後面沒有空格；「Average:」等冒號後面有一個空格）",
    input_spec="四週、每週三天的溫度，共 12 筆", output_spec="平均溫度、最高溫度、最低溫度",
    io_mode="interactive",
    solution="""temps = []
for w in range(1, 5):
    print("Week %d:" % w)
    for d in range(1, 4):
        temps.append(eval(input("Day %d:" % d)))
print("Average: %.2f" % (sum(temps) / len(temps)))
print("Highest:", max(temps))
print("Lowest:", min(temps))
""",
    samples=[("23.1\n24\n23.5\n32\n33\n35.3\n29\n30\n26\n27.6\n25\n28.8",
              "Week 1:\nDay 1:23.1\nDay 2:24\nDay 3:23.5\nWeek 2:\nDay 1:32\nDay 2:33\nDay 3:35.3\n"
              "Week 3:\nDay 1:29\nDay 2:30\nDay 3:26\nWeek 4:\nDay 1:27.6\nDay 2:25\nDay 3:28.8\n"
              "Average: 28.11\nHighest: 35.3\nLowest: 23.1")],
    hidden=["20\n21\n22\n23\n24\n25\n26\n27\n28\n29\n30\n31", "-2.5\n0\n3\n1\n1\n1\n1\n1\n1\n1\n1\n1"],
))
