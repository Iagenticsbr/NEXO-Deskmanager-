from dm_deploy import pull
d, f, t = pull("8162")
by = {b["name"]: b for b in f["config"]}
open("x12_out.html", "w", encoding="utf-8").write(by["PARSE_Page_Html"]["jsonata"])
print(f["tree"][:300])
