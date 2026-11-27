"""IAG-180 fase 2 - TESTE CONTROLADO de Reply-To.

Envia UM e-mail de teste para o destinatario informado, com header Reply-To
apontando para o TokenEmail de captura do Maestro 8495. Objetivo: validar que,
ao responder, a resposta vai para o endereco de captura (e nao para o from).

Credenciais lidas da Table 000004 (SMTP do Desk). NAO imprime a senha.
Envio unico e isolado (nao toca em nenhum Maestro).
"""
import json, smtplib, urllib.parse, sys
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.utils import formatdate, make_msgid
from _dm_conn import login, _req, HOST_API

DESTINO = "ronaldo.bueno@iagentics.com.br"
REPLY_TO = "iagentics.8495.EHY65WzBa5iMJRY@desk.ms"  # TokenEmail de captura do 8495

t = login()
def lista(tid):
    body = "Dados=" + urllib.parse.quote(json.dumps({"Pesquisa": "", "Ativo": "1"})) + "&App=Panel"
    return json.loads(_req(HOST_API + "/TablesMaestro%d/lista" % tid, data=body,
        headers={"Authorization": t, "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
                 "X-Requested-With": "XMLHttpRequest"}, method="POST"))

row = lista(4)["root"][0]
host = row["Campo27"]; senha = row["Campo28"]; user = row["Campo29"]
mail_from = row["Campo30"]; porta = int(row.get("Campo1") or 587)
print("SMTP host=%s user=%s from=%s porta=%d (senha oculta)" % (host, user, mail_from, porta))
print("Reply-To =", REPLY_TO)
print("Destino  =", DESTINO)

msg = MIMEMultipart("alternative")
msg["Subject"] = "[TESTE IAG-180] Validacao de Reply-To - responda este e-mail"
msg["From"] = mail_from
msg["To"] = DESTINO
msg["Reply-To"] = REPLY_TO
msg["Date"] = formatdate(localtime=True)
msg["Message-ID"] = make_msgid(domain="desk.ms")

texto = ("Este e um e-mail de teste da tarefa IAG-180.\n\n"
         "Por favor, clique em RESPONDER e envie qualquer texto.\n"
         "O objetivo e verificar se sua resposta vai para o endereco de captura:\n"
         "  " + REPLY_TO + "\n\n"
         "Se o Reply-To funcionar, sua resposta NAO vai para " + mail_from + ",\n"
         "e sim para o endereco de captura acima.\n")
html = ("<div style='font-family:Arial,sans-serif;font-size:14px;color:#333'>"
        "<p>Este e um e-mail de <b>teste da tarefa IAG-180</b>.</p>"
        "<p>Por favor, clique em <b>Responder</b> e envie qualquer texto.</p>"
        "<p>Objetivo: verificar se sua resposta vai para o endereco de captura "
        "<code>" + REPLY_TO + "</code>.</p>"
        "<p style='margin-top:16px;padding:12px 14px;background:#F7F9FE;border-radius:8px'>"
        "Para falar com o comprador, basta responder a este e-mail.</p></div>")
msg.attach(MIMEText(texto, "plain", "utf-8"))
msg.attach(MIMEText(html, "html", "utf-8"))

if "--send" not in sys.argv:
    print("\nDRY-RUN: e-mail montado, NAO enviado. Rode com --send para enviar.")
    sys.exit(0)

with smtplib.SMTP(host, porta, timeout=30) as s:
    s.ehlo(); s.starttls(); s.ehlo()
    s.login(user, senha)
    s.sendmail(mail_from, [DESTINO], msg.as_string())
print("\nENVIADO com sucesso para", DESTINO)
