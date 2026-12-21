# -*- coding: utf-8 -*-
"""R44 / IAG-307 - helpers para chamar os Maestros do Nexo pelo webhook, com ctx assinado (mesmo formato do build_nx).
Le frames, segredo e masters das constantes do NEXO do ambiente (8533 no hmg). Nao imprime segredos."""
import base64, hashlib, hmac, json, time, urllib.parse
import requests
from _env import Amb

NEXO = {"hmg": "8533", "iagentics": "8238"}


class Nexo:
    def __init__(self, amb="hmg"):
        self.A = Amb(amb)
        self.A.login()
        d, fluxo = self.A.pull(NEXO[amb])
        cst = {c["key"]: c["value"] for c in fluxo.get("constants", [])}
        self.secret = cst.get("CST_NX_SECRET", "")
        self.masters = [x.strip().lower() for x in cst.get("CST_NX_MASTERS", "").split(",") if x.strip()]
        self.master = self.masters[0] if self.masters else ""
        self.frames = json.loads(base64.b64decode(cst.get("CST_NX_FRAMES_B64") or "e30=").decode())
        self.H = {"Authorization": self.A.tok, "Content-Type": "application/json"}

    def sign(self, email, nome="", ttl=3600, secret=None):
        part = base64.urlsafe_b64encode(json.dumps({"e": email, "n": nome or email, "x": int(time.time()) + ttl}, separators=(",", ":")).encode()).decode().rstrip("=")
        sig = base64.urlsafe_b64encode(hmac.new((secret or self.secret).encode(), ("nx1." + part).encode(), hashlib.sha256).digest()).decode().rstrip("=")
        return part + "." + sig

    def call(self, frame, payload, timeout=120):
        url = self.frames[frame]
        for t in range(3):
            try:
                r = requests.post(url, json=payload, timeout=timeout)
                try:
                    return r.json()
                except Exception:
                    return {"ok": "N", "erro": "resposta nao-JSON", "http": r.status_code, "raw": r.text[:300]}
            except requests.exceptions.RequestException as e:
                last = e
                time.sleep(2)
        return {"ok": "N", "erro": "conexao: %s" % str(last)[:120]}

    def um(self, tid, chave):
        r = requests.post("https://api.desk.ms/TablesMaestro%d" % tid, headers=self.H, json={"Chave": str(chave)}, timeout=40)
        try:
            return (r.json() or {}).get("TTableMaestro") or {}
        except Exception:
            return {}

    def put(self, tid, row):
        r = requests.put("https://api.desk.ms/TablesMaestro%d" % tid, headers=self.H, json={"TTableMaestro": row}, timeout=40)
        return r.status_code, r.text[:300]

    def delete(self, tid, chave):
        r = requests.delete("https://api.desk.ms/TablesMaestro%d" % tid, headers=self.H, json={"Chave": str(chave)}, timeout=40)
        return r.status_code, r.text[:200]
