"""Regenera docs/CONTEXTO_GUIONES_IA.md a partir del catálogo actual (recursos/manifest.json)."""
import sys, os
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
import guion_schema
out = os.path.join(RAIZ, 'docs', 'CONTEXTO_GUIONES_IA.md')
cab = ("<!-- Archivo generado automáticamente por herramientas/generar_contexto.py. No lo edites a mano. -->\n"
       "<!-- Cómo usarlo: copia TODO este texto en ChatGPT, Gemini, Claude… y debajo escribe tu idea de vídeo. -->\n\n")
open(out, 'w', encoding='utf-8').write(cab + guion_schema.contexto_ia())
print(f"▶ Contexto para IA actualizado: docs/CONTEXTO_GUIONES_IA.md ({len(guion_schema.ASSETS)} assets)")
