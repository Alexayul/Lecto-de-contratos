import re
import json
import requests
from extractor import dividir_en_chunks

PAIS = "Bolivia"

# Marco legal boliviano real y exclusivo para el análisis
MARCO_LEGAL = """LEYES QUE REGULAN EL ALQUILER EN BOLIVIA:
1. Ley del Inquilinato (1959): Regula los derechos y obligaciones básicas del inquilino y del propietario. Prohíbe desalojos arbitrarios y protege el depósito en garantía.
2. Código Procesal Civil (Ley N° 439): Regula los procedimientos legales para el desalojo, demandas por incumplimiento de contrato y la resolución de conflictos.
3. Ley N° 1342 (Excepcional de Arrendamientos): Establece que el propietario NO puede incrementar el precio del alquiler más de una vez por año, prohíbe penalizaciones sobre el depósito sin una causa probada judicialmente, y garantiza al inquilino la devolución de su garantía en un plazo máximo de 30 días después de desocupar el inmueble."""

# ─────────────────────────────────────────────────────────────────────────────
# SEÑALES LÉXICAS — Búsqueda por cadenas simples con normalización de acentos
# ─────────────────────────────────────────────────────────────────────────────

SENALES = {
    "ambiguedad": [
        "criterio del arrendador","criterio del propietario","criterio del dueño",
        "según corresponda","según proceda","según su juicio","según estime",
        "uso adecuado","uso inadecuado","uso correcto","uso indebido","buen uso",
        "deterioro anormal","deterioro excesivo","desgaste anormal","desgaste excesivo",
        "condiciones adecuadas","condiciones apropiadas","condiciones razonables",
        "condiciones aceptables","buen estado","buenas condiciones","perfectas condiciones",
        "de forma razonable","de manera apropiada","de modo adecuado",
        "a satisfacción del arrendador","a satisfacción del propietario",
        "cuando se considere necesario","cuando estime conveniente","cuando lo estime",
        "a su sola discreción","a discreción","a su criterio",
        "según su criterio","según su parecer","según su evaluación",
        "estado óptimo","condición óptima","como fue entregado",
    ],
    "asimetria": [
        "arrendador podrá modificar","propietario podrá modificar","dueño podrá modificar",
        "arrendador podrá cambiar","propietario podrá cambiar",
        "arrendador podrá alterar","podrá ajustar el monto",
        "sin necesidad de justificación","sin necesidad de notificación previa",
        "sin necesidad de explicación","sin previo aviso","sin notificación",
        "acepta irrevocablemente","unilateralmente",
        "a sola discreción del arrendador","a sola discreción del propietario",
        "podrá rescindir en cualquier momento","podrá terminar en cualquier momento",
        "podrá resolver el contrato cuando","sin derecho a indemnización",
        "sin derecho a compensación","sin derecho a reembolso",
        "el inquilino no podrá ceder","el arrendatario no podrá ceder",
        "queda prohibido subarrendar","no podrá subarrendar",
        "el arrendador se reserva el derecho","el propietario se reserva",
        "multa de un mes","multa de dos meses","multa de tres meses","multa de un alquiler",
        "penalización de un mes","penalización equivalente a",
        "responsable de todos los gastos","todos los gastos a cargo del inquilino",
        "gastos a cargo del inquilino","el inquilino asumirá todos",
    ],
    "temporal": [
        "renovará automáticamente","renovación automática","prórroga automática",
        "prórroga tácita","tácitamente renovado","prorrogado automáticamente",
        "continuará vigente indefinidamente","por igual período","por períodos iguales",
        "hasta nuevo aviso","a la brevedad posible","a la brevedad",
        "en tiempo razonable","en tiempo prudente","en plazo razonable","plazo prudente",
        "anticipación suficiente","con la debida anticipación","debida anticipación",
        "sin fecha determinada","cuando las circunstancias permitan",
        "según disponibilidad","en el plazo que se determine",
        "dentro de un plazo prudente","dentro de un plazo razonable",
        "cuando sea posible","en el momento oportuno",
    ],
    "renuncia": [
        "renuncia expresamente","renuncia irrevocablemente","renuncia anticipadamente",
        "renuncia a reclamar","renuncia a cualquier derecho","renuncia a todo derecho",
        "renuncia al derecho de retención","renuncia a la preferencia",
        "sin posibilidad de reclamo","sin posibilidad de reclamación","sin posibilidad de impugnación",
        "no podrá impugnar","no podrá reclamar","no podrá objetar","no podrá cuestionar",
        "acepta el estado actual","acepta las condiciones actuales",
        "declara conocer y aceptar","declara aceptar expresamente",
        "no tendrá derecho a","sin derecho a reclamar",
        "renuncia a toda acción legal","condiciones preexistentes al contrato",
        "preexistentes al contrato","de pleno derecho y sin necesidad",
        "exime de responsabilidad","libera de toda responsabilidad",
    ],
    "apertura": [
        "y demás que correspondan","y otros que correspondan","y todo lo que corresponda",
        "entre otras obligaciones","entre otras responsabilidades","entre otros gastos",
        "cuando lo estime conveniente","cuando lo considere necesario","cuando lo decida",
        "según lo determine el arrendador","según lo establezca el arrendador",
        "u otras causas justificadas","cualquier otro gasto","cualquier gasto adicional",
        "todos los gastos que se generen","todo lo que se derive","y demás gastos",
        "demás servicios que correspondan","se hará cargo de cualquier",
        "se hará cargo de todo","incluyendo pero sin limitarse",
        "cualesquiera otros gastos","normas que el arrendador establezca",
        "podrá imponer otras condiciones","gastos adicionales que correspondan",
        "y todo gasto","gastos no previstos","otros gastos que surjan",
    ],
    "penalizacion_bolivia": [
        "pierde el depósito","pierde la garantía","perderá el depósito",
        "perderá la garantía","no devolución del depósito","no se devolverá el depósito",
        "depósito no será devuelto","garantía no será devuelta",
        "doble alquiler como penalización","doble alquiler de penalización",
        "cobro de meses adicionales","alquiler como multa","alquiler adicional como sanción",
        "sin devolución de garantía","sin devolución del depósito",
        "retención del depósito","retención de la garantía",
        "penalización sobre el depósito","descuento del depósito sin",
        "incremento del alquiler en cualquier momento","aumento sin límite",
        "aumento mensual","incremento mensual del alquiler",
    ],
}

NOMBRES_CRITERIO = {
    "ambiguedad":           "Ambigüedad lingüística",
    "asimetria":            "Asimetría de obligaciones",
    "temporal":             "Imprecisión temporal / Renovación abusiva",
    "renuncia":             "Renuncia de derechos del inquilino",
    "apertura":             "Lenguaje excesivamente amplio",
    "penalizacion_bolivia": "Penalización abusiva (Ley N° 1342 Bolivia)",
}

NIVEL_DEFAULT = {
    "ambiguedad":           "medio",
    "asimetria":            "alto",
    "temporal":             "alto",
    "renuncia":             "alto",
    "apertura":             "medio",
    "penalizacion_bolivia": "alto",
}


def normalizar(texto: str) -> str:
    t = texto.lower()
    for a, b in [('á','a'),('é','e'),('í','i'),('ó','o'),('ú','u'),('ü','u'),('ñ','n'),
                 ('Á','a'),('É','e'),('Í','i'),('Ó','o'),('Ú','u'),('Ü','u'),('Ñ','n')]:
        t = t.replace(a, b)
    return t


def escanear_senales(texto: str) -> list[dict]:
    texto_norm = normalizar(texto)
    senales_norm = {c: [normalizar(s) for s in lista] for c, lista in SENALES.items()}

    unidades = re.split(r'\n+', texto)
    clausulas = []
    for u in unidades:
        partes = re.split(r'(?=\b(?:cl[aá]usula|art[íi]culo|numeral|inciso|punto)\s+\w)', u, flags=re.IGNORECASE)
        clausulas.extend(partes)

    fragmentos = []
    vistos = set()

    for cl in clausulas:
        cl = cl.strip()
        if len(cl) < 20:
            continue
        cl_norm = normalizar(cl)

        for criterio, senales in senales_norm.items():
            for i, senal in enumerate(senales):
                if senal in cl_norm:
                    clave = cl_norm[:100]
                    if clave not in vistos:
                        vistos.add(clave)
                        fragmentos.append({
                            "texto": cl[:800],
                            "criterio_sospechoso": criterio,
                            "senal_detectada": SENALES[criterio][i],
                        })
                    break

    return fragmentos


# ─────────────────────────────────────────────────────────────────────────────
# PROMPTS — Adaptados a Español Latinoamericano y normativa exclusiva de Bolivia
# ─────────────────────────────────────────────────────────────────────────────

PROMPT_SISTEMA = f"""Usted es un abogado especialista en alquileres en Bolivia que ayuda a inquilinos particulares a comprender contratos de vivienda.

{MARCO_LEGAL}

Su misión única: detectar cláusulas que PERJUDICAN AL INQUILINO y calificarlas estrictamente bajo estas tres leyes mencionadas. No use leyes de otros países ni conceptos de España.

CRITERIOS DE NIVEL — Siga estas reglas estrictas:

NIVEL ALTO (Úselo cuando):
- El inquilino pueda perder el depósito en garantía total o parcialmente sin un proceso legal previo.
- El propietario pueda subir el precio del alquiler de manera unilateral o más de una vez al año (Viola Ley N° 1342).
- El contrato se renueve automáticamente sin un aviso previo por escrito de al menos 30 días.
- El inquilino renuncie a derechos básicos que la Ley del Inquilinato de 1959 le garantiza.
- El propietario pretenda desalojar al inquilino sin cumplir con el proceso civil formal de la Ley N° 439.

NIVEL MEDIO (Úselo cuando):
- Existan términos vagos que el propietario pueda interpretar a su favor en caso de reclamos.
- El propietario tenga beneficios exagerados que el inquilino no comparte (pero que no rompen directamente la ley).
- Las obligaciones de mantenimiento y reparaciones no estén divididas con claridad.

NIVEL BAJO (Úselo cuando):
- Sean problemas menores de redacción que confunden pero no generan un peligro económico real para el inquilino.

No marque como riesgosa una cláusula que sea completamente justa, estándar y legal en Bolivia."""

PROMPT_CLAUSULA = """Analice la siguiente cláusula de un contrato de alquiler en Bolivia y evalúe si vulnera o perjudica los derechos del inquilino según la Ley del Inquilinato (1959), Código Procesal Civil (Ley N° 439) o Ley N° 1342.

CLÁUSULA DEL CONTRATO:
"{clausula}"

SEÑAL PRE-DETECTADA: "{senal}"
CRITERIO A EVALUAR: {criterio}

REGLAS DE EVALUACIÓN:
- nivel alto: Implica pérdida económica directa (retención de garantía ilegal, multas excesivas) o desalojo arbitrario sin debido proceso legal.
- nivel medio: Ventaja injusta para el propietario que altera el equilibrio del contrato pero puede ser sujeta a negociación.
- nivel bajo: Ambigüedades de redacción menores que dificultan la lectura pero no suponen un riesgo directo inmediato.

Devuelva un objeto JSON estructurado exactamente con los siguientes campos obligatorios:
{{
  "es_riesgosa": true o false (coloque true si perjudica al inquilino, de lo contrario false),
  "criterio": "{criterio}",
  "nivel": "alto" o "medio" o "bajo" (o null si es_riesgosa es false),
  "explicacion": "Breve explicación de 2 oraciones detallando qué derecho boliviano se vulnera o qué puede perder el inquilino.",
  "fragmento_clave": "Copie de 5 a 12 palabras textuales de la cláusula donde reside el peligro principal",
  "pregunta_negociacion": "Una pregunta directa e inteligente para plantearle al propietario antes de firmar.",
  "ley_violada": "Indique cuál de las 3 leyes bolivianas vigentes se está vulnerando (o null si no aplica directamente)"
}}"""

PROMPT_ANALISIS_GENERAL = """Usted es un experto legal en materia de arrendamientos en Bolivia. Analice el fragmento de contrato proporcionado para identificar abusos contractuales, cláusulas abusivas o riesgos de pérdida de derechos.

{MARCO_LEGAL}

FRAGMENTO DEL CONTRATO A EVALUAR:
{chunk}

Genere un reporte detallado en formato JSON que contenga un arreglo con los hallazgos perjudiciales encontrados. Use la siguiente estructura exacta:
{{
  "clausulas_riesgosas": [
    {{
      "texto": "Texto completo o fragmento de la cláusula analizada",
      "criterio": "Nombre del criterio (Ambigüedad, Asimetría, Imprecisión temporal, Renuncia de derechos, Lenguaje amplio o Penalización)",
      "nivel": "alto" o "medio" o "bajo",
      "explicacion": "Explicación concreta de la vulneración bajo la ley boliviana.",
      "fragmento_clave": "Las palabras exactas que generan el riesgo contractual",
      "pregunta_negociacion": "Pregunta clara para proponer una redacción alternativa al propietario",
      "ley_violada": "Ley del Inquilinato 1959 o Ley 439 o Ley 1342 o null"
    }}
  ]
}}
Si no identifica ningún riesgo, devuelva el arreglo vacío: {{"clausulas_riesgosas": []}}"""

PROMPT_RESUMEN = f"""Usted es un asesor legal boliviano. Redacte un resumen del contrato analizado.

{MARCO_LEGAL}

TEXTO DEL CONTRATO (Muestra):
{{texto_parcial}}

Genere un resumen ejecutivo. Responda ÚNICAMENTE con este JSON exacto, no agregue explicaciones fuera del JSON:
{{"resumen_ejecutivo": "Describa brevemente el contrato de forma clara. Máximo 4 oraciones.", "advertencia_final": "Recuerde que este análisis es una guía orientativa basada en las leyes de Bolivia."}}"""

PROMPT_NIVEL_RIESGO = """Tomando en cuenta estas {n_alertas} alertas detectadas en el contrato de alquiler en Bolivia, determine el nivel de riesgo global para el inquilino.

ALERTAS:
{alertas_resumen}

Responda ÚNICAMENTE con este JSON exacto:
{{"nivel_riesgo_global": "bajo|medio|alto", "justificacion_nivel": "Una oración clara que explique el nivel, el número de alertas graves encontradas y qué leyes bolivianas están en juego.", "preguntas_negociacion": ["Pregunta 1 específica para el propietario antes de firmar", "Pregunta 2", "Pregunta 3"]}}"""


# ─────────────────────────────────────────────────────────────────────────────
# LLM — Ollama Local 
# ─────────────────────────────────────────────────────────────────────────────

def llamar_llm(prompt: str, sistema: str = PROMPT_SISTEMA) -> str:
    try:
        resp = requests.post(
            "http://localhost:11434/api/chat",
            json={
                "model": "mistral",
                "messages": [
                    {"role": "system", "content": sistema},
                    {"role": "user",   "content": prompt},
                ],
                "stream": False,
                "options": {"temperature": 0.0, "top_p": 0.95, "repeat_penalty": 1.1},
            },
            timeout=120,
        )
        if resp.status_code == 200:
            return resp.json()["message"]["content"]
    except Exception as e:
        raise RuntimeError(f"Error de conexión con Ollama local: {e}")

    raise RuntimeError("No se obtuvo respuesta de Ollama local. Asegúrese de que el servicio esté corriendo.")


def parsear_json_seguro(texto: str) -> dict:
    texto = texto.strip()
    texto = re.sub(r"```json\s*", "", texto)
    texto = re.sub(r"```\s*", "", texto)
    match = re.search(r'\{.*\}', texto, re.DOTALL)
    if match:
        candidato = match.group()
        try:
            return json.loads(candidato)
        except json.JSONDecodeError:
            pass
        try:
            return json.loads(candidato.replace("'", '"'))
        except Exception:
            pass
        depth = 0
        end = 0
        for i, ch in enumerate(candidato):
            if ch == '{': depth += 1
            elif ch == '}':
                depth -= 1
                if depth == 0:
                    end = i + 1
                    break
        try:
            return json.loads(candidato[:end])
        except Exception:
            pass
    return {}


def corregir_nivel(nivel: str, criterio_key: str) -> str:
    nivel_limpio = str(nivel).lower().strip()
    if nivel_limpio in ("alto", "medio", "bajo"):
        return nivel_limpio
    return NIVEL_DEFAULT.get(criterio_key, "medio")


# ─────────────────────────────────────────────────────────────────────────────
# PIPELINE PRINCIPAL OPTIMIZADO
# ─────────────────────────────────────────────────────────────────────────────

def analizar_contrato(texto: str, pais: str = "Bolivia", progress_callback=None) -> dict:

    def prog(clausulas: int, hallazgos: int, paso: str):
        if progress_callback:
            progress_callback(clausulas, hallazgos, paso)

    alertas = []
    clausulas_analizadas = 0
    textos_vistos = set()

    # ── CAPA 1: Escaneo léxico estricto ──────────────────────────────────────
    candidatos = escanear_senales(texto)
    prog(0, 0, f"Escaneo inicial: {len(candidatos)} señales encontradas por palabras clave")

    # Procesar candidatos léxicos detectados
    for i, cand in enumerate(candidatos[:25]):
        clausulas_analizadas += 1
        criterio_key = cand["criterio_sospechoso"]
        nombre = NOMBRES_CRITERIO.get(criterio_key, criterio_key)
        prog(clausulas_analizadas, len(alertas),
             f"Revisando candidato {i+1}/{min(len(candidatos),25)}: «{cand['senal_detectada']}»")

        prompt = PROMPT_CLAUSULA.format(
            clausula=cand["texto"],
            senal=cand["senal_detectada"],
            criterio=nombre,
        )
        try:
            resp = llamar_llm(prompt)
            res = parsear_json_seguro(resp)
            clave = cand["texto"][:80]
            if res.get("es_riesgosa") and clave not in textos_vistos:
                textos_vistos.add(clave)
                nivel = corregir_nivel(res.get("nivel", ""), criterio_key)
                alertas.append({
                    "clausula_original":   cand["texto"],
                    "criterio":            res.get("criterio", nombre),
                    "nivel":               nivel,
                    "explicacion":         res.get("explicacion", ""),
                    "fragmento_clave":     res.get("fragmento_clave", ""),
                    "pregunta_negociacion":res.get("pregunta_negociacion", ""),
                    "ley_violada":         res.get("ley_violada", None),
                })
                prog(clausulas_analizadas, len(alertas),
                     f"⚠ Alerta encontrada [{nivel.upper()}]: {nombre}")
        except Exception:
            continue

    # ── CAPA 2: Escaneo de Cobertura Total (Para no perder ninguna cláusula) ──
    # Si Ollama omitió cláusulas porque el chunk era gigante o no tenían palabras clave,
    # segmentamos de forma limpia por saltos de párrafo o identificadores de cláusulas jurídicas.
    
    prog(clausulas_analizadas, len(alertas), "Fase de cobertura completa: Buscando cláusulas omitidas...")
    
    # Separación explícita por estructuras de contratos standard
    bloques_crudos = re.split(r'(?=\b(?:cl[aá]usula|art[íi]culo|numeral|inciso|punto|primera|segunda|tercera|cuarta|quinta|sexta|septima|octava|novena|decima)\b)', texto, flags=re.IGNORECASE)
    
    # Limpiamos fragmentos inservibles o excesivamente cortos
    clausulas_individuales = [b.strip() for b in bloques_crudos if len(b.strip()) > 40]
    
    # Si la división jurídica no funcionó de forma óptima, usamos líneas estructuradas
    if len(clausulas_individuales) <= 1:
        clausulas_individuales = [p.strip() for p in texto.split('\n\n') if len(p.strip()) > 40]

    total_individuales = len(clausulas_individuales)
    prog(clausulas_analizadas, len(alertas), f"Se identificaron {total_individuales} cláusulas estructurales para verificación profunda.")

    for i, cl_texto in enumerate(clausulas_individuales):
        clave_bloque = cl_texto[:80]
        # Si ya la analizamos y marcamos en el escaneo léxico, no duplicamos esfuerzo con el LLM
        if clave_bloque in textos_vistos:
            continue
            
        clausulas_analizadas += 1
        prog(clausulas_analizadas, len(alertas), f"Analizando de forma profunda cláusula {i+1}/{total_individuales}...")
        
        # Le enviamos la cláusula suelta al prompt general especializado en chunks individuales
        try:
            resp = llamar_llm(PROMPT_ANALISIS_GENERAL.format(chunk=cl_texto))
            res = parsear_json_seguro(resp)
            
            for c in res.get("clausulas_riesgosas", []):
                clave_alerta = c.get("texto", "")[:80]
                if clave_alerta and clave_alerta not in textos_vistos and len(c.get("texto","")) > 15:
                    textos_vistos.add(clave_alerta)
                    nivel = corregir_nivel(c.get("nivel",""), "asimetria")
                    alertas.append({
                        "clausula_original":    c.get("texto", cl_texto),
                        "criterio":             c.get("criterio", "Cláusula observada de forma directa"),
                        "nivel":                nivel,
                        "explicacion":          c.get("explicacion", ""),
                        "fragmento_clave":      c.get("fragmento_clave", ""),
                        "pregunta_negociacion": c.get("pregunta_negociacion", ""),
                        "ley_violada":          c.get("ley_violada", None),
                    })
                    prog(clausulas_analizadas, len(alertas),
                         f"⚠ Alerta encontrada [{nivel.upper()}]: {c.get('criterio','')}")
        except Exception:
            continue

    # ── RESUMEN EJECUTIVO (Mitigación de errores de parsing de claves) ──────
    prog(clausulas_analizadas, len(alertas), "Armando el resumen general del contrato...")
    resumen_ej = "Análisis completado. Contrato de arrendamiento sujeto a las regulaciones del Estado Plurinacional de Bolivia."
    advertencia = "Este análisis es una guía basada en la Ley del Inquilinato (1959), Ley N° 439 y Ley N° 1342 de Bolivia. No reemplaza la opinión de un profesional del derecho."
    
    try:
        prompt_res = PROMPT_RESUMEN.format(texto_parcial=texto[:3000])
        resp_res = llamar_llm(prompt_res)
        datos_res = parsear_json_seguro(resp_res)
        
        # Tolerancia ante cambios de nombres por parte de Ollama
        resumen_ej = datos_res.get("resumen_ejecutivo") or datos_res.get("resumen") or datos_res.get("texto") or resumen_ej
        advertencia = datos_res.get("advertencia_final") or datos_res.get("advertencia") or advertencia
    except Exception:
        pass

    # ── DETERMINACIÓN DEL RIESGO GLOBAL ─────────────────────────────────────
    prog(clausulas_analizadas, len(alertas), "Calculando el nivel de riesgo global...")
    nivel_global = "alto" if sum(1 for a in alertas if a["nivel"]=="alto") >= 2 else \
                   "medio" if alertas else "bajo"
    justificacion = f"Se detectaron {len(alertas)} alertas en total ({sum(1 for a in alertas if a['nivel']=='alto')} de riesgo alto, {sum(1 for a in alertas if a['nivel']=='medio')} de riesgo medio)."
    preguntas = []

    try:
        alertas_resumen = [
            {"criterio": a["criterio"], "nivel": a["nivel"], "fragmento": a["fragmento_clave"]}
            for a in alertas[:10]
        ]
        prompt_nivel = PROMPT_NIVEL_RIESGO.format(
            n_alertas=len(alertas),
            alertas_resumen=json.dumps(alertas_resumen, ensure_ascii=False),
        )
        resp_nivel = llamar_llm(prompt_nivel)
        datos_nivel = parsear_json_seguro(resp_nivel)
        if datos_nivel.get("nivel_riesgo_global"):
            nivel_global = datos_nivel["nivel_riesgo_global"].lower()
        if datos_nivel.get("justificacion_nivel"):
            justificacion = datos_nivel["justificacion_nivel"]
        if datos_nivel.get("preguntas_negociacion"):
            preguntas = datos_nivel["preguntas_negociacion"]
    except Exception:
        pass

    orden = {"alto": 0, "medio": 1, "bajo": 2}
    alertas.sort(key=lambda x: orden.get(x.get("nivel","bajo"), 2))

    prog(clausulas_analizadas, len(alertas), "✓ Análisis completado con éxito")

    return {
        "alertas":             alertas,
        "total_alertas":       len(alertas),
        "clausulas_analizadas":clausulas_analizadas,
        "resumen": {
            "resumen_ejecutivo":   resumen_ej,
            "nivel_riesgo_global": nivel_global,
            "justificacion_nivel": justificacion,
            "preguntas_negociacion": preguntas,
            "advertencia_final":   advertencia,
        },
        "pais": PAIS,
    }