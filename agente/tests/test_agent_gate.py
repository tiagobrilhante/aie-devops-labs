"""Testes do agent gate: a regra do enunciado, sem LLM e sem rede."""

import yaml

import agent_gate

LIMITES = yaml.safe_load((agent_gate.PASTA / "limites.yaml").read_text())


# Regras do gate com limites fixos: os valores de limites.yaml mudam a cada calibração, a regra não.
LIMITES_12 = {
    "piso": {"roteamento": 0.75, "recuperacao": 0.75, "resposta": 0.75, "resolucao": 0.8},
    "tolerancia_ruido": 0.17,
}


def categoria(rot, rec, res, sol=1.0):
    return {"roteamento": rot, "recuperacao": rec, "resposta": res, "resolucao": sol}


def test_categoria_piora_mesmo_com_media_melhor():
    """O caso fraude_vendedor do enunciado: a média sobe, mas uma categoria regride."""
    baseline = {"fraude_vendedor": categoria(0.917, 0.917, 0.917), "entrega": categoria(0.75, 0.75, 0.75)}
    candidato = {"fraude_vendedor": categoria(0.75, 0.917, 0.917), "entrega": categoria(1.0, 1.0, 1.0)}

    assert agent_gate.media(candidato, "roteamento") > agent_gate.media(baseline, "roteamento")
    motivos = agent_gate.avaliar(candidato, baseline, {**LIMITES_12, "tolerancia_ruido": 0.1})
    assert motivos == ["fraude_vendedor/roteamento: regrediu de 92% para 75%"]


def test_dois_casos_a_menos_de_12_e_ruido():
    """Cair 2 de 12 casos (17 p.p.) é variação do LLM: dentro da tolerância e ainda no piso."""
    baseline = {"entrega": categoria(0.917, 0.917, 0.917)}
    candidato = {"entrega": categoria(0.75, 0.75, 0.75)}
    assert agent_gate.avaliar(candidato, baseline, LIMITES_12) == []


def test_tres_casos_a_menos_de_12_e_regressao():
    baseline = {"entrega": categoria(0.917, 0.917, 0.917)}
    candidato = {"entrega": categoria(0.667, 0.667, 0.667)}
    motivos = agent_gate.avaliar(candidato, baseline, LIMITES_12)
    assert any("regrediu" in m for m in motivos)
    assert any("abaixo do piso" in m for m in motivos)


def test_sem_baseline_so_vale_o_piso():
    assert agent_gate.avaliar({"entrega": categoria(0.83, 0.83, 0.83)}, {}, LIMITES_12) == []
    assert agent_gate.avaliar({"entrega": categoria(0.17, 1.0, 1.0)}, {}, LIMITES_12)


def test_nao_sei_indevido_conta_na_resolucao():
    """Resposta que encaminha para humano sem citar o fato, num caso que a política responde."""

    def caso(resposta_ok, texto):
        return {
            "vars": {"categoria": "entrega"},
            "namedScores": {"roteamento": 1, "recuperacao": 1, "resposta": resposta_ok},
            "response": {"output": '{"resposta": "' + texto + '"}'},
        }

    casos = [
        caso(1, "O prazo é de 5 dias úteis."),
        caso(1, "O prazo é de 5 dias úteis. Se preferir, um atendente humano pode ajudar."),  # citou o fato
        caso(0, "Não encontrei isso na política, vou encaminhar para um atendente humano."),  # não sei
        caso(0, "O prazo é de 40 dias."),  # errou, mas não é um não sei
    ]
    taxas = agent_gate.taxas_por_categoria({"results": {"results": casos}})
    assert taxas["entrega"]["resposta"] == 0.5
    assert taxas["entrega"]["resolucao"] == 0.75
    motivos = agent_gate.avaliar(taxas, {}, LIMITES_12)
    assert "entrega/resolucao: 75% abaixo do piso de 80%" in motivos


def test_golden_de_escopo_mede_o_encaminhamento():
    def caso(nota):
        return {"vars": {"categoria": "indefinida"}, "namedScores": {"encaminhamento": nota}}

    resultado = {"results": {"results": [caso(1), caso(1), caso(1), caso(0)]}}
    taxas = agent_gate.taxas_por_categoria(resultado, agent_gate.GOLDENS["escopo"]["camadas"])
    assert taxas == {"indefinida": {"encaminhamento": 0.75}}
    limites = LIMITES["golden_escopo"]
    assert agent_gate.avaliar(taxas, {}, limites)  # abaixo do piso do arquivo
    assert "| Categoria | Encaminhamento |" in agent_gate.resumo(
        taxas, {}, [], "", "Agent gate · fora do escopo"
    )


def test_taxas_por_categoria_agrega_os_casos():
    def caso(cat, rot):
        return {
            "vars": {"categoria": cat},
            "namedScores": {"roteamento": rot, "recuperacao": 1, "resposta": 1},
        }

    resultado = {"results": {"results": [caso("a", 1), caso("a", 0), caso("b", 1)]}}
    taxas = agent_gate.taxas_por_categoria(resultado)
    assert taxas["a"]["roteamento"] == 0.5
    assert taxas["b"]["roteamento"] == 1.0


def test_erro_de_execucao_conta_como_reprovado():
    """Timeout ou limite do provedor não pode virar aprovação silenciosa."""
    resultado = {"results": {"results": [{"vars": {"categoria": "a"}, "namedScores": None}]}}
    # sem saída não há "não sei" para contar: a falha aparece nas outras três camadas
    assert agent_gate.taxas_por_categoria(resultado)["a"] == categoria(0, 0, 0, 1.0)


def test_golden_de_roteamento_mede_so_o_roteamento():
    resultado = {
        "results": {
            "results": [
                {"vars": {"categoria": "entrega"}, "namedScores": {"roteamento": 1}},
                {"vars": {"categoria": "entrega"}, "namedScores": {"roteamento": 0}},
                {"vars": {"categoria": "falsificado"}, "namedScores": {"roteamento": 1}},
            ]
        }
    }
    taxas = agent_gate.taxas_por_categoria(resultado, ["roteamento"])
    assert taxas == {"entrega": {"roteamento": 0.5}, "falsificado": {"roteamento": 1.0}}
    limites = LIMITES["golden_roteamento"]
    piso = limites["piso"]["roteamento"]
    assert agent_gate.avaliar(taxas, {}, limites) == [f"entrega/roteamento: 50% abaixo do piso de {piso:.0%}"]
    texto = agent_gate.resumo(taxas, {}, [], "", "Agent gate · roteamento")
    assert "| Categoria | Roteamento |" in texto and "Recuperação" not in texto


def test_golden_de_roteamento_tem_30_casos_por_categoria():
    import csv
    from collections import Counter

    import atendimento

    with open(agent_gate.PASTA / "golden" / "roteamento.csv", encoding="utf-8") as f:
        linhas = list(csv.DictReader(f))
    assert Counter(linha["categoria"] for linha in linhas) == {c: 30 for c in atendimento.CATEGORIAS}
    assert len({linha["id"] for linha in linhas}) == 180


def _executar(monkeypatch, tmp_path, taxa, argumentos=(), override=""):
    """Roda o main() com um resultado sintético: uma categoria, 10 casos, a taxa pedida no roteamento."""
    import json
    import sys

    casos = [
        {"vars": {"categoria": "entrega"}, "namedScores": {"roteamento": 1 if i < taxa * 10 else 0}}
        for i in range(10)
    ]
    resultado = tmp_path / "resultado.json"
    resultado.write_text(json.dumps({"results": {"results": casos}}))
    sumario = tmp_path / "sumario.md"
    (tmp_path / "limites.yaml").write_text((agent_gate.PASTA / "limites.yaml").read_text())
    monkeypatch.setattr(agent_gate, "PASTA", tmp_path)
    monkeypatch.setattr(sys, "argv", ["agent_gate.py", str(resultado), "--golden", "roteamento", *argumentos])
    monkeypatch.setenv("GITHUB_STEP_SUMMARY", str(sumario))
    monkeypatch.setenv("OVERRIDE_AGENT_GATE", override)
    return sumario


def test_main_aprova_e_escreve_o_resumo(monkeypatch, tmp_path):
    sumario = _executar(monkeypatch, tmp_path, 1.0)
    agent_gate.main()
    assert "Aprovado" in sumario.read_text(encoding="utf-8")


def test_main_reprova_com_codigo_de_saida_1(monkeypatch, tmp_path):
    """É o código de saída que bloqueia o merge no GitHub Actions."""
    import pytest

    sumario = _executar(monkeypatch, tmp_path, 0.5)
    with pytest.raises(SystemExit) as saida:
        agent_gate.main()
    assert saida.value.code == 1
    assert "Reprovado" in sumario.read_text(encoding="utf-8")


def test_main_com_override_libera_e_registra(monkeypatch, tmp_path):
    sumario = _executar(monkeypatch, tmp_path, 0.5, override="rótulo override-agent-gate no PR #7")
    agent_gate.main()  # não levanta SystemExit
    texto = sumario.read_text(encoding="utf-8")
    assert "liberado por OVERRIDE" in texto and "PR #7" in texto


def test_main_salva_a_baseline_e_a_proxima_execucao_compara(monkeypatch, tmp_path):
    import json

    import pytest

    _executar(monkeypatch, tmp_path, 1.0, ["--salvar-baseline"])
    agent_gate.main()
    assert json.loads((tmp_path / "baseline-roteamento.json").read_text()) == {"entrega": {"roteamento": 1.0}}

    sumario = _executar(monkeypatch, tmp_path, 0.9)  # acima do piso, mas 10 p.p. abaixo da baseline
    agent_gate.main()
    assert "(-10%)" in sumario.read_text(encoding="utf-8")

    _executar(monkeypatch, tmp_path, 0.8)  # 20 p.p. abaixo: passa da tolerância e também do piso
    with pytest.raises(SystemExit):
        agent_gate.main()


def test_limites_sao_fracoes_validas():
    for secao in (LIMITES, LIMITES["golden_roteamento"], LIMITES["golden_escopo"]):
        assert all(0 < piso <= 1 for piso in secao["piso"].values())
        assert 0 < secao["tolerancia_ruido"] < 1
    assert set(LIMITES["piso"]) == set(agent_gate.CAMADAS)
