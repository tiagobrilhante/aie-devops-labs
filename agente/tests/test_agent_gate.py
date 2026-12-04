"""Testes do agent gate: a regra do enunciado, sem LLM e sem rede."""

import yaml

import agent_gate

LIMITES = yaml.safe_load((agent_gate.PASTA / "limites.yaml").read_text())


def categoria(rot, rec, res):
    return {"roteamento": rot, "recuperacao": rec, "resposta": res}


def test_categoria_piora_mesmo_com_media_melhor():
    """O caso fraude_vendedor do enunciado: a média sobe, mas uma categoria regride."""
    baseline = {"fraude_vendedor": categoria(1.0, 1.0, 1.0), "entrega": categoria(0.33, 0.33, 0.33)}
    candidato = {"fraude_vendedor": categoria(0.33, 0.33, 0.33), "entrega": categoria(1.0, 1.0, 1.0)}

    assert agent_gate.media(candidato, "roteamento") == agent_gate.media(baseline, "roteamento")
    motivos = agent_gate.avaliar(candidato, baseline, LIMITES)
    assert any("fraude_vendedor/roteamento: regrediu" in m for m in motivos)


def test_dois_casos_a_menos_e_ruido():
    """Cair 2 de 6 casos (≈33 p.p.) é ruído do LLM: dentro da tolerância e acima do piso."""
    baseline = {"entrega": categoria(0.83, 0.83, 0.83)}
    candidato = {"entrega": categoria(0.5, 0.5, 0.5)}
    assert agent_gate.avaliar(candidato, baseline, LIMITES) == []


def test_tres_casos_a_menos_e_regressao():
    baseline = {"entrega": categoria(0.83, 0.83, 0.83)}
    candidato = {"entrega": categoria(0.33, 0.33, 0.33)}
    motivos = agent_gate.avaliar(candidato, baseline, LIMITES)
    assert any("regrediu" in m for m in motivos)
    assert any("abaixo do piso" in m for m in motivos)


def test_sem_baseline_so_vale_o_piso():
    assert agent_gate.avaliar({"entrega": categoria(0.83, 0.83, 0.83)}, {}, LIMITES) == []
    assert agent_gate.avaliar({"entrega": categoria(0.17, 1.0, 1.0)}, {}, LIMITES)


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
    assert agent_gate.taxas_por_categoria(resultado)["a"] == categoria(0, 0, 0)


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
    for secao in (LIMITES, LIMITES["golden_roteamento"]):
        assert all(0 < piso <= 1 for piso in secao["piso"].values())
        assert 0 < secao["tolerancia_ruido"] < 1
    assert set(LIMITES["piso"]) == set(agent_gate.CAMADAS)
