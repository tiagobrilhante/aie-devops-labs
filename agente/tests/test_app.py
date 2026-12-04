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


def test_saude_informa_prompt_e_modelo():
    corpo = TestClient(app.app).get("/").json()
    assert set(corpo) == {"status", "prompt_versao", "modelo"}
    assert ":" in corpo["modelo"]  # provedor:modelo, para conferir o que está no ar


def test_falha_do_llm_vira_502(monkeypatch):
    def quebra(*args, **kwargs):
        raise RuntimeError("limite do provedor")

    monkeypatch.setattr(llm, "completar", quebra)
    resposta = TestClient(app.app).post("/chamado", json={"texto": "meu pedido está atrasado"})
    assert resposta.status_code == 502
    assert "limite do provedor" in resposta.json()["detail"]
