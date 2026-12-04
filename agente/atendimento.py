"""Agente de atendimento da Quantum Commerce, com as peças do Quantum Atende.

Roteador (LLM) → recuperação (BM25 sobre politicas/) → especialista (LLM).

O roteador usa o prompt do classificador do Quantum Atende (o multiagente LangGraph do grupo
"Tenho Medo de Grupos", disciplina Agents, Multi-Agents & Interoperability) e a recuperação usa a
busca BM25 dele (busca.py). O grafo completo não roda aqui: custa ~4,5 chamadas de LLM e ~32 mil
tokens por chamado, o que não cabe no agent gate de um runner gratuito. A função atender() devolve
o mesmo dicionário de sempre, que é o contrato com a esteira.
"""

import json
import os
import re
from functools import cache
from pathlib import Path

import busca
import config
import llm

PASTA = Path(__file__).parent
CATEGORIAS = [
    "entrega",
    "divergente_defeito",
    "fraude_vendedor",
    "falsificado",
    "artigo_proibido",
    "devolucao_ressarcimento",
]
# Versão do prompt ativa: vem do GitOps (gitops/<ambiente>/agents.yaml) ou, sem ele, do ambiente
PROMPT_VERSAO = config.versao_dos_prompts()


@cache
def politicas() -> dict[str, str]:
    return {a.name: a.read_text(encoding="utf-8") for a in sorted((PASTA / "politicas").glob("*.md"))}


def recuperar(chamado: str, categoria: str) -> dict:
    """RAG: BM25 sobre radicais, portado do Quantum Atende (busca.py).

    A política da categoria escolhida pelo roteador ganha reforço de área: é o
    sub-agente especialista consultando primeiro a sua própria política.
    """
    trecho = busca.buscar(chamado, categoria, politicas())
    return {"documento": trecho["documento"], "texto": trecho["texto"]}


@cache
def prompt(nome: str) -> str:
    """Lê o template. Com PROMPT_FONTE=mlflow, vem do Prompt Registry (Aula 5)."""
    if os.environ.get("PROMPT_FONTE") == "mlflow":
        import mlflow

        alias = os.environ.get("PROMPT_ALIAS", "producao")
        return mlflow.genai.load_prompt(f"prompts:/quantum-{nome}@{alias}").template
    return (PASTA / "prompts" / f"{nome}.txt").read_text(encoding="utf-8")


def preencher(template: str, **variaveis: str) -> str:
    for chave, valor in variaveis.items():
        template = template.replace("{{" + chave + "}}", valor)
    return template


def classificar(chamado: str) -> str:
    saida = llm.completar(
        preencher(prompt(config.agente("roteador")["prompt"]), chamado=chamado),
        temperatura=config.decodificacao("temperatura", 0.0),
        max_tokens=config.decodificacao("max_tokens_roteador", 30),
    )
    achado = re.search(r'"categoria"\s*:\s*"([a-z_]+)"', saida)
    categoria = achado.group(1) if achado else ""
    return categoria if categoria in CATEGORIAS else "indefinida"


def atender(chamado: str) -> dict:
    if not config.flag("multiagente_ativado"):
        # Feature flag do GitOps desligada: nenhum LLM é chamado e o chamado vai para um atendente humano
        return {
            "categoria": "indefinida",
            "documento": "",
            "resposta": config.RESPOSTA_HUMANO,
            "prompt_versao": config.versao_dos_prompts(),
            "modelo": "desligado:multiagente_ativado=false",
        }
    categoria = classificar(chamado)
    if categoria == "indefinida" and config.flag("encaminhar_fora_do_escopo"):
        # Fora das seis categorias (ou roteador sem resposta válida): nenhum especialista responde.
        # Errar para um atendente humano é mais seguro que responder com a política errada.
        return {
            "categoria": categoria,
            "documento": "",
            "resposta": config.RESPOSTA_HUMANO,
            "prompt_versao": config.versao_dos_prompts(),
            "modelo": f"{llm.PROVEDOR}:{llm.MODELO}",
        }
    trecho = recuperar(chamado, categoria)
    resposta = llm.completar(
        preencher(
            prompt(config.agente("especialista", categoria)["prompt"]),
            categoria=categoria,
            documento=trecho["documento"],
            contexto=trecho["texto"],
            chamado=chamado,
        ),
        temperatura=config.decodificacao("temperatura", 0.0),
        max_tokens=config.decodificacao("max_tokens_especialista", 160),
    )
    return {
        "categoria": categoria,
        "documento": trecho["documento"],
        "resposta": resposta.strip(),
        "prompt_versao": config.versao_dos_prompts(categoria),
        "modelo": f"{llm.PROVEDOR}:{llm.MODELO}",
    }


if __name__ == "__main__":
    import sys

    chamado = " ".join(sys.argv[1:]) or "Meu pedido está atrasado"
    print(json.dumps(atender(chamado), ensure_ascii=False, indent=2))
