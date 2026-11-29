"""
Registra los modelos 3D que haya en recursos/modelos_nuevos/ y los deja listos para usar en guiones.

Acepta dos cosas:
  · nombre.py  -> script de Blender (escrito a mano o por una IA con docs/CONTEXTO_MODELOS_IA.md).
                 Se ejecuta y él mismo guarda el modelo con guardar_modelo(...).
  · nombre.glb -> modelo hecho fuera (Blender, Sketchfab, etc.). Opcional: nombre.json al lado con
                 {"tipo": "equipo|objeto|personaje", "descripcion": "...", "sobre": "encimera|suelo"}.
Lo procesado se mueve a recursos/modelos_nuevos/procesados/.
"""
import sys, os, json, shutil, subprocess
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
from lib import *

NUEVOS = os.path.join(RECURSOS, 'modelos_nuevos')
HECHOS = os.path.join(NUEVOS, 'procesados')
os.makedirs(HECHOS, exist_ok=True)


def id_de(nombre):
    s = ''.join(c if c.isalnum() else '_' for c in nombre.lower())
    return '_'.join(p for p in s.split('_') if p)


def registrar_glb(path):
    base = os.path.splitext(os.path.basename(path))[0]
    mid = id_de(base)
    meta_p = os.path.splitext(path)[0] + '.json'
    meta = json.load(open(meta_p, encoding='utf-8')) if os.path.exists(meta_p) else {}
    reset()
    bpy.ops.import_scene.gltf(filepath=path)
    anims = {a.name.split('_')[0].lower() for a in bpy.data.actions}
    tipo = meta.get('tipo', 'objeto')
    if tipo == 'personaje' and not set(ANIMS_PERSONAJE) <= anims:
        print(f"▶ ⚠ '{mid}' no trae las animaciones {list(ANIMS_PERSONAJE)}: se registra como 'objeto'")
        tipo = 'objeto'
    tam = medir()
    dest = os.path.join(RECURSOS, 'modelos', f'{mid}.glb')
    shutil.copy(path, dest)
    partes = meta.get('partes_animables', {})
    e = dict(id=mid, archivo=f'modelos/{mid}.glb', tipo=tipo,
             descripcion=meta.get('descripcion', f'Modelo {base}'), tamano_m=tam, partes_animables=partes)
    if tipo == 'personaje':
        e['animaciones'] = sorted(ANIMS_PERSONAJE)
    registrar_en_catalogo(e)
    if max(tam.values()) > 5 or max(tam.values()) < 0.01:
        print(f"▶ ⚠ '{mid}' mide {tam} m: revisa la escala (el motor trabaja en metros)")
    print(f"▶ '{mid}' registrado como {tipo} ({tam['ancho_x']} x {tam['fondo_y']} x {tam['alto_z']} m)")
    for p in (path, meta_p):
        if os.path.exists(p):
            shutil.move(p, os.path.join(HECHOS, os.path.basename(p)))


def main():
    files = sorted(f for f in os.listdir(NUEVOS) if f.endswith(('.py', '.glb')))
    if not files:
        print("▶ No hay nada en recursos/modelos_nuevos/"); return
    fallos = 0
    for f in files:
        p = os.path.join(NUEVOS, f)
        print(f"▶ Procesando {f} …")
        if f.endswith('.py'):
            r = subprocess.run([sys.executable, p], cwd=RAIZ, capture_output=True, text=True)
            lines = [l for l in r.stdout.splitlines() if l.startswith('▶')]
            print('\n'.join(lines))
            if r.returncode != 0:
                fallos += 1
                print(f"▶ ✗ El script {f} falló. Últimas líneas del error (cópialas a la IA para que lo corrija):")
                print('\n'.join('▶   ' + l for l in r.stderr.strip().splitlines()[-12:]))
                continue
            shutil.move(p, os.path.join(HECHOS, f))
        else:
            try:
                registrar_glb(p)
            except Exception as e:
                fallos += 1
                print(f"▶ ✗ No se pudo registrar {f}: {e}")
    sys.exit(1 if fallos else 0)


if __name__ == '__main__':
    main()
