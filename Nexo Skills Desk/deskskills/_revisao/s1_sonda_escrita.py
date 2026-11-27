# -*- coding: utf-8 -*-
"""S1b: sonda de ESCRITA minima: abre 1 chamado [TESTE SUPORTE] (sem e-mail), interage, le historico, cancela."""
import sys, json, time, requests
sys.path.insert(0, r"C:\Users\Bueno\Documents\deskskills\_revisao")
from r23_env import Amb
A = Amb("iagentics"); tk = A.login()
H = {"Authorization": tk, "Content-Type": "application/json"}
def api(m, c, corpo):
    r = requests.request(m, "https://api.desk.ms" + c, headers=H, json=corpo, timeout=60)
    try:
        return r.status_code, r.json()
    except Exception:
        return r.status_code, r.text[:300]
c, u = api("POST", "/Usuarios/lista", {"Pesquisa": "ronaldo.bueno@iagentics.com.br", "Ativo": "S", "Colunas": {"Chave": "on", "Email": "on", "CodigoCliente": "on", "Cliente": "on"}, "Ordem": []})
print("usuario:", [(x.get("Chave"), x.get("Cliente"), x.get("CodigoCliente")) for x in (u.get("root") or [])])
uid = str(u["root"][0]["Chave"])
corpo = {"TChamado": {"Chave": "", "Solicitante": uid, "AutoCategoria": "7898", "Assunto": "[TESTE SUPORTE] sonda da API", "Solicitacao": "000071", "TipoOcorrencia": "000001",
                      "Impacto": "000002", "Urgencia": "000002", "Descricao": "Chamado de teste da integracao de suporte do Nexo. Pode ignorar.",
                      "TransfCodGrupo": "000006", "ObservacaoInterna": "obs interna na abertura", "EnviaEmail": "N"},
         "TOperadoresObservadores": [{"CodOperador": "4", "Compartilhar": "S"}]}
if len(sys.argv) > 1:
    ch = sys.argv[1]
else:
    c, k = api("PUT", "/ChamadosSuporte", corpo); print("abrir:", c, k)
    ch = str(k[0] if isinstance(k, list) else (k.get("Chave") if isinstance(k, dict) else k)).strip().strip('"')
c, d = api("POST", "/ChamadosSuporte", {"Chave": ch, "CamposExtras": "false", "Observadores": "true", "Traducao": "false", "ICs": "false", "AssuntoEmail": "false"})
print("raw dados:", str(d)[:1500])
t = d.get("TChamado", {}) if isinstance(d, dict) else {}
if isinstance(t, list): t = t[0] if t else {}
ch = str(t.get("Chave") or ch)
print("dados:", {x: t.get(x) for x in ("Chave", "CodChamado", "Assunto", "NomeStatus", "CodGrupo", "CodOperador", "CodPrioridadeAtual", "ExpiraEm", "Sla1Expirado", "ObservacaoInterna")}, "obs:", [(o.get("CodOperador"), o.get("Compartilhar")) for o in (d.get("TOperadoresObservadores") or []) if isinstance(o, dict)])
agora = time.strftime("%d-%m-%Y"); hi = time.strftime("%H:%M"); hf = time.strftime("%H:%M")
for cod in ("000006", "367"):
    c, i = api("PUT", "/ChamadosSuporte/interagir", {"Chave": ch, "TChamado": {"CodFormaAtendimento": "000009", "CodStatus": cod, "Descricao": "Teste de interacao (status %s)" % cod,
               "EnviarEmail": "N", "EnvBase": "N", "DataInteracao": agora, "HoraInicial": hi, "HoraFinal": hf, "ObservacaoInterna": "nota interna %s" % cod, "PrimeiroAtendimento": "N", "SegundoAtendimento": "N"}})
    print("interagir", cod, c, i)
c, i = api("PUT", "/ChamadosSuporte/interagir", {"Chave": ch, "TChamado": {"CodFormaAtendimento": "000009", "CodStatus": "000006", "TransferirOperador": "4", "Descricao": "Transferido", "EnviarEmail": "N", "DataInteracao": agora, "HoraInicial": hi, "HoraFinal": hf}})
print("transferir op 4:", c, i)
c, hst = api("POST", "/ChamadoHistoricos/lista", {"Chave": ch, "Solicitante": "N"})
print("historico:", c, json.dumps([{k2: x.get(k2) for k2 in ("Chave", "Descricao", "ObservacaoInterna", "Status", "Aberto", "DataCriacao", "HoraCriacao", "Operador", "Solicitante")} for x in (hst.get("root") or [])], ensure_ascii=False)[:2500] if isinstance(hst, dict) else hst)
c, hs = api("POST", "/ChamadoHistoricos/lista", {"Chave": ch, "Solicitante": "S"})
print("historico visao solicitante:", [(x.get("Descricao"), x.get("ObservacaoInterna", "<sem>")) for x in (hs.get("root") or [])] if isinstance(hs, dict) else hs)
c, cm = api("PUT", "/ChamadosSuporte/comentar", {"TComentario": {"Chave": ch, "Operadores": "4", "Descricao": "comentario interno de teste"}}); print("comentar:", c, cm)
c, l = api("POST", "/ChamadosSuporte/lista", {"Pesquisa": "TESTE SUPORTE", "Ativo": "Todos", "StatusSLA": "N", "Colunas": {"Chave": "on", "CodChamado": "on", "NomeStatus": "on", "Assunto": "on", "NomeOperador": "on", "NomeGrupo": "on", "NomePrioridade": "on", "DataCriacao": "on", "HoraCriacao": "on", "DataAlteracao": "on", "SolicitanteEmail": "on", "CodOperador": "on"}, "Ordem": [{"Coluna": "Chave", "Direcao": "false"}]})
print("lista:", c, (l.get("root") or [None])[0] if isinstance(l, dict) else l)
for cod in ("000003",):
    c, i = api("PUT", "/ChamadosSuporte/interagir", {"Chave": ch, "TChamado": {"CodFormaAtendimento": "000009", "CodStatus": cod, "Descricao": "Cancelado (teste)", "EnviarEmail": "N", "DataInteracao": agora, "HoraInicial": hi, "HoraFinal": hf, "CodCausa": "000052"}})
    print("cancelar", cod, c, i)
c, d = api("POST", "/ChamadosSuporte", {"Chave": ch, "CamposExtras": "false", "Observadores": "false", "Traducao": "false", "ICs": "false", "AssuntoEmail": "false"})
print("final:", (d.get("TChamado") or {}).get("NomeStatus"), (d.get("TChamado") or {}).get("CodChamado"))
