"""API do agente — é o que vai para o Azure Web Apps (Aula 6).

uvicorn app:app --reload            (de dentro de agente/)
POST /chamado {"texto": "..."}
"""

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

import atendimento
import llm

app = FastAPI(title="Atendimento Quantum Commerce")


class Chamado(BaseModel):
    texto: str


@app.get("/")
def saude() -> dict:
    modelo = f"{llm.PROVEDOR}:{llm.MODELO}"
    return {"status": "ok", "prompt_versao": atendimento.PROMPT_VERSAO, "modelo": modelo}


@app.post("/chamado")
def chamado(dados: Chamado) -> dict:
    try:
        return atendimento.atender(dados.texto)
    except Exception as erro:  # falha do LLM vira 502 com o motivo, como no handler do Lambda
        raise HTTPException(502, f"falha ao atender: {type(erro).__name__}: {erro}") from erro
