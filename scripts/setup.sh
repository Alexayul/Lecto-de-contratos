#!/usr/bin/env bash
# ═══════════════════════════════════════════════════════
#  LexScan — Script de instalación y arranque completo
#  Ejecutar: bash setup.sh
# ═══════════════════════════════════════════════════════

set -e

RED='\033[0;31m'; GREEN='\033[0;32m'; YELLOW='\033[1;33m'
BLUE='\033[0;34m'; BOLD='\033[1m'; NC='\033[0m'

echo ""
echo -e "${BOLD}╔══════════════════════════════════════╗${NC}"
echo -e "${BOLD}║   LexScan — Lector de Contratos      ║${NC}"
echo -e "${BOLD}║   Instalación automática             ║${NC}"
echo -e "${BOLD}╚══════════════════════════════════════╝${NC}"
echo ""

# ── 1. Python ──────────────────────────────────────────
echo -e "${BLUE}[1/5]${NC} Verificando Python..."
if ! command -v python3 &>/dev/null; then
  echo -e "${RED}✗ Python 3 no encontrado. Instalalo desde https://python.org${NC}"
  exit 1
fi
PYVER=$(python3 -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")')
echo -e "${GREEN}✓ Python $PYVER${NC}"

# ── 2. Dependencias Python ─────────────────────────────
echo -e "${BLUE}[2/5]${NC} Instalando dependencias Python..."
cd "$(dirname "$0")/backend"
pip3 install -r requirements.txt -q --break-system-packages 2>/dev/null || pip3 install -r requirements.txt -q
echo -e "${GREEN}✓ Dependencias instaladas${NC}"

# ── 3. Ollama ──────────────────────────────────────────
echo -e "${BLUE}[3/5]${NC} Verificando Ollama..."
if ! command -v ollama &>/dev/null; then
  echo -e "${YELLOW}⚠ Ollama no instalado. Instalando...${NC}"
  if [[ "$OSTYPE" == "linux-gnu"* ]] || [[ "$OSTYPE" == "darwin"* ]]; then
    curl -fsSL https://ollama.com/install.sh | sh
  else
    echo -e "${YELLOW}⚠ Instalá Ollama manualmente desde https://ollama.com/download${NC}"
    echo -e "${YELLOW}  El sistema usará la API de Anthropic como respaldo si hay ANTHROPIC_API_KEY configurada.${NC}"
  fi
else
  echo -e "${GREEN}✓ Ollama $(ollama --version 2>/dev/null | head -1)${NC}"
fi

# ── 4. Modelo mistral ──────────────────────────────────
if command -v ollama &>/dev/null; then
  echo -e "${BLUE}[4/5]${NC} Descargando modelo mistral:7b (puede tardar ~5 min la primera vez)..."
  if ollama list 2>/dev/null | grep -q "mistral"; then
    echo -e "${GREEN}✓ mistral ya descargado${NC}"
  else
    ollama pull mistral
    echo -e "${GREEN}✓ mistral descargado${NC}"
  fi
  # Iniciar servidor Ollama en background si no está corriendo
  if ! curl -s http://localhost:11434/api/tags &>/dev/null; then
    echo -e "${BLUE}  Iniciando servidor Ollama...${NC}"
    ollama serve &>/dev/null &
    sleep 3
  fi
else
  echo -e "${YELLOW}[4/5] Saltando Ollama (no disponible)${NC}"
  echo -e "${YELLOW}  Asegurate de tener ANTHROPIC_API_KEY en tu entorno para usar el respaldo.${NC}"
fi

# ── 5. Arrancar backend ────────────────────────────────
echo -e "${BLUE}[5/5]${NC} Iniciando servidor API..."
echo ""
echo -e "${BOLD}════════════════════════════════════════${NC}"
echo -e "${GREEN}✓ Todo listo. LexScan está corriendo:${NC}"
echo ""
echo -e "  ${BOLD}Frontend:${NC}  Abrí el archivo ${BOLD}frontend/index.html${NC} en tu navegador"
echo -e "  ${BOLD}API:${NC}       http://localhost:8000"
echo -e "  ${BOLD}API Docs:${NC}  http://localhost:8000/docs"
echo ""
echo -e "${YELLOW}  Presioná Ctrl+C para detener el servidor.${NC}"
echo -e "${BOLD}════════════════════════════════════════${NC}"
echo ""

python3 -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload
