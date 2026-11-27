# -*- coding: utf-8 -*-
"""S2 Suporte do Nexo: deploy por ambiente (dry-run por padrao; --apply grava). Backup antes de cada PUT e conferencia depois.
Partes (ordem):
  infra    (so no ambiente do Manager) Table Nexo_Manager_Suporte + 5 auto-categorias "Nexo - Suporte - X" (grupo Suporte - Sistemas)
  sup      (so no ambiente do Manager) Maestro "Nexo Manager - Suporte" (backend dos tickets)
  agente   Agente de Gestao v1.3 (diagnostico, codigo do bloco mascarado, ponte do botao Suporte)
  corretor "Nexo - Agente de Correcao" (unico ponto de escrita do Auto Fix) + registro no suporte
  casca    botao Suporte ao lado da logo no NEXO
  manager  (so no ambiente do Manager) aba Tickets no Nexo Manager
Uso: python s2_deploy.py iagentics|hmg [--apply] [--so infra,sup,agente,corretor,casca,manager]"""
import os, sys, re, json, time, secrets, hmac, hashlib, base64, urllib.parse
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, AQUI)
import requests
import s2_build as sb
import r28_deploy as r28
from r28_env import amb as conectar
INV = os.path.join(AQUI, "r20_inv")
MGR_PREFIXO = "iagentics"


def H(A):
    return {"Authorization": A.tok, "Content-Type": "application/json"}


def assinar(seg, acao, params):
    ts = str(int(time.time()))
    base = "%s|%s|%s" % (acao, ts, json.dumps(params, sort_keys=True, separators=(",", ":"), ensure_ascii=False))
    return {"acao": acao, "ts": ts, "params": params, "sig": hmac.new(seg.encode(), base.encode("utf-8"), hashlib.sha256).hexdigest()}


def res(j):
    return j.get("resultado", j) if isinstance(j, dict) else j


def ticket_mgr(op="4"):
    st = json.load(open(os.path.join(INV, "migrador_deploy.json"), encoding="utf-8"))
    m = "%s|%d" % (op, int(time.time()) + 3600)
    return m + "|" + hmac.new(st["segredo"].encode(), m.encode(), hashlib.sha256).hexdigest()


def criar_maestro(A, nome, desc):
    ex = [m for m in A.lista("/Maestro") if m.get("Nome") == nome]
    if ex:
        return str(ex[0]["Chave"]), False
    dados = {"TMaestro": {"Chave": "", "UrlIcone": "", "Fluxo": "", "Modal": "S", "ChaveBackup": "", "Nome": nome, "Descricao": desc, "PermPerf": [""]}, "TMaestroConstante": []}
    c, resp = A.raw("PUT", "/Maestro", "Dados=" + urllib.parse.quote(json.dumps(dados, ensure_ascii=False)) + "&Menu=Maestro&App=Panel")
    return re.search(r"(\d+)\s*$", resp.strip()).group(1), True


def fluxo_simples(nome_bloco, code):
    return {"config": [{"name": "BEGIN_init", "response_model": []},
                       {"name": "PARSE_Authorization", "jsonata": "{\n  \"Authorization\":" + "{" * 2 + "CRON_comprai_auth.access_token" + "}" * 2 + "\n}", "response_model": {"Authorization": ""}},
                       {"name": nome_bloco, "jsonata": code, "response_model": {}}],
            "tree": "BEGIN_init;BEGIN_init.PARSE_Authorization;BEGIN_init.PARSE_Authorization.%s;" % nome_bloco, "constants": [], "cron": ["CRON_comprai_auth"]}


def publicar_simples(A, chave, nome, nome_bloco, code, tag, apply):
    d, f = A.pull(chave); assert d["TMaestro"]["Nome"] == nome, "chave %s nao e '%s'" % (chave, nome)
    fl = fluxo_simples(nome_bloco, code)
    atual = r28.dd.bloco(f, nome_bloco)["jsonata"] if any(x.get("name") == nome_bloco for x in f.get("config") or []) else None
    if atual == code and f.get("tree") == fl["tree"]:
        print("   [%s %s] ja publicado e identico" % (nome, chave)); return d, False
    print("   [%s %s] %s: %s -> %d bytes" % (nome, chave, nome_bloco, len(atual) if atual else "novo", len(code)))
    if not apply:
        return d, False
    if f.get("config"):
        print("   backup:", A.backup(chave, d, tag))
    A.put_fluxo(chave, fl)
    d2, f2 = A.pull(chave)
    assert [x.get("jsonata") for x in f2["config"]] == [x.get("jsonata") for x in fl["config"]] and f2.get("tree") == fl["tree"] and f2.get("cron") == ["CRON_comprai_auth"], "conferencia falhou"
    return d2, True


# ------------------------------------------------------------------ infra
def parte_infra(A, st, apply):
    if A.prefixo != MGR_PREFIXO:
        print("[infra] so no ambiente do Manager"); return
    tb = [t for t in A.lista("/TablesCMaestro", "Titulo") if t.get("Titulo") == "Nexo_Manager_Suporte"]
    print("[infra] Table Nexo_Manager_Suporte:", tb[0]["Chave"] if tb else "a criar")
    r = requests.post("https://api.desk.ms/AutoCategorias/lista", headers=H(A), json={"Pesquisa": "Nexo - Suporte", "Ativo": "S", "Ordem": []}, timeout=60).json()
    ex = dict((str(x.get("Assunto")), str(x.get("Chave"))) for x in (r.get("root") or []) if isinstance(x, dict))
    print("[infra] auto-categorias existentes:", ex)
    if not apply:
        return
    if not tb:
        pf = A.post("/PerfilOperador/lista", {"Pesquisa": "", "Ativo": "1", "Ordem": [], "Ajax": "true"}, Menu="Maestro", Modal="Maestro", App="Panel")
        perfis = dict((str(x.get("text") or "").strip().lower(), str(x.get("id"))) for x in pf.get("root") or [])
        adm = perfis.get("administradores") or perfis.get("administrador") or "4"
        cols = [{"name": "", "type": "text", "label": l, "description": d, "grid": "S", "import": "N", "export": "N", "required": "N", "Ex": "0"}
                for l, d in (("tipo", "T ticket | C config | F agente de correcao"), ("chave", "codigo do chamado ou nome da config"), ("prefixo", "ambiente do cliente"),
                             ("etapa", "etapa do pipeline"), ("dados", "json comprimido (nao editar)"))]
        cab = {"Chave": "", "Titulo": "Nexo_Manager_Suporte", "App": "Panel", "Anexo": "N", "AISearch": "0", "AIRetorno": "0", "DispBIs": "0", "Kanban": "", "CamposExtras": ""}
        perms = [{"CodPerfil": adm, "criar": "S", "editar": "S", "excluir": "S", "exportar": "N", "tipoview": "0", "operador": "", "Ex": "0"}]
        c, resp = A.raw("PUT", "/TablesCMaestro", {"Dados": json.dumps({"TTableCMaestro": cab, "TPerms": perms, "TColunas": cols}, ensure_ascii=False), "Menu": "TablesCMaestro", "App": "Panel"})
        print("[infra] criacao da Table:", c, resp[:60])
        tb = [t for t in A.lista("/TablesCMaestro", "Titulo") if t.get("Titulo") == "Nexo_Manager_Suporte"]
    st["sup_tid"] = int(str(tb[0]["Chave"]))
    lida = A.um("/TablesCMaestro", "%06d" % st["sup_tid"])
    assert [x.get("name") for x in lida.get("TColunas") or []] == ["Campo26", "Campo27", "Campo28", "Campo29", "Campo30"], "colunas fora do esperado"
    t2 = requests.post("https://api.desk.ms/TablesMaestro%d/lista" % st["sup_tid"], headers=H(A), json={"Pesquisa": "", "Ativo": "1"}, timeout=40).json()
    assert not (isinstance(t2, dict) and t2.get("erro")), "Table sem leitura: %r" % t2
    ac = {}
    for tipo, assunto, toc in sb.TIPOS:
        assunto = assunto.replace("Duvida", "D\u00favida").replace("Configuracao", "Configura\u00e7\u00e3o")
        if assunto not in ex:
            r = requests.put("https://api.desk.ms/AutoCategorias", headers=H(A), json={"TAutoCategoria": {"Chave": "", "Assunto": assunto, "CodGrupo": "000006", "TipoOcorrencia": toc,
                                                                                                          "Impacto": "000002", "Urgencia": "000002"}}, timeout=60)
            print("[infra] auto-categoria '%s':" % assunto, r.status_code, r.text[:60])
            r = requests.post("https://api.desk.ms/AutoCategorias/lista", headers=H(A), json={"Pesquisa": assunto, "Ativo": "S", "Ordem": []}, timeout=60).json()
            ex.update(dict((str(x.get("Assunto")), str(x.get("Chave"))) for x in (r.get("root") or []) if isinstance(x, dict)))
        assert assunto in ex, "auto-categoria nao criada: " + assunto
        ac[tipo] = ex[assunto]
    st["autocats"] = ac
    sb.salvar_estado(st)
    print("[infra] Table %d e auto-categorias %s" % (st["sup_tid"], ac))


# ------------------------------------------------------------------ sup
def parte_sup(A, st, apply):
    if A.prefixo != MGR_PREFIXO:
        print("[sup] so no ambiente do Manager"); return
    assert st.get("sup_tid") and st.get("autocats"), "rode antes a parte infra"
    mg = json.load(open(os.path.join(INV, "migrador_deploy.json"), encoding="utf-8"))
    if not apply and not st.get("sup_chave"):
        code = sb.suporte(mg["segredo"], mg["operadores"], mg["mgr_tid"], st["sup_tid"], "https://exemplo", st["autocats"])
        print("[sup] Maestro a criar; backend %d bytes" % len(code)); return
    if not st.get("sup_chave"):
        st["sup_chave"], novo = criar_maestro(A, sb.NOME_SUP, "Nexo Manager: backend dos tickets de suporte (chamados nativos, diagnostico e Auto Fix com aprovacao).")
        sb.salvar_estado(st)
    d, f = A.pull(st["sup_chave"]); url = d["TMaestro"]["Token"]
    code = sb.suporte(mg["segredo"], mg["operadores"], mg["mgr_tid"], st["sup_tid"], url, st["autocats"])
    d2, mudou = publicar_simples(A, st["sup_chave"], sb.NOME_SUP, "PARSE_Suporte", code, "S2-SUP", apply)
    if not apply:
        return
    st["sup_url"] = url; sb.salvar_estado(st)
    r = res(requests.post(url, json={"acao": "tk_lista"}, timeout=90).json())
    assert r.get("ok") == "N" and "negado" in str(r.get("erro")).lower(), "sem ticket deveria negar: %r" % r
    r = res(requests.post(url, json={"cli": "abrir", "origem": "iagentics", "ts": str(int(time.time())), "params": {"email": "x@y.z"}, "sig": "0" * 64}, timeout=90).json())
    assert r.get("ok") == "N" and "Assinatura" in str(r.get("erro")), "assinatura falsa deveria negar: %r" % r
    r = res(requests.post(url, json={"acao": "tk_lista", "ticket": ticket_mgr()}, timeout=120).json())
    assert r.get("ok") == "S", "tk_lista com ticket falhou: %r" % r
    print("[sup] %s publicado; sem ticket/assinatura falsa = negado; tk_lista OK (%d ticket(s), %d operador(es))" % (st["sup_chave"], len(r.get("tickets") or []), len(r.get("operadores") or [])))


# ------------------------------------------------------------------ agente
def parte_agente(A, st, apply):
    ag = json.load(open(os.path.join(INV, "agentes.json"), encoding="utf-8"))[A.prefixo]
    assert st.get("sup_url"), "publique antes o sup (iagentics)"
    nexo = [str(m["Chave"]) for m in A.lista("/Maestro") if m.get("Nome") == "NEXO"]
    assert len(nexo) == 1, "NEXO nao encontrado"
    st.setdefault("nexo", {})[A.prefixo] = nexo[0]; sb.salvar_estado(st)
    code = sb.agente(A.prefixo, ag["segredo"], st["sup_url"], nexo[0])
    d, f = A.pull(ag["chave"]); orig = json.loads(json.dumps(f))
    b = r28.dd.bloco(f, "PARSE_Agente")
    if b["jsonata"] == code:
        print("[agente %s] ja publicado e identico" % ag["chave"])
    else:
        print("[agente %s] PARSE_Agente %d -> %d bytes (v1.3)" % (ag["chave"], len(b["jsonata"]), len(code)))
        b["jsonata"] = code; r28.so_mudou(orig, f, ["PARSE_Agente"])
        if not apply:
            return
        def conf(f2):
            assert r28.dd.bloco(f2, "PARSE_Agente")["jsonata"] == code; r28.so_mudou(orig, f2, ["PARSE_Agente"])
        r28.publicar(A, ag["chave"], d, f, "S2-AGENTE", conf)
    if not apply:
        return
    ch = lambda acao, p, seg=None: res(requests.post(ag["url"], json=assinar(seg or ag["segredo"], acao, p), timeout=240).json())
    r = ch("info", {}); assert r.get("ok") == "S" and r.get("versao_agente") == "1.3", r
    cb = ch("codigo_bloco", {"chave": nexo[0], "bloco": "PARSE_Config"})
    assert cb.get("ok") == "S" and cb.get("sha") and "CST_NX_SECRET" in base64.b64decode(cb.get("codigo_b64", "")).decode("utf-8"), cb
    cb2 = ch("codigo_bloco", {"chave": ag["chave"], "bloco": "PARSE_Agente"}); assert cb2.get("ok") == "N", "agente deveria ser protegido: %r" % cb2
    assert ch("codigo_bloco", {"chave": nexo[0], "bloco": "PARSE_Config"}, "e" * 64).get("ok") == "N"
    r = res(requests.post(ag["url"], json={"sup": "meus", "ctx": "abc.def"}, timeout=90).json())
    assert r.get("ok") == "N" and "Sessao" in str(r.get("erro")), "ctx falso deveria negar: %r" % r
    print("[agente %s] v1.3 publicado; info OK; codigo_bloco OK (Maestro do agente protegido); assinatura errada e sessao falsa = negadas" % ag["chave"])


# ------------------------------------------------------------------ corretor
def parte_corretor(A, st, apply):
    co = st.setdefault("corretores", {}).get(A.prefixo) or {}
    co.setdefault("segredo", secrets.token_hex(32))
    code = sb.corretor(A.prefixo, co["segredo"])
    if not apply and not co.get("chave"):
        print("[corretor] Maestro a criar; %d bytes" % len(code)); return
    if not co.get("chave"):
        co["chave"], _ = criar_maestro(A, sb.NOME_COR, "Suporte do Nexo: aplica/desfaz correcoes aprovadas no Nexo Manager (Auto Fix). Desative para bloquear a escrita.")
    st["corretores"][A.prefixo] = co; sb.salvar_estado(st)
    d, mudou = publicar_simples(A, co["chave"], sb.NOME_COR, "PARSE_Corretor", code, "S2-CORRETOR", apply)
    if not apply:
        return
    co["url"] = d["TMaestro"]["Token"]; st["corretores"][A.prefixo] = co; sb.salvar_estado(st)
    r = res(requests.post(co["url"], json=assinar(co["segredo"], "info", {}), timeout=90).json()); assert r.get("ok") == "S" and r.get("prefixo") == A.prefixo, r
    r = res(requests.post(co["url"], json=assinar("x" * 64, "info", {}), timeout=90).json()); assert r.get("ok") == "N", r
    r = res(requests.post(co["url"], json=assinar(co["segredo"], "fix_aplicar", {"chave": co["chave"], "bloco": "PARSE_Corretor", "sha_base": "0", "edits": [{"buscar": "a", "trocar": "b"}]}), timeout=90).json())
    assert r.get("ok") == "N" and "protegido" in str(r.get("erro")), "corretor deveria se proteger: %r" % r
    # registro no suporte (Table do Manager no iagentics): linha F
    M = A if A.prefixo == MGR_PREFIXO else conectar("iagentics")
    tid = st["sup_tid"]
    rows = requests.post("https://api.desk.ms/TablesMaestro%d/lista" % tid, headers=H(M), json={"Pesquisa": "", "Ativo": "1"}, timeout=40).json().get("root") or []
    ex = [x for x in rows if str(x.get("Campo26")) == "F" and str(x.get("Campo27")) == A.prefixo]
    reg = {"Chave": str(ex[0]["Chave"]) if ex else "", "Campo26": "F", "Campo27": A.prefixo, "Campo28": A.prefixo, "Campo29": "", "Campo30": sb.z_enc({"url": co["url"], "segredo": co["segredo"], "chave": co["chave"]})}
    r = requests.put("https://api.desk.ms/TablesMaestro%d" % tid, headers=H(M), json={"TTableMaestro": reg}, timeout=40)
    assert r.status_code == 200 and "erro" not in r.text[:40].lower(), r.text[:100]
    print("[corretor %s] publicado; info OK; assinatura errada = negada; nao altera Maestros protegidos; registrado no suporte" % co["chave"])


# ------------------------------------------------------------------ casca
def parte_casca(A, st, apply):
    ag = json.load(open(os.path.join(INV, "agentes.json"), encoding="utf-8"))[A.prefixo]
    ch = [str(m["Chave"]) for m in A.lista("/Maestro") if m.get("Nome") == "NEXO"][0]
    d, f = A.pull(ch); orig = json.loads(json.dumps(f))
    b = r28.dd.bloco(f, "PARSE_External_MiniApp"); antes = b["jsonata"]
    if sb.TAG_CASCA in antes:
        base = sb.sem_suporte(antes)
        import glob
        bks = sorted(glob.glob(os.path.join(AQUI, "backups", "S2-CASCA-%s-%s-*" % (A.prefixo, ch))))
        pre = [r28.dd.bloco(json.loads(json.load(open(os.path.join(bks[0], "maestro-%s-pre.json" % ch), encoding="utf-8"))["TMaestro"]["Fluxo"]), "PARSE_External_MiniApp")["jsonata"]] if bks else [None]
        assert base == pre[0], "casca no ar difere da original + suporte (alguem alterou?); atualizacao recusada"
        novo = sb.casca(base, ag["url"])
        if novo == antes:
            print("[casca %s] suporte ja atualizado" % ch); return
        antes = base
    b["jsonata"] = sb.casca(antes, ag["url"])
    r28.dd.node_check(b["jsonata"].replace("{{PARSE_MiniApp.nx_b64}}", "x").replace("{{PARSE_MiniApp.form_base64}}", "x"), "s2casca")
    r28.so_mudou(orig, f, ["PARSE_External_MiniApp"])
    print("[casca %s] PARSE_External_MiniApp %d -> %d bytes; node --check OK; botao Suporte -> agente %s" % (ch, len(antes), len(b["jsonata"]), ag["chave"]))
    if not apply:
        return
    def conf(f2):
        assert r28.dd.bloco(f2, "PARSE_External_MiniApp")["jsonata"] == b["jsonata"]; r28.so_mudou(orig, f2, ["PARSE_External_MiniApp"])
    r28.publicar(A, ch, d, f, "S2-CASCA", conf)
    print("[casca %s] publicado e conferido" % ch)


# ------------------------------------------------------------------ manager
def parte_manager(A, st, apply):
    mg = json.load(open(os.path.join(INV, "migrador_deploy.json"), encoding="utf-8"))
    if A.prefixo != MGR_PREFIXO:
        print("[manager] fica no iagentics"); return
    assert st.get("sup_url"), "publique antes o sup"
    ch = mg["chave"]; d, f = A.pull(ch); orig = json.loads(json.dumps(f))
    pref_vivo = re.search(r'PREFIXO_ATUAL = "([^"]+)"', r28.dd.bloco(f, "PARSE_Router")["jsonata"]).group(1)
    b2, tpl, p2 = r28.montar_manager(mg, d["TMaestro"]["Token"], pref_vivo)
    assert st["sup_url"] in p2 and 'id="aba_tkt"' in p2, "pagina sem o suporte"
    novos = {"PARSE_Router": b2, "PARSE_Page_Html": p2, "PARSE_Page_Embed": r28.bloco_embed(tpl, mg["segredo"], mg["operadores"])}
    mud = [k for k, v in novos.items() if r28.dd.bloco(orig, k)["jsonata"] != v]
    for k, v in novos.items():
        r28.dd.bloco(f, k)["jsonata"] = v
    r28.so_mudou(orig, f, mud)
    fb = len(base64.b64encode(urllib.parse.quote(json.dumps(f, ensure_ascii=False), safe="").encode()))
    print("[manager %s] blocos alterados: %s | pagina %d bytes | fluxo b64 %d bytes" % (ch, mud, len(p2), fb))
    if not apply or not mud:
        return
    def conf(f2):
        for k, v in novos.items():
            assert r28.dd.bloco(f2, k)["jsonata"] == v, "conferencia: " + k
        r28.so_mudou(orig, f2, mud)
    r28.publicar(A, ch, d, f, "S2-MANAGER", conf)
    tk = ticket_mgr(mg["operadores"].split(",")[0])
    j = json.loads(requests.post(d["TMaestro"]["Token"], json={"prefixo": "iagentics", "operador_cod": "4", "perfil_cod": "4", "grupo_cod": "6", "idioma": "pt_br", "modo_escuro": "0"}, timeout=120).text)
    h = base64.b64decode(j["base64"]).decode("utf-8")
    assert 'id="aba_tkt"' in h and re.search(r'var TICKET="4\|', h), "Painel sem a aba Tickets ou sem ticket"
    print("[manager %s] publicado; Painel recebe a pagina com a aba Tickets e ticket do operador" % ch)


if __name__ == "__main__":
    AMB = sys.argv[1]; APPLY = "--apply" in sys.argv
    SO = sys.argv[sys.argv.index("--so") + 1].split(",") if "--so" in sys.argv else ["infra", "sup", "agente", "corretor", "casca", "manager"]
    A = conectar(AMB); st = sb.estado()
    print("[%s] partes: %s | %s" % (A.prefixo, SO, "APLICAR" if APPLY else "dry-run"))
    for p in ("infra", "sup", "agente", "corretor", "casca", "manager"):
        if p in SO:
            {"infra": parte_infra, "sup": parte_sup, "agente": parte_agente, "corretor": parte_corretor, "casca": parte_casca, "manager": parte_manager}[p](A, st, APPLY)
            st = sb.estado() or st
    print("APLICADO" if APPLY else "DRY-RUN ok: nada gravado (use --apply)")
