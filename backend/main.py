from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, Response, StreamingResponse
import uvicorn, json, os, tempfile, asyncio, mimetypes
from pathlib import Path
from typing import Optional, List

from extractor import extraer_texto
from analizador import analizar_contrato

BASE_DIR = Path(__file__).resolve().parent
FRONTEND_DIR = BASE_DIR.parent / "frontend"

app = FastAPI(title="LexScan API — Bolivia", version="2.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def add_dev_cors_headers(request, call_next):
    """Keep local browser requests readable, even when the API returns an error."""
    origin = request.headers.get("origin")
    allow_origin = origin or "*"

    if request.method == "OPTIONS":
        response = Response(status_code=204)
    else:
        response = await call_next(request)

    response.headers["Access-Control-Allow-Origin"] = allow_origin
    response.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
    response.headers["Access-Control-Allow-Headers"] = (
        request.headers.get("access-control-request-headers") or "*"
    )
    response.headers["Vary"] = "Origin"
    return response


@app.get("/")
def root():
    return {"status": "ok", "pais": "Bolivia", "version": "2.0"}


@app.get("/app")
def app_frontend():
    return FileResponse(FRONTEND_DIR / "index.html")


@app.get("/favicon.ico")
def favicon():
    return Response(status_code=204)

@app.get("/health")
def health():
    import subprocess
    try:
        result = subprocess.run(["ollama", "list"], capture_output=True, timeout=5)
        ollama_ok = result.returncode == 0
    except:
        ollama_ok = False
    return {"status": "ok", "ollama": ollama_ok}


def _stream_analisis(texto: str):
    """Generador SSE que emite progreso en tiempo real."""
    eventos = []

    def callback(clausulas: int, hallazgos: int, paso: str):
        eventos.append({"clausulas": clausulas, "hallazgos": hallazgos, "paso": paso})

    import threading
    resultado_holder = {}
    error_holder = {}

    def correr():
        try:
            resultado_holder["data"] = analizar_contrato(texto, pais="Bolivia", progress_callback=callback)
        except Exception as e:
            error_holder["error"] = str(e)

    hilo = threading.Thread(target=correr)
    hilo.start()

    enviados = 0
    while hilo.is_alive() or enviados < len(eventos):
        # Vaciar cola de eventos acumulados
        while enviados < len(eventos):
            ev = eventos[enviados]
            yield f"data: {json.dumps({'tipo': 'progreso', **ev}, ensure_ascii=False)}\n\n"
            enviados += 1
        import time; time.sleep(0.3)

    if "error" in error_holder:
        yield f"data: {json.dumps({'tipo': 'error', 'mensaje': error_holder['error']})}\n\n"
    else:
        yield f"data: {json.dumps({'tipo': 'resultado', 'data': resultado_holder['data']}, ensure_ascii=False)}\n\n"


@app.post("/analizar-stream")
async def analizar_stream(body: dict):
    texto = body.get("texto", "").strip()
    if len(texto) < 100:
        raise HTTPException(400, "Texto demasiado corto.")
    return StreamingResponse(
        _stream_analisis(texto),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Methods": "POST, OPTIONS",
            "Access-Control-Allow-Headers": "Content-Type",
        },
    )


EXTENSIONES_PERMITIDAS = {".pdf", ".docx", ".txt", ".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tiff", ".tif"}


@app.post("/analizar-archivo-stream")
async def analizar_archivo_stream(archivos: List[UploadFile] = File(...)):
    if not archivos:
        raise HTTPException(400, "Debe enviar al menos un archivo.")

    textos_extraidos: list[str] = []

    for archivo in archivos:
        ext = Path(archivo.filename).suffix.lower()
        if ext not in EXTENSIONES_PERMITIDAS:
            raise HTTPException(400, f"Extensión no soportada: {ext}")
        with tempfile.NamedTemporaryFile(delete=False, suffix=ext) as tmp:
            contenido = await archivo.read()
            if len(contenido) > 10 * 1024 * 1024:
                raise HTTPException(400, f"Archivo muy grande: {archivo.filename}. Máximo 10MB por imagen.")
            tmp.write(contenido)
            tmp_path = tmp.name
        try:
            try:
                texto = extraer_texto(tmp_path, ext)
            except Exception as e:
                raise HTTPException(400, f"No se pudo leer {archivo.filename}: {e}")
            if len(texto.strip()) < 50:
                raise HTTPException(400, f"No se pudo extraer texto del archivo: {archivo.filename}")
            textos_extraidos.append(f"--- {archivo.filename} ---\n{texto}")
        finally:
            os.unlink(tmp_path)

    texto_combinado = "\n\n".join(textos_extraidos)

    return StreamingResponse(
        _stream_analisis(texto_combinado),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Methods": "POST, OPTIONS",
            "Access-Control-Allow-Headers": "Content-Type",
        },
    )

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8001, reload=True)
