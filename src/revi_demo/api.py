from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request

from revi_demo.config import Settings
from revi_demo.extraction import TablaInvalida
from revi_demo.graph import build_review_graph
from revi_demo.llm import LLMBackend, build_llm
from revi_demo.models import DocumentoExpediente, RevisionResponse


def create_app(llm: LLMBackend | None = None) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        backend = llm or build_llm(Settings.from_env().llm_model)
        app.state.llm_name = backend.name
        app.state.graph = build_review_graph(backend)  # se compila una sola vez
        yield

    app = FastAPI(title="Revi demo: revisor OGUC 4.1.1", version="0.1.0", lifespan=lifespan)

    @app.get("/salud")
    def salud(request: Request) -> dict[str, str]:
        return {"estado": "ok", "modo_llm": request.app.state.llm_name}

    @app.post("/revisiones")
    def revisar(documento: DocumentoExpediente, request: Request) -> RevisionResponse:
        # Endpoint síncrono: FastAPI lo corre en un threadpool, así las llamadas al LLM no bloquean el loop.
        try:
            state = request.app.state.graph.invoke({"documento": documento})
        except TablaInvalida as error:
            raise HTTPException(status_code=422, detail=str(error)) from error
        return RevisionResponse(
            modo_llm=request.app.state.llm_name,
            recintos=state["recintos"],
            hallazgos=state["hallazgos"],
            acta=state["acta"],
        )

    return app


app = create_app()
