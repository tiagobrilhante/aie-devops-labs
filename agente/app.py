"""API do agente e front de consumo: é o que vai para o Azure Web Apps.

uvicorn app:app --reload            (de dentro de agente/)
GET  /          saúde: ambiente, commit, prompts e modelo no ar
GET  /front     página para abrir um chamado pelo navegador
POST /chamado   {"texto": "..."}
"""

from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

import atendimento
import config
import llm

app = FastAPI(title="Atendimento Quantum Commerce")
FRONT = Path(__file__).parent / "static" / "index.html"


class Chamado(BaseModel):
    texto: str = Field(max_length=2000)  # o front é público: texto enorme só gastaria tokens


@app.get("/")
def saude() -> dict:
    return {
        "status": "ok",
        "ambiente": config.ambiente(),
        "commit": config.commit(),
        "prompt_versao": config.versao_dos_prompts(),
        "modelo": f"{llm.PROVEDOR}:{llm.MODELO}",
        "multiagente_ativado": config.flag("multiagente_ativado"),
    }


@app.get("/front", include_in_schema=False)
def front() -> FileResponse:
    return FileResponse(FRONT, media_type="text/html")


@app.post("/chamado")
def chamado(dados: Chamado) -> dict:
    try:
        return atendimento.atender(dados.texto)
    except Exception as erro:  # falha do LLM vira 502 com o motivo, como no handler do Lambda
        raise HTTPException(502, f"falha ao atender: {type(erro).__name__}: {erro}") from erro
