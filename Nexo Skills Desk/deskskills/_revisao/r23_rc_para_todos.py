# -*- coding: utf-8 -*-
"""R23: todo operador que entra no Nexo pode abrir RC.
Antes: o formulario (8238 PARSE_MiniApp/build_miniapp_form) exigia um Solicitante do Desk com o mesmo e-mail do operador;
sem ele mostrava "Nao existe um solicitante ativo..." (caso do iagenticshmg). Com 2+ solicitantes iguais tambem bloqueava.
Agora: se nao existir, o Nexo CRIA o solicitante automaticamente (cliente da empresa: o mais comum entre os solicitantes
do mesmo dominio de e-mail, senao entre todos; departamento/local copiados de um colega do mesmo cliente); se houver
varios, usa o mais antigo. So muda o bloco PARSE_MiniApp.
Uso: python r23_rc_para_todos.py hmg|iagentics [--apply]"""
import sys, json, re
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\_revisao")
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\maestro-desk-manager\packaging")
import dm_deploy as dd

AMB = sys.argv[1]; APPLY = "--apply" in sys.argv
ANC_TRY = "    try:\n        opid=begin.get(\"operador_cod\")"
ANC_ERR = "        if len(matches)!=1: return error(\"N\u00e3o existe um solicitante ativo com o mesmo e-mail do operador (\"+email+\"). Cadastre ou vincule o solicitante para usar este formul\u00e1rio.\")\n"
HELPER = '''    def auto_solicitante(od, email):
        # R23: todo operador do Nexo pode abrir RC -> cria o Solicitante do Desk quando nao existe
        if not email or "@" not in email: return []
        todos=[x for x in req("/Usuarios/lista",{"Pesquisa":"","Ativo":"S","Colunas":{"Chave":"on","CodigoCliente":"on","Cliente":"on","Email":"on"},"Ordem":[]}).get("root",[]) if str(x.get("CodigoCliente") or "")]
        dom="@"+email.split("@")[-1]
        base=[x for x in todos if str(x.get("Email","")).strip().lower().endswith(dom)] or todos
        cont={}
        for x in base: cont[str(x.get("CodigoCliente"))]=cont.get(str(x.get("CodigoCliente")),0)+1
        if not cont: return []
        cid=max(sorted(cont), key=lambda k: cont[k])
        dep=""; loc=""
        try:
            par=[x for x in base if str(x.get("CodigoCliente"))==cid][0]; pd=req("/Usuarios",{"Chave":str(par.get("Chave"))}); pu=pd.get("TUsuario") or pd.get("TCliente") or {}
            dep=str(((pu.get("Departamento") or [{}])[0]).get("sequence") or ""); loc=str(((pu.get("Local") or [{}])[0]).get("sequence") or "")
        except Exception: pass
        senha=uuid.uuid4().hex[:14]+"Nx#7"
        tu={"Chave":"","CodCliente":cid,"Email":email,"Senha":senha,"ConfirmaSenha":senha,"Nome":str(od.get("Nome") or email.split("@")[0]).strip(),"Sobrenome":str(od.get("Sobrenome") or "").strip(),"Idioma":"pt_br"}
        if dep: tu["CodDepartamento"]=dep
        if loc: tu["CodLocal"]=loc
        try: requests.put(api+"/Usuarios",headers={"Authorization":token,"Content-Type":"application/json"},json={"TUsuario":tu},timeout=45)
        except Exception: pass
        for _t in range(3):
            ud2=req("/Usuarios/lista",{"Pesquisa":email,"Ativo":"S","Colunas":{"Chave":"on","CodigoCliente":"on","Cliente":"on","Email":"on","Nome":"on","Sobrenome":"on"},"Ordem":[]})
            m2=[x for x in ud2.get("root",[]) if str(x.get("Email","")).strip().lower()==email]
            if m2: return m2
            time.sleep(1.5)
        return []
'''
NOVO_ERR = '''        if not matches: matches=auto_solicitante(od, email)
        if not matches: return error("N\u00e3o foi poss\u00edvel liberar automaticamente o seu acesso \u00e0 Abertura de RC ("+(email or "operador sem e-mail")+"). Pe\u00e7a ao administrador para cadastrar um solicitante com este e-mail.")
        matches.sort(key=lambda x: int(x.get("Chave") or 0))
'''

def patch(src):
    assert src.count(ANC_TRY) == 1, "ancora do try nao encontrada"
    assert src.count(ANC_ERR) == 1, "ancora da mensagem de erro nao encontrada"
    assert "auto_solicitante" not in src, "ja aplicado"
    out = src.replace(ANC_TRY, HELPER + ANC_TRY).replace(ANC_ERR, NOVO_ERR)
    compile(out.split("\n", 1)[1], "PARSE_MiniApp", "exec")
    assert "{{" not in out.replace(src, "")
    out.encode("cp1252")
    return out

if AMB == "iagentics":
    d, f, tok = dd.pull("8238"); chave = "8238"
    put = lambda fl: dd.put(chave, fl, tok); repull = lambda: dd.pull(chave, tok)[:2]; bk = lambda: dd.backup(chave, d, "R23-RC-TODOS")
else:
    from r23_env import Amb
    A = Amb(AMB); A.login()
    chave = [m["Chave"] for m in A.lista("/Maestro") if m.get("Nome") == "NEXO"][0]
    d, f = A.pull(chave)
    put = lambda fl: A.put_fluxo(chave, fl); repull = lambda: A.pull(chave); bk = lambda: A.backup(chave, d, "R23-RC-TODOS")
orig = json.loads(json.dumps(f))
b = dd.bloco(f, "PARSE_MiniApp"); antes = b["jsonata"]; b["jsonata"] = patch(antes)
mud = [x["name"] for x in f["config"] if x != next(o for o in orig["config"] if o["name"] == x["name"])]
assert mud == ["PARSE_MiniApp"], mud
print("[%s NEXO %s] PARSE_MiniApp %d -> %d bytes, compila, so este bloco muda" % (AMB, chave, len(antes), len(b["jsonata"])))
if not APPLY:
    print("dry-run"); sys.exit(0)
print("backup:", bk())
put(f)
d2, f2 = repull()
assert dd.bloco(f2, "PARSE_MiniApp")["jsonata"] == b["jsonata"], "conferencia pos-PUT falhou"
print("publicado e conferido; token do Maestro:", d2["TMaestro"]["Token"].split("token=")[1].split(".")[0] + ".***")
