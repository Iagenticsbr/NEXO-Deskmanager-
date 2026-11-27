# -*- coding: utf-8 -*-
import json, os, requests
st = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "estado.json"), encoding="utf-8"))
from r23_env import Amb
A = Amb("hmg"); A.login()
for k, ch in st["maestros"].items():
    d, f = A.pull(ch)
    r = requests.get(d["TMaestro"]["TokenGet"], timeout=60)
    print(k, ch, r.headers.get("content-type"), len(r.content), r.headers.get("access-control-allow-origin"))
