import sys, re
s = open("live/8238_PARSE_App_0810.py.txt", encoding="utf-8").read()
a = s.index("def render")
print(s[a:a + 3500])
print("=====")
m = s.index("categories")
print(s[m - 200:m + 1500])
