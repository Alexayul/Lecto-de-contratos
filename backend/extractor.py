import fitz  # PyMuPDF
import docx
import numpy as np
import easyocr
from pathlib import Path

_reader = None

def _get_reader():
    global _reader
    if _reader is None:
        _reader = easyocr.Reader(["es", "en"], gpu=False)
    return _reader


def extraer_texto(ruta: str, extension: str) -> str:
    """Extrae texto plano de PDF, DOCX, TXT o IMAGEN."""
    ext = extension.lower()

    if ext == ".pdf":
        return _extraer_pdf(ruta)
    elif ext == ".docx":
        return _extraer_docx(ruta)
    elif ext == ".txt":
        return Path(ruta).read_text(encoding="utf-8", errors="ignore")
    elif ext in (".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tiff", ".tif"):
        return _extraer_imagen(ruta)
    else:
        raise ValueError(f"Extensión no soportada: {ext}")


def _extraer_pdf(ruta: str) -> str:
    texto_paginas = []
    doc = fitz.open(ruta)
    for pagina in doc:
        texto = pagina.get_text("text")
        if texto.strip():
            texto_paginas.append(texto)
    doc.close()
    return "\n\n".join(texto_paginas)


def _extraer_docx(ruta: str) -> str:
    doc = docx.Document(ruta)
    parrafos = []
    for p in doc.paragraphs:
        if p.text.strip():
            parrafos.append(p.text.strip())
    # Incluir texto de tablas
    for tabla in doc.tables:
        for fila in tabla.rows:
            celda_texts = [c.text.strip() for c in fila.cells if c.text.strip()]
            if celda_texts:
                parrafos.append(" | ".join(celda_texts))
    return "\n\n".join(parrafos)


def dividir_en_chunks(texto: str, max_tokens: int = 1500, overlap: int = 200) -> list[str]:
    """Divide el texto en fragmentos con solapamiento para contexto."""
    palabras = texto.split()
    chunks = []
    inicio = 0
    while inicio < len(palabras):
        fin = min(inicio + max_tokens, len(palabras))
        chunk = " ".join(palabras[inicio:fin])
        chunks.append(chunk)
        if fin == len(palabras):
            break
        inicio = fin - overlap
    return chunks


def _extraer_imagen(ruta: str) -> str:
    reader = _get_reader()
    resultados = reader.readtext(ruta, detail=0, paragraph=True, rotation_info=[90, 180, 270])
    if not resultados:
        return ""
    if isinstance(resultados[0], str):
        return "\n\n".join(resultados)
    return "\n\n".join(r[1] if isinstance(r, (list, tuple)) else str(r) for r in resultados)
