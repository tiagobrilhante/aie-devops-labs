"""Integridade dos goldens: um caso anotado errado vira reprovação falsa (ou aprovação falsa) no gate."""

import csv
from collections import Counter

import pytest

import atendimento

GOLDEN = atendimento.PASTA / "golden"


def linhas(arquivo):
    with open(GOLDEN / arquivo, encoding="utf-8") as f:
        return list(csv.DictReader(f))


POLITICAS = linhas("chamados.csv")


def test_colunas_do_golden_de_politicas():
    assert set(POLITICAS[0]) == {"chamado", "categoria", "documento", "trecho"}


def test_todas_as_categorias_tem_a_mesma_quantidade_de_casos():
    """Categoria com menos casos pesa mais por erro e distorce o piso por categoria."""
    contagem = Counter(linha["categoria"] for linha in POLITICAS)
    assert set(contagem) == set(atendimento.CATEGORIAS)
    assert len(set(contagem.values())) == 1


@pytest.mark.parametrize("linha", POLITICAS, ids=lambda linha: linha["chamado"][:40])
def test_trecho_anotado_esta_literalmente_na_politica(linha):
    """A resposta correta precisa existir no documento de referência, senão o caso é impossível."""
    assert linha["trecho"].strip()
    assert linha["trecho"] in atendimento.politicas()[linha["documento"]]


def test_documento_anotado_e_o_da_categoria():
    assert all(linha["documento"] == f"{linha['categoria']}.md" for linha in POLITICAS)


def test_golden_de_politicas_tem_12_casos_por_categoria():
    assert Counter(linha["categoria"] for linha in POLITICAS) == {c: 12 for c in atendimento.CATEGORIAS}


def test_golden_de_escopo_e_separado_do_roteamento():
    escopo = linhas("fora_do_escopo.csv")
    assert len(escopo) == 20
    assert {linha["categoria"] for linha in escopo} == {"indefinida"}
    assert not {linha["id"] for linha in escopo} & {linha["id"] for linha in linhas("roteamento.csv")}


@pytest.mark.parametrize("arquivo", ["chamados.csv", "roteamento.csv", "fora_do_escopo.csv"])
def test_sem_chamado_repetido_ou_vazio(arquivo):
    chamados = [linha["chamado"].strip() for linha in linhas(arquivo)]
    assert all(chamados)
    assert len(set(chamados)) == len(chamados)


def test_roteamento_so_usa_categorias_do_agente():
    assert {linha["categoria"] for linha in linhas("roteamento.csv")} == set(atendimento.CATEGORIAS)
