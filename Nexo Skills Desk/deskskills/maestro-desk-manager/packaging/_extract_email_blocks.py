"""Extrai o conteudo dos blocos de e-mail (convite/negociacao) dos backups mais
recentes de 8451 e 8495, para localizar corpo do e-mail, Reply-To e copia de rastreio.
"""
import json, glob

def carrega(chave):
    p = sorted(glob.glob("backups/fase-proxima-*/maestro-%s.json" % chave))[-1]
    d = json.load(open(p, encoding="utf-8"))
    return json.loads(d["TMaestro"]["Fluxo"]), p

def mostra_blocos(chave, nomes):
    fluxo, p = carrega(chave)
    print("### MAESTRO", chave, "(", p, ")")
    for b in fluxo.get("config", []):
        if b.get("name") in nomes:
            print("\n===== BLOCO:", b.get("name"), "| type:", b.get("type"), "=====")
            # imprime campos relevantes do bloco
            for k, v in b.items():
                if k in ("name", "type"):
                    continue
                sv = json.dumps(v, ensure_ascii=False) if not isinstance(v, str) else v
                print("--- %s ---" % k)
                print(sv[:4000])
    print()

mostra_blocos("8451", ["HTTP_Enviar_Convite_RFQ", "HTTP_Enviar_Copia_Rastreio", "PARSE_Provisionar_Fornecedor"])
mostra_blocos("8495", ["HTTP_Email_Negociacao", "PARSE_EnviarNegociacao"])
