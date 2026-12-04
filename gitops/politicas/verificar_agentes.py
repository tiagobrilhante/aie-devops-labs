"""Policy-as-code dos agents.yaml (capstone): roda no CI de todo PR que mexe em gitops/.

    python gitops/politicas/verificar_agentes.py

Confere, em staging e em produção, se o arquivo declara tudo o que a esteira precisa e nada que não deveria.
Sai com código 1 se alguma regra for violada.
"""

import re
import sys
from pathlib import Path

import yaml

RAIZ = Path(__file__).parent.parent.parent
AMBIENTES = ["staging", "producao"]
PROVEDORES = {"anthropic", "openai", "bedrock", "simulado"}
CATEGORIAS = [
    "entrega",
    "divergente_defeito",
    "fraude_vendedor",
    "falsificado",
    "artigo_proibido",
    "devolucao_ressarcimento",
]
SEGREDO = re.compile(r"(^|_)(KEY|TOKEN|SECRET|SENHA|PASSWORD)$")
SEM_VERSAO = {"", "latest", "ultimo", "último"}


def chaves(no):
    if isinstance(no, dict):
        for chave, valor in no.items():
            yield str(chave)
            yield from chaves(valor)


def verificar(ambiente: str, dados: dict) -> list[str]:
    erros = []
    if dados.get("ambiente") != ambiente:
        erros.append(f"o campo ambiente precisa ser '{ambiente}'")
    llm = dados.get("llm", {})
    if llm.get("provedor") not in PROVEDORES:
        erros.append(f"provedor de LLM desconhecido: '{llm.get('provedor')}'")
    if str(llm.get("modelo", "")).lower() in SEM_VERSAO:
        erros.append("o modelo precisa ser explícito (nada de 'latest')")
    decodificacao = llm.get("decodificacao", {})
    for campo in ["esforco", "temperatura", "top_p", "max_tokens_roteador", "max_tokens_especialista"]:
        if campo not in decodificacao:
            erros.append(f"falta o parâmetro de decodificação '{campo}'")
    agentes = dados.get("agentes", {})
    declarados = {"roteador": agentes.get("roteador", {})}
    declarados.update({c: agentes.get("especialistas", {}).get(c, {}) for c in CATEGORIAS})
    for nome, agente in declarados.items():
        if str(agente.get("versao", "")).lower() in SEM_VERSAO:
            erros.append(f"o sub-agente '{nome}' precisa de versão de prompt explícita")
        if not (RAIZ / "agente" / "prompts" / f"{agente.get('prompt')}.txt").exists():
            erros.append(
                f"o sub-agente '{nome}' aponta para um prompt que não existe: '{agente.get('prompt')}'"
            )
    flags = dados.get("feature_flags", {})
    for nome in ["multiagente_ativado", "encaminhar_fora_do_escopo"]:
        if not isinstance(flags.get(nome), bool):
            erros.append(f"a feature flag {nome} precisa ser true ou false")
    for chave in chaves(dados):
        if SEGREDO.search(chave.upper()):
            erros.append(f"'{chave}' parece segredo em texto claro: a chave do LLM fica no Web App")
    return [f"[{ambiente}] {e}" for e in erros]


def main() -> None:
    erros = []
    for ambiente in AMBIENTES:
        dados = yaml.safe_load((RAIZ / "gitops" / ambiente / "agents.yaml").read_text(encoding="utf-8"))
        erros += verificar(ambiente, dados)
    if erros:
        print("Políticas violadas:")
        print("\n".join(f"   - {e}" for e in erros))
        sys.exit(1)
    print("Os agents.yaml de staging e de produção passaram nas políticas")


if __name__ == "__main__":
    main()
