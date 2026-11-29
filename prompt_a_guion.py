"""
OPCIONAL (necesita saldo en la API de Claude). Sin API: usa docs/CONTEXTO_GUIONES_IA.md con cualquier IA.

Prompt en lenguaje natural -> guion JSON válido para motor.py, usando la API de Claude.

Uso:
  export ANTHROPIC_API_KEY=...
  python prompt_a_guion.py "Gotita camina hasta la centrífuga, la abre y celebra" guiones/nuevo.json
  python motor.py guiones/nuevo.json render/nuevo.mp4
"""
import sys, os, json, re

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import guion_schema as motor   # catálogo y validador; no necesita Blender

MODEL = os.environ.get('MODELO', 'claude-sonnet-5-5')

SYSTEM = motor.contexto_ia()


def extract_json(text):
    m = re.search(r'\{.*\}', text, re.S)
    return json.loads(m.group(0))


def generar(prompt, intentos=3):
    import anthropic
    client = anthropic.Anthropic()
    msgs = [{"role": "user", "content": prompt}]
    for i in range(intentos):
        r = client.messages.create(model=MODEL, max_tokens=4000, system=SYSTEM, messages=msgs)
        text = r.content[0].text
        try:
            g = extract_json(text)
            errs = motor.validar(g)
        except Exception as e:
            g, errs = None, [f"JSON ilegible: {e}"]
        if not errs:
            g['prompt_original'] = prompt
            return g
        print(f"Intento {i + 1}: el guion tiene errores, pidiendo corrección…")
        msgs += [{"role": "assistant", "content": text},
                 {"role": "user", "content": "Corrige estos errores y devuelve el JSON completo:\n- " + "\n- ".join(errs)}]
    raise RuntimeError("No se obtuvo un guion válido:\n" + "\n".join(errs))


if __name__ == '__main__':
    if len(sys.argv) < 3:
        print(__doc__); sys.exit(1)
    g = generar(sys.argv[1])
    json.dump(g, open(sys.argv[2], 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
    print("Guion guardado en", sys.argv[2])
