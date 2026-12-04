"""Monta o pacote de deploy de um ambiente: o agente mais a configuração do GitOps.

    python azure/empacotar.py staging pacote

Copia só o que roda em produção (nada de testes, gate ou golden) e converte gitops/<ambiente>/agents.yaml em
agents.json, com o commit da esteira dentro, para o agente informar em GET / o que está no ar.
"""

import json
import os
import shutil
import sys
from pathlib import Path

import yaml

RAIZ = Path(__file__).parent.parent
CODIGO = ["app.py", "atendimento.py", "busca.py", "config.py", "llm.py", "requirements.txt"]
PASTAS = ["prompts", "politicas", "static"]


def empacotar(ambiente: str, destino: Path, commit: str) -> dict:
    configuracao = yaml.safe_load((RAIZ / "gitops" / ambiente / "agents.yaml").read_text(encoding="utf-8"))
    if configuracao.get("ambiente") != ambiente:
        raise SystemExit(f"gitops/{ambiente}/agents.yaml declara o ambiente '{configuracao.get('ambiente')}'")
    destino.mkdir(parents=True, exist_ok=True)
    for arquivo in CODIGO:
        shutil.copy(RAIZ / "agente" / arquivo, destino / arquivo)
    for pasta in PASTAS:
        shutil.copytree(RAIZ / "agente" / pasta, destino / pasta, dirs_exist_ok=True)
    configuracao["commit"] = commit
    (destino / "agents.json").write_text(
        json.dumps(configuracao, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return configuracao


if __name__ == "__main__":
    ambiente, destino = sys.argv[1], Path(sys.argv[2])
    configuracao = empacotar(ambiente, destino, os.environ.get("GITHUB_SHA", "local"))
    llm = configuracao["llm"]
    print(f"Pacote de {ambiente} em {destino}: {llm['provedor']}:{llm['modelo']}")
