import re, urllib.request, ssl, sys
src = open("live/8238__PARSE_External_MiniApp.txt", encoding="utf-8").read()
h = re.search(r"var _h='([^']+)'\+'([^']+)'", src)
host = h.group(1) + h.group(2)
T = dict(re.findall(r"'(frame_\d)':\['(\d+)','([^']+)','([^']+)','get=true'\]", src) and
         [(m[0], m[1:]) for m in re.findall(r"'(frame_\d)':\['(\d+)','([^']+)','([^']+)','get=true'\]", src)])
ctx = ssl.create_default_context()
for fr, (mid, a, b) in T.items():
    url = "%s/?token=iagentics.%s.%s%s&get=true&_v=1" % (host, mid, a, b)
    try:
        r = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), context=ctx, timeout=60)
        body = r.read().decode("utf-8", "replace")
        print(fr, mid, r.status, len(body), repr(body[:120]))
        open("live/served_%s.html" % mid, "w", encoding="utf-8").write(body)
    except Exception as e:
        print(fr, mid, "ERRO", e)
