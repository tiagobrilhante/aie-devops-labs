"""Smoke test da API que vai para o Azure Web Apps."""

from fastapi.testclient import TestClient

import app
import llm


def test_saude():
    assert TestClient(app.app).get("/").json()["status"] == "ok"


def test_chamado(monkeypatch):
    monkeypatch.setattr(llm, "PROVEDOR", "simulado")
    resposta = TestClient(app.app).post("/chamado", json={"texto": "meu pedido está atrasado"})
    assert resposta.status_code == 200
    assert resposta.json()["categoria"] == "entrega"


def test_corpo_sem_o_campo_texto_e_rejeitado():
    assert TestClient(app.app).post("/chamado", json={"text": "campo errado"}).status_code == 422


def test_saude_informa_o_que_esta_no_ar():
    corpo = TestClient(app.app).get("/").json()
    assert set(corpo) == {"status", "ambiente", "commit", "prompt_versao", "modelo", "multiagente_ativado"}
    assert ":" in corpo["modelo"]  # provedor:modelo, para conferir com o GitOps
    assert corpo["ambiente"] == "local" and corpo["commit"] == "local"  # sem agents.json ao lado do código


def test_front_carrega_e_chama_a_propria_api():
    resposta = TestClient(app.app).get("/front")
    assert resposta.status_code == 200
    assert "text/html" in resposta.headers["content-type"]
    assert 'fetch("/chamado"' in resposta.text  # mesma origem: o front não depende de outro serviço


def test_texto_longo_demais_e_rejeitado():
    assert TestClient(app.app).post("/chamado", json={"texto": "a" * 2001}).status_code == 422


def test_falha_do_llm_vira_502(monkeypatch):
    def quebra(*args, **kwargs):
        raise RuntimeError("limite do provedor")

    monkeypatch.setattr(llm, "completar", quebra)
    resposta = TestClient(app.app).post("/chamado", json={"texto": "meu pedido está atrasado"})
    assert resposta.status_code == 502
    assert "limite do provedor" in resposta.json()["detail"]
