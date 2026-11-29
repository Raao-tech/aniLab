"""Genera manifest.json: el catálogo que la app le pasa a la IA (qué assets existen, tamaño, partes y animaciones)."""
import sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
from lib import *

OUT = os.path.join(os.path.dirname(__file__), 'out')
INFO = {
    'mascota_gotita': ('personaje', 'Gotita, mascota del laboratorio: gota de sangre con guantes, credencial y zapatillas.',
                       {}),
    'analizador': ('equipo', 'Analizador clínico automático con pantalla táctil, bandeja de 8 tubos y placa en blanco para logo.',
                   {'analizador_placa_logo': 'superficie para poner el logo (textura)',
                    'analizador_pantalla': 'pantalla (se puede cambiar por una imagen/vídeo)'}),
    'centrifuga': ('equipo', 'Centrífuga de mesa con tapa abatible y ventana.',
                   {'centrifuga_tapa': 'tapa; pivota en la bisagra trasera (rotar en X para abrir)'}),
    'microscopio': ('equipo', 'Microscopio binocular con portaobjetos y muestra rosa.',
                    {'micro_revolver': 'revólver de objetivos (girar en Z)', 'micro_platina': 'platina'}),
    'micropipeta': ('objeto', 'Micropipeta con punta amarilla; origen en la punta.', {}),
    'gradilla_tubos': ('objeto', 'Gradilla con 6 tubos de colores (morado, rojo, celeste, verde, amarillo, gris).',
                       {f'gradilla_tubo{i}_tapa': 'tapa del tubo' for i in range(1, 7)}),
    'tubo_ensayo': ('objeto', 'Tubo de extracción de sangre con tapa morada (EDTA).',
                    {'tubo_tapa': 'tapa (se puede quitar)', 'tubo_liquido': 'sangre (escalar en Z para cambiar el nivel)'}),
    'frasco_reactivo': ('objeto', 'Frasco de reactivo con etiqueta en blanco y tapa azul.',
                        {'frasco_reactivo_etiqueta': 'etiqueta para textura'}),
    'escenario_laboratorio': ('escenario', 'Laboratorio: bancada con armarios, estantes con frascos, ventana, reloj, planta y cartel en blanco. Encimera a 0.90 m; zona libre para personajes entre y=-1.5 y y=1.2.',
                              {'lab_cartel': 'cartel para logo o infografía (textura)'}),
}

items = []
for name, (kind, desc, parts) in INFO.items():
    reset()
    bpy.ops.import_scene.gltf(filepath=f"{OUT}/modelos/{name}.glb")
    lo, hi = bbox()
    d = hi - lo
    anims = sorted(a.name.split('_')[0] if a.name.split('_')[0] in ('idle', 'saludar', 'caminar', 'celebrar', 'senalar')
                   else a.name for a in bpy.data.actions)
    it = dict(id=name, archivo=f"modelos/{name}.glb", tipo=kind, descripcion=desc,
              tamano_m=dict(ancho_x=round(d.x, 3), fondo_y=round(d.y, 3), alto_z=round(d.z, 3)),
              partes_animables=parts)
    if anims:
        it['animaciones'] = anims
    items.append(it)

json.dump(dict(version=1, unidades='metros', convencion='Origen en la base del objeto. En Blender: Z arriba, frente hacia -Y. En glTF: Y arriba, frente hacia +Z.',
               assets=items), open(f"{OUT}/manifest.json", 'w'), ensure_ascii=False, indent=2)
print(json.dumps([(i['id'], i['tamano_m'], i.get('animaciones')) for i in items], ensure_ascii=False))
