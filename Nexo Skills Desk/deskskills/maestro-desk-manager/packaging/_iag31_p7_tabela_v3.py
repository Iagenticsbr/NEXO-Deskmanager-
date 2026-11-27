"""IAG-31 - segunda tentativa: criar tabela nova de alcada SEM clonar
descriptions longas da tabela original (que pode ter caracteres/tamanho
que a plataforma rejeita silenciosamente na indexacao). So labels curtos.
"""
import json, urllib.parse, time
from _dm_conn import login, HOST_API, _req
import requests

t = login()

labels = [
    "AlcadaCategoriaAtivo", "AlcadaCategoriaRegras", "AlcadaEquipeAtivo", "AlcadaEquipeRegras",
    "AutoAprovacaoAtivo", "AutoAprovacaoValorLimite", "AutoAprovacaoCategorias", "ResponsaveisAprovacao",
    "EscalonamentoValorAtivo", "EscalonamentoValorMinimo", "EscalonamentoValorMaximo",
    "NotificacaoEmailAtivo", "SmtpHost", "SmtpPorta", "SmtpSeguranca", "SmtpUsuario", "SmtpSenha",
    "SmtpRemetente", "NotificarRCCancelada", "NotificarRCDevolvida", "AutoAprovacaoValorLimiteR",
    "EscalonamentoValorMinimoR", "EscalonamentoValorMaximoR", "DuplicidadeRCAtivo",
    "DuplicidadeRCJanela", "SLAAprovacaoAtivo", "SLAAprovacaoDiasLimite", "DelegacaoAtivo",
    "DelegacaoRegras", "SLAAprovacaoEmail", "SlackWebhookUrl", "SlackEventosAtivos",
    "TeamsWebhookUrl", "TeamsEventosAtivos", "GestorRequisitanteAtivo", "MapaSolicitanteGestor",
    "AprovadorIndicadoObrigatorioAtivo",
]
novas_colunas = [{"name": "", "type": "text", "label": lb, "description": "", "grid": "N",
    "import": "S", "export": "S", "required": "N", "Ex": "0"} for lb in labels]
print("Total colunas:", len(novas_colunas))

dados = {
    "TTableCMaestro": {"Chave": "", "Titulo": "Nexo_Alcada_Config_v3", "App": "Panel",
        "Anexo": "N", "AISearch": "0", "AIRetorno": "0", "DispBIs": "0", "Kanban": "", "CamposExtras": ""},
    "TPerms": [{"CodPerfil": "4", "criar": "S", "editar": "S", "excluir": "S", "exportar": "S", "tipoview": "0", "operador": "", "Ex": "0"}],
    "TColunas": novas_colunas,
}
body = "Dados=" + urllib.parse.quote(json.dumps(dados, ensure_ascii=False)) + "&Menu=TablesCMaestro&App=Panel"
out = _req(HOST_API + "/TablesCMaestro", data=body,
    headers={"Authorization": t, "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8"}, method="PUT")
print("Criada:", out)
chave = out.strip().strip('"')

H = {"Authorization": t, "Content-Type": "application/json"}
tid_r = requests.post(HOST_API + "/TablesCMaestro", headers=H, json={"Chave": chave}, timeout=20)
tt = tid_r.json().get("TTableCMaestro", {})
tid = tt.get("ID")
print("ID real:", tid, "| aguardando 20s para propagacao...")
time.sleep(20)

r2 = requests.put(HOST_API + "/TablesMaestro%d" % tid, headers=H, json={"TTableMaestro": {"Chave": "", "Campo26": "teste"}}, timeout=20)
print("PUT teste:", r2.status_code, r2.text[:200])
with open("_iag31_tabela_v3_resultado.txt", "w", encoding="utf-8") as f:
    f.write("chave=%s id=%d put_resp=%s" % (chave, tid, r2.text[:200]))
