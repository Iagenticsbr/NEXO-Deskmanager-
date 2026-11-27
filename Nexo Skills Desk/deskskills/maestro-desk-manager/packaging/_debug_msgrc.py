import json
raw = open("_iag39_js_extraido.js", encoding="utf-8").read()
idx = raw.find("MSG_RC")
trecho = raw[idx:idx+140]
with open("_debug_msgrc_out.txt", "w", encoding="utf-8") as f:
    f.write(trecho)
print("ok, idx=", idx, "len=", len(trecho))
