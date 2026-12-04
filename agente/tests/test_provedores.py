"""Pontes entre o promptfoo e o agente: o que o gate lê é o que elas devolvem."""

import json

import pytest

import llm
import provedor_promptfoo
import provedor_roteamento

CONTEXTO = {"vars": {"chamado": "meu pedido está atrasado"}}


@pytest.fixture(autouse=True)
def sem_rede(monkeypatch):
    monkeypatch.setattr(llm, "PROVEDOR", "simulado")


def test_provedor_de_politicas_devolve_o_atendimento_em_json():
    saida = json.loads(provedor_promptfoo.call_api("", {}, CONTEXTO)["output"])
    assert saida["categoria"] == "entrega"
    assert saida["documento"] == "entrega.md"
    assert saida["resposta"]


def test_provedor_de_roteamento_devolve_so_a_categoria():
    assert json.loads(provedor_roteamento.call_api("", {}, CONTEXTO)["output"]) == {"categoria": "entrega"}


@pytest.mark.parametrize("provedor", [provedor_promptfoo, provedor_roteamento])
def test_falha_do_llm_vira_erro_do_caso_e_nao_derruba_a_avaliacao(monkeypatch, provedor):
    def quebra(*args, **kwargs):
        raise TimeoutError("sem resposta")

    monkeypatch.setattr(llm, "completar", quebra)
    assert provedor.call_api("", {}, CONTEXTO) == {"error": "TimeoutError: sem resposta"}
