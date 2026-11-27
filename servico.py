from fastapi import FastAPI, Query
from agente import executar

app = FastAPI(title="Análise de estoque", version="1.0")


@app.get("/analisar")
def analisar(pergunta: str = Query(min_length=1, max_length=400)):
    return executar(pergunta)
