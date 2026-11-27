h = open("live/8704_page_0810.html", encoding="utf-8").read()
i = h.index('<div class="wrap">')
print(h[i:])
