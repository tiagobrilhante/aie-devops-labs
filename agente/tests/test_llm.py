"""Testes do provedor anthropic com um cliente falso: sem rede e sem chave."""

from types import SimpleNamespace

import pytest

import llm


class ClienteFalso:
    def __init__(self, resposta):
        self.resposta = resposta
        self.chamadas = []
        self.messages = self

    def create(self, **kwargs):
        self.chamadas.append(kwargs)
        return self.resposta


def resposta(stop_reason="end_turn", *blocos):
    return SimpleNamespace(stop_reason=stop_reason, content=list(blocos))


def texto(t):
    return SimpleNamespace(type="text", text=t)


@pytest.fixture
def anthropic_falso(monkeypatch):
    def instalar(r):
        cliente = ClienteFalso(r)
        monkeypatch.setattr(llm, "PROVEDOR", "anthropic")
        monkeypatch.setattr(llm, "MODELO", "claude-haiku-5-5")
        monkeypatch.setattr(llm, "_cliente_anthropic", cliente)
        return cliente

    return instalar


def test_junta_so_os_blocos_de_texto(anthropic_falso):
    pensamento = SimpleNamespace(type="thinking", thinking="")
    cliente = anthropic_falso(resposta("end_turn", pensamento, texto('{"categoria": '), texto('"entrega"}')))
    assert llm.completar("Chamado: atrasou", max_tokens=30) == '{"categoria": "entrega"}'
    chamada = cliente.chamadas[0]
    assert chamada["model"] == "claude-haiku-5-5"
    assert chamada["max_tokens"] >= llm.MAX_TOKENS_ANTHROPIC  # o pensamento não pode cortar a resposta
    assert chamada["output_config"] == {"effort": "low"}
    assert "temperature" not in chamada and "seed" not in chamada  # os modelos atuais rejeitam


def test_esforco_vem_do_ambiente(anthropic_falso, monkeypatch):
    cliente = anthropic_falso(resposta("end_turn", texto("ok")))
    monkeypatch.setenv("LLM_ESFORCO", "medium")
    llm.completar("oi")
    assert cliente.chamadas[0]["output_config"] == {"effort": "medium"}


def test_recusa_vira_resposta_vazia(anthropic_falso):
    anthropic_falso(resposta("refusal"))
    assert llm.completar("oi") == ""


def test_openai_usa_openai_api_key_quando_nao_ha_llm_api_key(monkeypatch):
    capturado = {}

    class OpenAIFalso:
        def __init__(self, base_url, api_key):
            capturado.update(base_url=base_url, api_key=api_key)
            self.chat = SimpleNamespace(completions=self)

        def create(self, **kwargs):
            mensagem = SimpleNamespace(content="ok")
            return SimpleNamespace(choices=[SimpleNamespace(message=mensagem)])

    import openai

    monkeypatch.setattr(openai, "OpenAI", OpenAIFalso)
    monkeypatch.setattr(llm, "PROVEDOR", "openai")
    monkeypatch.setattr(llm, "_cliente", None)
    monkeypatch.delenv("LLM_API_KEY", raising=False)
    monkeypatch.setenv("OPENAI_API_KEY", "sk-teste")
    monkeypatch.setenv("LLM_BASE_URL", "https://api.openai.com/v1")
    assert llm.completar("oi") == "ok"
    assert capturado == {"base_url": "https://api.openai.com/v1", "api_key": "sk-teste"}


def test_provedor_desconhecido_e_erro_explicito(monkeypatch):
    monkeypatch.setattr(llm, "PROVEDOR", "inexistente")
    with pytest.raises(ValueError, match="inexistente"):
        llm.completar("oi")


def test_openai_envia_temperatura_seed_e_limite(monkeypatch):
    chamadas = []

    class Falso:
        chat = None

        def create(self, **kwargs):
            chamadas.append(kwargs)
            return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=None))])

    falso = Falso()
    falso.chat = SimpleNamespace(completions=falso)
    monkeypatch.setattr(llm, "PROVEDOR", "openai")
    monkeypatch.setattr(llm, "MODELO", "qwen2.5:3b")
    monkeypatch.setattr(llm, "_cliente", falso)
    monkeypatch.delenv("LLM_SEED", raising=False)
    assert llm.completar("oi", max_tokens=30) == ""  # conteúdo nulo vira texto vazio
    assert chamadas[0]["temperature"] == 0.0
    assert chamadas[0]["seed"] == 42
    assert chamadas[0]["max_tokens"] == 30


def test_bedrock_usa_o_converse(monkeypatch):
    chamadas = []

    class Falso:
        def converse(self, **kwargs):
            chamadas.append(kwargs)
            return {"output": {"message": {"content": [{"text": "ok"}]}}}

    monkeypatch.setattr(llm, "PROVEDOR", "bedrock")
    monkeypatch.setattr(llm, "MODELO", "amazon.nova-micro-v1:0")
    monkeypatch.setattr(llm, "_cliente", Falso())
    assert llm.completar("oi", max_tokens=160) == "ok"
    assert chamadas[0]["modelId"] == "amazon.nova-micro-v1:0"
    assert chamadas[0]["inferenceConfig"] == {"temperature": 0.0, "maxTokens": 160}


@pytest.mark.parametrize(
    ("chamado", "esperada"),
    [
        ("o rastreio não atualiza", "entrega"),
        ("o produto veio com defeito", "divergente_defeito"),
        ("o vendedor pediu pix por fora", "fraude_vendedor"),
        ("acho que a bolsa é réplica", "falsificado"),
        ("estão vendendo remédio sem receita", "artigo_proibido"),
        ("me arrependi e quero devolver", "devolucao_ressarcimento"),
        ("bom dia", "entrega"),  # sem palavra-chave, o simulado cai no padrão
    ],
)
def test_simulado_roteia_por_palavra_chave(monkeypatch, chamado, esperada):
    monkeypatch.setattr(llm, "PROVEDOR", "simulado")
    saida = llm.completar(f"Responda APENAS com JSON\n\nChamado: {chamado}")
    assert saida == '{"categoria": "' + esperada + '"}'


def test_simulado_sem_politica_encaminha_para_humano(monkeypatch):
    monkeypatch.setattr(llm, "PROVEDOR", "simulado")
    assert "atendente humano" in llm.completar("um prompt que não é do roteador nem do especialista")
