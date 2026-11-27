import urllib.request, ssl
ctx = ssl.create_default_context()
url = "https://ue2pct2dnqdukbie6pcbshugcq0pkxcf.lambda-url.us-east-1.on.aws/request.info?id=09694a81-00e9-4901-bd19-90d6084410e4&get=true"
r = urllib.request.Request(url, headers={"Accept": "*/*"})
data = urllib.request.urlopen(r, context=ctx, timeout=30).read().decode("utf-8", errors="replace")
open("_log_req_1337.txt", "w", encoding="utf-8").write(data)
print("LEN", len(data))
for termo in ["ronaldo", "IAG-180", "TESTE", "Reply", "reply", "subject", "Subject", "from", "From", "alanrodrigues"]:
    i = data.lower().find(termo.lower())
    if i >= 0:
        print("HIT %-12s @ %d: %s" % (termo, i, data[max(0,i-40):i+120].replace(chr(10),' ')))
