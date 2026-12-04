"""Testes da configuração do GitOps: o que o agents.yaml de um ambiente muda no agente."""

import pytest

import atendimento
import config
import llm

GITOPS = {
    "ambiente": "staging",
    "commit": "abc1234",
    "llm": {
        "provedor": "anthropic",
        "modelo": "claude-haiku-5-5",
        "decodificacao": {"esforco": "low", "temperatura": 0.2, "top_p": 0.9, "max_tokens_especialista": 120},
    },
    "agentes": {
        "roteador": {"prompt": "roteador", "versao": "v2"},
        "especialistas": {"entrega": {"prompt": "especialista", "versao": "v3"}},
    },
    "feature_flags": {"multiagente_ativado": True},
}


@pytest.fixture
def gitops(monkeypatch):
    monkeypatch.setattr(config, "DADOS", GITOPS)
    monkeypatch.setattr(llm, "PROVEDOR", "simulado")


def test_sem_arquivo_vale_o_ambiente(monkeypatch):
    monkeypatch.setattr(config, "DADOS", {})
    monkeypatch.setenv("PROMPT_VERSAO", "v9")
    assert config.versao_dos_prompts("entrega") == "v9"
    assert config.flag("multiagente_ativado") is True
    assert config.agente("especialista", "entrega") == {"prompt": "especialista", "versao": ""}
    assert config.decodificacao("max_tokens_roteador", 30) == 30


def test_variaveis_exportadas_para_o_cliente_de_llm():
    assert config.variaveis(GITOPS) == {
        "LLM_PROVEDOR": "anthropic",
        "LLM_MODELO": "claude-haiku-5-5",
        "LLM_ESFORCO": "low",
        "LLM_TOP_P": "0.9",
        "AMBIENTE": "staging",
    }
    assert config.variaveis({}) == {}  # arquivo vazio não apaga nada do ambiente


def test_segredo_nunca_sai_do_arquivo():
    exportadas = config.variaveis(
        {**GITOPS, "llm": {**GITOPS["llm"], "api_key": "sk-nao-deveria-estar-aqui"}}
    )
    assert not any("KEY" in chave for chave in exportadas)


def test_versao_por_sub_agente(gitops):
    assert config.versao_dos_prompts() == "roteador@v2"
    assert config.versao_dos_prompts("entrega") == "roteador@v2+especialista@v3"
    assert config.versao_dos_prompts("falsificado") == "roteador@v2+especialista@sem-versao"


def test_atender_informa_a_versao_e_usa_a_decodificacao_do_gitops(gitops, monkeypatch):
    chamadas = []

    def falso(prompt, **kwargs):
        chamadas.append(kwargs)
        return '{"categoria": "entrega"}' if len(chamadas) == 1 else "Resposta."

    monkeypatch.setattr(llm, "completar", falso)
    resultado = atendimento.atender("meu pedido está atrasado")
    assert resultado["prompt_versao"] == "roteador@v2+especialista@v3"
    assert chamadas[0] == {"temperatura": 0.2, "max_tokens": 30}  # roteador: padrão, o arquivo não define
    assert chamadas[1] == {"temperatura": 0.2, "max_tokens": 120}


def test_flag_desligada_nao_chama_llm_e_encaminha_para_humano(gitops, monkeypatch):
    monkeypatch.setattr(config, "DADOS", {**GITOPS, "feature_flags": {"multiagente_ativado": False}})

    def proibido(*args, **kwargs):
        raise AssertionError("com a flag desligada nenhum LLM pode ser chamado")

    monkeypatch.setattr(llm, "completar", proibido)
    resultado = atendimento.atender("meu pedido está atrasado")
    assert set(resultado) == {"categoria", "documento", "resposta", "prompt_versao", "modelo"}
    assert resultado["categoria"] == "indefinida"
    assert "atendente humano" in resultado["resposta"]


def test_top_p_so_e_enviado_quando_definido(monkeypatch):
    monkeypatch.delenv("LLM_TOP_P", raising=False)
    assert llm._top_p("top_p") == {}
    monkeypatch.setenv("LLM_TOP_P", "0.9")
    assert llm._top_p("topP") == {"topP": 0.9}


def test_os_dois_ambientes_passam_nas_politicas():
    """O mesmo check do CI de GitOps, para o erro aparecer antes do PR."""
    import importlib.util

    import yaml

    raiz = atendimento.PASTA.parent
    spec = importlib.util.spec_from_file_location("verificar", raiz / "gitops/politicas/verificar_agentes.py")
    verificar = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(verificar)
    assert set(verificar.CATEGORIAS) == set(atendimento.CATEGORIAS)
    for ambiente in verificar.AMBIENTES:
        dados = yaml.safe_load((raiz / "gitops" / ambiente / "agents.yaml").read_text(encoding="utf-8"))
        assert verificar.verificar(ambiente, dados) == []
    quebrado = {"ambiente": "producao", "llm": {"provedor": "x", "modelo": "latest", "api_key": "sk"}}
    erros = verificar.verificar("producao", quebrado)
    assert (
        any("provedor" in e for e in erros)
        and any("segredo" in e for e in erros)
        and any("latest" in e for e in erros)
    )
