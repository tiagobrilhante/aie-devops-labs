"""Testes unitários do agente: determinísticos, sem LLM (provedor simulado), rodam em todo PR."""

import json

import pytest

import atendimento
import llm


@pytest.fixture(autouse=True)
def sem_rede(monkeypatch):
    monkeypatch.setattr(llm, "PROVEDOR", "simulado")


def test_todas_as_categorias_tem_politica():
    for categoria in atendimento.CATEGORIAS:
        assert f"{categoria}.md" in atendimento.politicas()


def test_prompts_tem_as_variaveis_esperadas():
    assert "{{chamado}}" in atendimento.prompt("roteador")
    for variavel in ["categoria", "documento", "contexto", "chamado"]:
        assert "{{" + variavel + "}}" in atendimento.prompt("especialista")


def test_preencher_substitui_todas_as_variaveis():
    texto = atendimento.preencher("{{a}} e {{b}}", a="1", b="2")
    assert texto == "1 e 2"


def test_recuperacao_encontra_a_politica_certa():
    trecho = atendimento.recuperar("quero devolver, me arrependi da compra", "devolucao_ressarcimento")
    assert trecho["documento"] == "devolucao_ressarcimento.md"


@pytest.mark.parametrize("saida", ['{"categoria": "xyz"}', '{"categoria": "outros"}', "não sei", ""])
def test_categoria_invalida_vira_indefinida(monkeypatch, saida):
    monkeypatch.setattr(llm, "completar", lambda *a, **k: saida)
    assert atendimento.classificar("qualquer coisa") == "indefinida"


def test_categoria_com_texto_em_volta(monkeypatch):
    monkeypatch.setattr(llm, "completar", lambda *a, **k: 'Claro! {"categoria": "entrega"}')
    assert atendimento.classificar("cadê meu pedido") == "entrega"


def test_atender_devolve_o_contrato_esperado():
    resultado = atendimento.atender("Abri a caixa e estava vazia")
    assert set(resultado) == {"categoria", "documento", "resposta", "prompt_versao", "modelo"}
    assert json.dumps(resultado)  # serializável para o promptfoo e para a API


@pytest.mark.parametrize("versao", ["roteador", "roteador-v3"])
def test_roteador_descreve_todas_as_categorias(versao):
    """Categoria sem definição no prompt nunca é escolhida: o roteador precisa conhecer as seis."""
    texto = atendimento.prompt(versao)
    for categoria in atendimento.CATEGORIAS:
        assert f"- {categoria}:" in texto
    assert "{{chamado}}" in texto and "Responda APENAS com JSON" in texto


def test_texto_do_cliente_nao_expande_variaveis_do_template():
    """O chamado entra por último: um "{{contexto}}" digitado pelo cliente fica como texto."""
    texto = atendimento.preencher("{{contexto}} | {{chamado}}", contexto="política", chamado="{{contexto}}")
    assert texto == "política | {{contexto}}"


def test_roteador_recebe_o_chamado_e_limite_curto(monkeypatch):
    visto = {}

    def falso(prompt, **kwargs):
        visto.update(prompt=prompt, **kwargs)
        return '{"categoria": "entrega"}'

    monkeypatch.setattr(llm, "completar", falso)
    atendimento.classificar("cadê meu pedido")
    assert visto["prompt"].rstrip().endswith("Chamado: cadê meu pedido")
    assert visto["max_tokens"] == 30


def test_fora_do_escopo_vai_para_humano_sem_chamar_o_especialista(monkeypatch):
    """Categoria indefinida (classe "outros" ou saída inválida do roteador): nenhum especialista responde."""
    chamadas = []

    def roteador(prompt, **kwargs):
        chamadas.append(prompt)
        return '{"categoria": "outros"}'

    monkeypatch.setattr(llm, "completar", roteador)
    resultado = atendimento.atender("fui cobrado duas vezes na fatura do cartão")
    assert len(chamadas) == 1  # só o roteador
    assert resultado["categoria"] == "indefinida"
    assert resultado["documento"] == ""
    assert "atendente humano" in resultado["resposta"]
    assert set(resultado) == {"categoria", "documento", "resposta", "prompt_versao", "modelo"}


def test_com_a_flag_desligada_o_especialista_responde_pela_politica_mais_proxima(monkeypatch):
    import config

    monkeypatch.setattr(config, "DADOS", {"feature_flags": {"encaminhar_fora_do_escopo": False}})
    monkeypatch.setattr(llm, "completar", lambda *a, **k: "não sei")
    resultado = atendimento.atender("o rastreio está parado há mais de uma semana")
    assert resultado["categoria"] == "indefinida"
    assert resultado["documento"] == "entrega.md"  # a busca decide só pelo texto


def test_especialista_recebe_a_politica_recuperada(monkeypatch):
    prompts = []

    def falso(prompt, **kwargs):
        prompts.append(prompt)
        return '{"categoria": "fraude_vendedor"}' if len(prompts) == 1 else " Resposta. "

    monkeypatch.setattr(llm, "completar", falso)
    resultado = atendimento.atender("o vendedor pediu pix por fora e sumiu")
    assert atendimento.politicas()["fraude_vendedor.md"] in prompts[1]
    assert "o vendedor pediu pix por fora e sumiu" in prompts[1]
    assert resultado["resposta"] == "Resposta."  # sem espaços nas pontas


def test_chamado_vazio_nao_quebra():
    assert atendimento.atender("")["documento"].endswith(".md")
