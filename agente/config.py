"""Configuração do ambiente declarada no GitOps (gitops/<ambiente>/agents.yaml).

A esteira converte o agents.yaml do ambiente em agents.json e o coloca ao lado do código no pacote do deploy
(azure/empacotar.py). No agent gate, a variável AGENTS_CONFIG aponta para o arquivo de staging, para o gate
testar exatamente o que vai ser publicado. Sem arquivo (desenvolvimento local, testes unitários) vale o que
estiver nas variáveis de ambiente, como sempre.

O arquivo vence a variável de ambiente: o Git é a fonte da verdade do que está no ar. Segredo nunca fica no
arquivo: a chave do LLM vem das configurações do Web App ou dos secrets do GitHub.
"""

import json
import os
from pathlib import Path

CAMINHO = Path(os.environ.get("AGENTS_CONFIG") or Path(__file__).parent / "agents.json")
DADOS: dict = json.loads(CAMINHO.read_text(encoding="utf-8")) if CAMINHO.exists() else {}
RESPOSTA_HUMANO = (
    "Vou encaminhar o seu chamado para um atendente humano, que dará continuidade ao atendimento."
)


def variaveis(dados: dict) -> dict[str, str]:
    """O que o agents.yaml define e o cliente de LLM lê do ambiente."""
    llm = dados.get("llm", {})
    decodificacao = llm.get("decodificacao", {})
    pares = {
        "LLM_PROVEDOR": llm.get("provedor"),
        "LLM_MODELO": llm.get("modelo"),
        "LLM_ESFORCO": decodificacao.get("esforco"),
        "LLM_TOP_P": decodificacao.get("top_p"),
        "AMBIENTE": dados.get("ambiente"),
    }
    return {chave: str(valor) for chave, valor in pares.items() if valor is not None}


os.environ.update(variaveis(DADOS))


def ambiente() -> str:
    return os.environ.get("AMBIENTE") or "local"


def commit() -> str:
    return DADOS.get("commit") or "local"


def flag(nome: str, padrao: bool = True) -> bool:
    return bool(DADOS.get("feature_flags", {}).get(nome, padrao))


def decodificacao(nome: str, padrao: float) -> float:
    return DADOS.get("llm", {}).get("decodificacao", {}).get(nome, padrao)


def agente(nome: str, categoria: str = "") -> dict:
    """Prompt e versão ativos de um sub-agente: o roteador ou o especialista de uma categoria."""
    agentes = DADOS.get("agentes", {})
    if nome == "roteador":
        return {"prompt": "roteador", "versao": "", **agentes.get("roteador", {})}
    return {"prompt": "especialista", "versao": "", **agentes.get("especialistas", {}).get(categoria, {})}


def versao_dos_prompts(categoria: str = "") -> str:
    """Rótulo do que respondeu: roteador@v2+especialista@v1. Sem GitOps, o PROMPT_VERSAO do ambiente."""
    if not DADOS.get("agentes"):
        return os.environ.get("PROMPT_VERSAO", "arquivo")
    partes = [agente("roteador")] + ([agente("especialista", categoria)] if categoria else [])
    return "+".join(f"{p['prompt']}@{p['versao'] or 'sem-versao'}" for p in partes)
