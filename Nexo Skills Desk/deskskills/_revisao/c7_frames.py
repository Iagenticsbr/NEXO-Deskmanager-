"""Monta o dict de frames (URL com token) a partir dos Maestros vivos. Saida local: nx_frames.json (NAO versionar)."""
import json, re
from dm_deploy import pull
from dm_deploy import login
t = login()
F = {}
for key, ch in [("alc", "8162"), ("rfq", "8195"), ("spend", "8197"), ("cfg", "8276"), ("adm", "8784"), ("apr", "8784"), ("torre", "8704")]:
    d, _, _ = pull(ch, t)
    F[key] = d["TMaestro"]["TokenGet"]
    assert F[key].startswith("https://") and "token=iagentics.%s." % ch in F[key], key
json.dump(F, open("nx_frames.json", "w"), indent=1)
print({k: v[:60] + "…" + v[-14:] for k, v in F.items()})
