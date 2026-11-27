"""Deploy do novo shell (8238): constantes, PARSE_Config, PARSE_MiniApp (build_nx) e PARSE_External_MiniApp."""
import re, json, base64

BUILD_NX = '''
def build_nx(memoria):
    import requests, json, base64, hmac, hashlib, time
    out = {"nome": "", "email": "", "op": "", "alias": "", "perfis": ["solicitante"], "frames": {}, "ctx": "", "ok": False}
    try:
        cfg = memoria.get("PARSE_Config", {}) or {}
        cron = memoria.get("CRON_comprai_auth", {}) or {}
        begin = memoria.get("BEGIN_init", {}) or {}
        api = str(cfg.get("api_base") or "https://api.desk.ms").rstrip("/")
        H = {"Authorization": cron.get("access_token", ""), "Content-Type": "application/json"}
        opid = str(begin.get("operador_cod") or "")
        od = requests.post(api + "/Operadores", headers=H, json={"Chave": opid}, timeout=30).json().get("TOperador", {}) or {}
        email = str(od.get("Email", "")).strip().lower()
        nome = (str(od.get("Nome", "")).strip() + " " + str(od.get("Sobrenome", "")).strip()).strip() or email
        out["nome"] = nome
        out["email"] = email
        out["op"] = opid
        perfis = set(["solicitante"])
        masters = [x.strip().lower() for x in str(cfg.get("nx_masters") or "").split(",") if x.strip()]
        if email in masters:
            perfis.add("master")
        try:
            r = requests.post(api + "/TablesMaestro21/lista", headers=H, json={"Pesquisa": "PERFIL:" + email, "Ativo": "1"}, timeout=40)
            linhas = [x for x in ((r.json() or {}).get("root") or []) if x.get("Campo27") == "PerfilAcesso" and str(x.get("Campo26", "")) == "PERFIL:" + email]
            linhas.sort(key=lambda x: (str(x.get("Campo29", "")), int(x.get("Chave") or 0)))
            if linhas:
                dd = json.loads(linhas[-1].get("Campo31") or "{}")
                if str(dd.get("ativo", "S")).upper() != "N":
                    perfis.update([p for p in (dd.get("perfis") or []) if p in ("master", "comprador", "gestor")])
                out["alias"] = str(dd.get("alias") or "").strip()
        except Exception:
            pass
        frames = json.loads(base64.b64decode(cfg.get("nx_frames_b64") or "e30=").decode())
        exige = {"alc": "comprador", "rfq": "comprador", "spend": "comprador", "apr": "gestor", "adm": "master", "cfg": "master", "torre": "master"}
        out["frames"] = dict((k, v) for k, v in frames.items() if exige.get(k) in perfis)
        out["perfis"] = sorted(perfis)
        sec = str(cfg.get("nx_secret") or "")
        if sec and email:
            part = base64.urlsafe_b64encode(json.dumps({"e": email, "n": nome, "x": int(time.time()) + 43200}, separators=(",", ":")).encode()).decode().rstrip("=")
            sig = base64.urlsafe_b64encode(hmac.new(sec.encode(), ("nx1." + part).encode(), hashlib.sha256).digest()).decode().rstrip("=")
            out["ctx"] = part + "." + sig
        out["ok"] = True
    except Exception as exc:
        out["erro"] = str(exc)[:120]
    return out
'''

def patch_miniapp(code):
    assert "build_nx" not in code
    tail = "response=build_miniapp_form(memoria)"
    assert code.rstrip().endswith(tail), code[-80:]
    body = code.rstrip()[: -len(tail)]
    return body + BUILD_NX.lstrip("\n") + "\nresponse=build_miniapp_form(memoria)\ntry:\n    import json as _nj, base64 as _nb\n    response[\"nx_b64\"]=_nb.b64encode(_nj.dumps(build_nx(memoria), ensure_ascii=False).encode(\"utf-8\")).decode()\nexcept Exception:\n    response[\"nx_b64\"]=\"\"\n"

PC_OLD_END = '  "validador_url": {{CST_VALIDADOR_URL}}\n}'
PC_NEW_END = '  "validador_url": {{CST_VALIDADOR_URL}},\n  "nx_secret": {{CST_NX_SECRET}},\n  "nx_masters": {{CST_NX_MASTERS}},\n  "nx_frames_b64": {{CST_NX_FRAMES_B64}}\n}'

def aplicar(fluxo, secret, masters, frames_b64, shell_html):
    by = {b["name"]: b for b in fluxo["config"]}
    pc = by["PARSE_Config"]
    assert pc["jsonata"].count(PC_OLD_END) == 1
    pc["jsonata"] = pc["jsonata"].replace(PC_OLD_END, PC_NEW_END)
    pc["response_model"].update({"nx_secret": "", "nx_masters": "", "nx_frames_b64": ""})
    ma = by["PARSE_MiniApp"]
    ma["jsonata"] = patch_miniapp(ma["jsonata"])
    ma["response_model"] = {"form_base64": "", "nx_b64": ""}
    by["PARSE_External_MiniApp"]["jsonata"] = shell_html
    keys = {c["key"]: c for c in fluxo["constants"]}
    for k, v in (("CST_NX_SECRET", secret), ("CST_NX_MASTERS", masters), ("CST_NX_FRAMES_B64", frames_b64)):
        if k in keys:
            keys[k]["value"] = v
        else:
            fluxo["constants"].append({"key": k, "value": v})
    return fluxo
