import urllib.request, ssl
ctx = ssl.create_default_context()
for u in ["https://d26ms337shgvg4.cloudfront.net/2160fc84ee4e40fe089692f129e5717466bf1e7704826ebfacca9d15d2002bc6426f0650f03caa2d68b5fea944e35edcb88dc9988233de3c072aaf6b/logo-deskmanager-branca.png",
          "https://www.deskmanager.com.br/wp-content/uploads/2024/12/deskmanager-logo-jan26.png"]:
    try:
        r = urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), context=ctx, timeout=30)
        print(r.status, r.headers.get("content-type"), len(r.read()), u[:70])
    except Exception as e:
        print("ERRO", e, u[:70])
