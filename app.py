from pathlib import Path
from typing import Dict, List
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, HTMLResponse
from pydantic import BaseModel

from exporter import gerar_planilha
from extractor import extrair_ficha, listar_arquivos_pasta
from validator import validar_ficha

BASE_DIR = Path(__file__).resolve().parent
PASTA_ENTRADA_PADRAO = BASE_DIR / "fichas_entrada"
PASTA_SAIDA_PADRAO = BASE_DIR / "planilhas_geradas"
PASTA_ENTRADA_PADRAO.mkdir(exist_ok=True)
PASTA_SAIDA_PADRAO.mkdir(exist_ok=True)

app = FastAPI(title="Validador de Fichas - Processo Seletivo")


class AnalisarRequest(BaseModel):
    pasta: str = str(PASTA_ENTRADA_PADRAO)


class GerarPlanilhaRequest(BaseModel):
    fichas: List[Dict[str, str]]


@app.get("/", response_class=HTMLResponse)
def index():
    html_path = BASE_DIR / "static" / "index.html"
    return html_path.read_text(encoding="utf-8")


@app.post("/api/analisar")
def analisar_pasta(req: AnalisarRequest):
    pasta = Path(req.pasta.strip() or str(PASTA_ENTRADA_PADRAO))
    if not pasta.exists() or not pasta.is_dir():
        raise HTTPException(status_code=400, detail=f"Pasta não encontrada: {pasta}")

    arquivos = listar_arquivos_pasta(pasta)
    resultados = []
    for arq in arquivos:
        extraido = extrair_ficha(arq)
        valido, erros, normalizados = validar_ficha(extraido["dados"])
        resultados.append(
            {
                "arquivo": extraido["arquivo"],
                "valido": valido,
                "erros": erros,
                "aviso": extraido["aviso"],
                "dados": normalizados,
            }
        )

    return {
        "pasta": str(pasta),
        "total": len(resultados),
        "validas": sum(1 for r in resultados if r["valido"]),
        "com_erro": sum(1 for r in resultados if not r["valido"]),
        "fichas": resultados,
    }


@app.post("/api/gerar-planilha")
def api_gerar_planilha(req: GerarPlanilhaRequest):
    if not req.fichas:
        raise HTTPException(status_code=400, detail="Nenhuma ficha para exportar.")

    fichas_validadas = []
    for f in req.fichas:
        _, _, normalizados = validar_ficha(f)
        fichas_validadas.append(normalizados)

    arquivo = gerar_planilha(fichas_validadas, PASTA_SAIDA_PADRAO)
    return FileResponse(
        path=str(arquivo),
        filename=arquivo.name,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
