import re, urllib.request, ssl, time
page = open("live/8704_page_0810.html", encoding="utf-8").read()
URL = re.search(r'var URL_T="([^"]+)"', page).group(1)
r = urllib.request.urlopen(URL + "&get=true&_v=%d" % int(time.time()), context=ssl.create_default_context(), timeout=60)
h = r.read().decode("utf-8", "replace")
print(r.status, len(h), all(a in h for a in ('id="t_hrfq"', 'id="t_hrc"', 'id="t_hsp"', "acao:'Historicos'", "function hCsv(", "function renderHist(")))

