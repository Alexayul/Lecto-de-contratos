# LexScan — Lector de Contratos de Arrendamiento

Sistema de análisis de contratos con IA local (Ollama) que detecta cláusulas ambiguas,
asimétricas y riesgosas en contratos de arrendamiento.

---

## Instalación en un comando

### Linux / macOS
```bash
git clone https://github.com/tu-usuario/lexscan.git
cd lexscan
bash scripts/setup.sh
```

### Windows
Doble clic en `scripts/setup.bat`

---

## Qué hace el script de instalación

1. Verifica Python 3.9+
2. Instala dependencias Python (`fastapi`, `PyMuPDF`, `python-docx`, etc.)
3. Instala Ollama si no está presente
4. Descarga el modelo `mistral:7b` (~4 GB, solo la primera vez)
5. Inicia el servidor API en `http://localhost:8000`

---

## Uso

1. Ejecutá `setup.sh` (o `setup.bat` en Windows)
2. Abrí `frontend/index.html` en tu navegador
3. Subí un contrato en PDF, DOCX o TXT — o pegá el texto directamente
4. Seleccioná tu país
5. Hacé clic en **Analizar contrato**

---

## Estructura del proyecto

```
lexscan/
├── backend/
│   ├── main.py          # API FastAPI
│   ├── extractor.py     # Extracción de texto (PDF, DOCX, TXT)
│   ├── analizador.py    # Pipeline: regex → LLM → resumen
│   └── requirements.txt
├── frontend/
│   └── index.html       # Interfaz web completa (un solo archivo)
├── scripts/
│   ├── setup.sh         # Instalación Linux/macOS
│   └── setup.bat        # Instalación Windows
└── README.md
```

---

## Configuración avanzada

### Variable de entorno (respaldo sin Ollama)
Si no podés instalar Ollama, el sistema usa la API de Anthropic como respaldo:
```bash
export ANTHROPIC_API_KEY="tu_api_key_aqui"
```

### Cambiar modelo de Ollama
En `backend/analizador.py`, línea `"model": "mistral"`, podés usar:
- `mistral` — recomendado (balance velocidad/calidad, ~4 GB)
- `llama3` — mejor razonamiento, requiere ~8 GB RAM
- `phi3` — más liviano, para hardware limitado (~2 GB)

### Puerto personalizado
```bash
uvicorn main:app --host 0.0.0.0 --port 9000
```
Y actualizá `API_URL` en `frontend/index.html`.

---

## Criterios de detección

El sistema detecta 5 tipos de cláusulas problemáticas:

| Criterio | Descripción |
|---|---|
| Ambigüedad lingüística | Términos sin definir que el arrendador puede interpretar a su favor |
| Asimetría de obligaciones | Derechos y sanciones desiguales entre las partes |
| Imprecisión temporal | Plazos vagos o condiciones sin fecha concreta |
| Renuncia de derechos | El inquilino cede derechos sin que quede explícito |
| Apertura excesiva | Lenguaje tan amplio que permite al arrendador actuar sin límites |

---

## Requisitos de hardware

| Configuración | RAM mínima | Modelo |
|---|---|---|
| Básica | 8 GB | `phi3` o API Anthropic |
| Recomendada | 16 GB | `mistral:7b` |
| Óptima | 32 GB | `llama3:8b` |

---

## Advertencia legal

Este sistema es una herramienta de apoyo orientativa. No reemplaza la asesoría
de un abogado. Para contratos de alto valor o situaciones complejas,
consultá siempre a un profesional del derecho.
