"""Formato del guion: catálogo de assets, opciones válidas y validador. Sin dependencias (no necesita Blender)."""
import os, json, math

BASE = os.path.dirname(os.path.abspath(__file__))
KIT = os.environ.get('KIT_DIR', os.path.join(BASE, 'recursos'))
MANIFEST = json.load(open(os.path.join(KIT, 'manifest.json'), encoding='utf-8'))
ASSETS = {a['id']: a for a in MANIFEST['assets']}
FONT = os.path.join(KIT, 'fuentes', 'DejaVuSans-Bold.ttf')

SUPERFICIES = {'suelo': 0.0, 'encimera': 0.9}
ZONA_LIBRE = dict(x=(-3.0, 3.0), y=(-2.5, 1.05))      # donde pueden andar los personajes
DUR = {'saludar': 2.0, 'celebrar': 1.5, 'senalar': 2.0, 'girar_hacia': 0.4, 'abrir': 1.0, 'cerrar': 1.0,
       'aparecer': 0.6, 'desaparecer': 0.5, 'girar': 2.0, 'mover_a': 1.5, 'esperar': 1.0}
ACC_PERSONAJE = {'caminar_hasta', 'girar_hacia', 'saludar', 'celebrar', 'senalar', 'esperar'}
ACC_OBJETO = {'abrir', 'cerrar', 'aparecer', 'desaparecer', 'girar', 'mover_a'}
ENCUADRES = {'general', 'medio', 'primer_plano'}
ANGULOS = {'frontal': 0, 'tres_cuartos_izq': -35, 'tres_cuartos_der': 35, 'lateral_izq': -70, 'lateral_der': 70}
ALTURAS = {'normal': 8, 'picado': 32, 'contrapicado': -8}
MOVIMIENTOS = {'fijo', 'seguir', 'acercar', 'alejar', 'paneo_izq', 'paneo_der', 'orbita'}
CALIDAD = {'borrador': dict(res=(432, 768), samples=5, bounces=3),
           'final': dict(res=(1080, 1920), samples=48, bounces=8)}
LENS = 35
VFOV = 2 * math.atan(18 / LENS)
HFOV = 2 * math.atan(18 * 9 / 16 / LENS)


# ================================================================ validación
def validar(g):
    """Devuelve una lista de errores legibles (vacía si el guion es correcto)."""
    err = []
    if g.get('escenario', 'escenario_laboratorio') not in ASSETS:
        err.append(f"escenario desconocido: {g.get('escenario')}")
    ids = {}
    for a in g.get('actores', []):
        if a.get('asset') not in ASSETS or ASSETS[a['asset']]['tipo'] == 'escenario':
            err.append(f"actor '{a.get('id')}': asset desconocido '{a.get('asset')}'. Disponibles: "
                       f"{[k for k, v in ASSETS.items() if v['tipo'] != 'escenario']}")
            continue
        if a.get('id') in ids:
            err.append(f"id de actor repetido: {a.get('id')}")
        ids[a['id']] = ASSETS[a['asset']]
        if a.get('sobre', 'suelo') not in SUPERFICIES:
            err.append(f"actor '{a['id']}': 'sobre' debe ser uno de {list(SUPERFICIES)}")
        if not (isinstance(a.get('posicion'), list) and len(a['posicion']) == 2):
            err.append(f"actor '{a['id']}': 'posicion' debe ser [x, y]")
    if not g.get('planos'):
        err.append("el guion no tiene planos")
    for i, p in enumerate(g.get('planos', []), 1):
        d = p.get('duracion', 0)
        if not (0.5 <= d <= 30):
            err.append(f"plano {i}: duracion {d} fuera de rango (0.5–30 s)")
        c = p.get('camara', {})
        if c.get('encuadre', 'medio') not in ENCUADRES:
            err.append(f"plano {i}: encuadre '{c.get('encuadre')}' no válido {sorted(ENCUADRES)}")
        if c.get('angulo', 'frontal') not in ANGULOS:
            err.append(f"plano {i}: angulo '{c.get('angulo')}' no válido {sorted(ANGULOS)}")
        if c.get('altura', 'normal') not in ALTURAS:
            err.append(f"plano {i}: altura '{c.get('altura')}' no válida {sorted(ALTURAS)}")
        if c.get('movimiento', 'fijo') not in MOVIMIENTOS:
            err.append(f"plano {i}: movimiento '{c.get('movimiento')}' no válido {sorted(MOVIMIENTOS)}")
        obj = c.get('objetivo')
        for o in (obj if isinstance(obj, list) else [obj] if obj else []):
            if o not in ids:
                err.append(f"plano {i}: objetivo de cámara '{o}' no es un actor")
        for ac in p.get('acciones', []):
            who, what = ac.get('actor'), ac.get('accion')
            if who not in ids:
                err.append(f"plano {i}: actor '{who}' no existe")
                continue
            esp = ids[who]['tipo'] == 'personaje'
            valid = ACC_PERSONAJE if esp else ACC_OBJETO
            if what not in valid:
                err.append(f"plano {i}: '{who}' no puede hacer '{what}'. Acciones válidas: {sorted(valid)}")
            if what in ('abrir', 'cerrar') and not any('tapa' in k for k in ids[who].get('partes_animables', {})):
                err.append(f"plano {i}: '{who}' no tiene tapa que abrir/cerrar")
            dest = ac.get('destino', ac.get('objetivo'))
            if what in ('caminar_hasta', 'mover_a') and dest is None:
                err.append(f"plano {i}: '{what}' necesita 'destino' (id de actor o [x, y])")
            if isinstance(dest, str) and dest not in ids and dest != 'camara':
                err.append(f"plano {i}: destino/objetivo '{dest}' no es un actor")
            if ac.get('inicio', 0) >= d:
                err.append(f"plano {i}: la acción '{what}' empieza después de que acabe el plano")
        t = p.get('texto')
        if t and t.get('posicion', 'abajo') not in ('arriba', 'abajo'):
            err.append(f"plano {i}: texto.posicion debe ser 'arriba' o 'abajo'")
    return err




# ================================================================ contexto para cualquier IA
def contexto_ia(ejemplo_path=None):
    """Texto para pegar en ChatGPT, Gemini, Claude… y que escriba guiones válidos."""
    ejemplo_path = ejemplo_path or os.path.join(BASE, 'guiones', 'ejemplo_centrifuga.json')
    ejemplo = open(ejemplo_path, encoding='utf-8').read() if os.path.exists(ejemplo_path) else ''
    assets = []
    for a in MANIFEST['assets']:
        d = {k: a[k] for k in ('id', 'tipo', 'descripcion', 'tamano_m') if k in a}
        if a.get('animaciones'):
            d['animaciones'] = a['animaciones']
        if a.get('partes_animables'):
            d['partes_animables'] = list(a['partes_animables'])
        assets.append(d)
    return f"""Eres el director de una miniserie animada en 3D para redes sociales (vídeo vertical 9:16, Reels/TikTok)
de laboratorios clínicos. Tu trabajo es convertir la idea que te dé en un GUION en formato JSON que un motor de
render (Blender) ejecuta tal cual. El motor solo entiende exactamente lo que se describe aquí.

Responde SIEMPRE con el JSON completo dentro de un bloque de código ```json, y debajo una línea con un nombre de
archivo sugerido (minúsculas, sin espacios, terminado en .json). Si la idea pide algo que el motor no puede hacer,
adáptala a lo más parecido que sí pueda y dilo en una frase.

## Assets disponibles (usa solo estos "id"; el de tipo "escenario" va en el campo "escenario", el resto en "asset")
{json.dumps(assets, ensure_ascii=False, indent=1)}

## Espacio (metros)
- Suelo en z=0. Bancada a lo largo de la pared del fondo: x de -1.9 a 2.5, y≈1.6, encimera a 0.90 m.
- Los objetos de laboratorio van sobre la encimera ("sobre": "encimera", y entre 1.45 y 1.7). No los solapes:
  deja entre sus centros al menos la mitad de la suma de sus anchos (ver tamano_m.ancho_x).
- Los personajes andan por el suelo ("sobre": "suelo"): x de -3 a 3, y de -2.5 a 1.05.
- La cámara mira hacia +Y (hacia la bancada). "mirando": "camara" pone al personaje de frente.

## Estructura del guion
{{
  "titulo": "texto libre",
  "formato": {{"calidad": "borrador", "fps": 24}},
  "escenario": "escenario_laboratorio",
  "actores": [
    {{"id": "nombre_unico", "asset": "<id de asset>", "posicion": [x, y], "sobre": "suelo"|"encimera",
      "rotacion": grados (opcional), "mirando": "camara"|"<id actor>" (solo personajes, opcional)}}
  ],
  "planos": [
    {{"duracion": segundos,
      "camara": {{"encuadre": ..., "angulo": ..., "altura": ..., "movimiento": ..., "objetivo": "<id>" o ["<id>", ...]}},
      "acciones": [{{"actor": "<id>", "accion": ..., "inicio": s, "duracion": s, ...}}],
      "texto": {{"contenido": "...", "posicion": "arriba"|"abajo"}}   (opcional)
    }}
  ]
}}

## Valores permitidos
- encuadre: {sorted(ENCUADRES)}
- angulo: {sorted(ANGULOS)}
- altura: {sorted(ALTURAS)}
- movimiento: {sorted(MOVIMIENTOS)}  ("seguir" = la cámara acompaña a quien camina)
- Acciones de personaje: {sorted(ACC_PERSONAJE)}
  · caminar_hasta: necesita "destino" (id de actor o [x, y]); se detiene delante del objeto.
  · girar_hacia y senalar: usan "objetivo" (id de actor, [x, y] o "camara").
- Acciones de objeto: {sorted(ACC_OBJETO)}
  · abrir/cerrar: solo assets con una parte "tapa" en partes_animables. aparecer: efecto "pop" desde cero.
  · girar: da "vueltas" (número) sobre sí mismo. mover_a: necesita "destino".
- "inicio" es relativo al comienzo de su plano. Un mismo personaje no hace dos acciones a la vez.

## Reglas de buen resultado
- Duración total entre 8 y 60 s; planos de 2 a 5 s. Abre con un plano general o medio.
- Texto en pantalla: máximo 8 palabras por plano, tono cercano.
- Al señalar, el personaje gira su lado izquierdo hacia el objetivo. Después de caminar hasta algo de la bancada,
  queda mirando hacia la derecha (+X): para verle la cara usa "angulo": "lateral_der" o "tres_cuartos_der".
- Para terminar, usa girar_hacia "camara" y luego celebrar, con un plano medio frontal.
- No inventes datos del laboratorio (teléfonos, direcciones, precios) que no te hayan dado.

## Ejemplo de guion válido
```json
{ejemplo}
```
"""
