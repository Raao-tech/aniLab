"""Escenario: laboratorio clínico estilizado. Suelo en z=0, pared del fondo en y=+2, la cámara mira hacia +Y."""
import math
from lib import *
import props


def build_escenario():
    floor = mat("lab_suelo", '#D5DDE3', rough=0.35)
    wall = mat("lab_pared", '#EEF2F4', rough=0.8)
    tl = mat("plastico_teal", props.TEAL, rough=0.4)
    cab = mat("lab_mueble", '#FFFFFF', rough=0.45)
    top = mat("lab_encimera", '#3B4A5A', rough=0.3)
    mt = mat("metal", '#C9CED4', rough=0.2, metal=1.0)
    dk = mat("negro_mate", '#24282D', rough=0.55)
    p = []
    p.append(box("lab_suelo", (8, 6, 0.04), (0, 0, -0.02), m=floor))
    p.append(box("lab_pared_fondo", (8, 0.1, 3.2), (0, 2.05, 1.6), m=wall))
    p.append(box("lab_pared_izq", (0.1, 6, 3.2), (-3.5, 0, 1.6), m=wall))
    p.append(box("lab_zocalo_fondo", (8, 0.02, 0.1), (0, 1.995, 0.05), m=tl))
    p.append(box("lab_franja_pared", (8, 0.012, 0.06), (0, 1.995, 2.35), m=tl))
    # bancada con armarios
    W = 4.4
    p.append(box("lab_bancada_muebles", (W, 0.6, 0.86), (0.3, 1.7, 0.43), m=cab, bevel=0.01))
    p.append(box("lab_encimera", (W + 0.04, 0.66, 0.04), (0.3, 1.68, 0.88), m=top, bevel=0.006))
    p.append(box("lab_zocalo_bancada", (W, 0.58, 0.08), (0.3, 1.72, 0.04), m=dk))
    n = 8
    for i in range(n + 1):
        x = 0.3 - W / 2 + i * W / n
        if 0 < i < n:
            p.append(box(f"lab_junta_{i}", (0.006, 0.004, 0.76), (x, 1.398, 0.48), m=mat("junta", '#C9D1D8', 0.6)))
        if i < n:
            p.append(box(f"lab_tirador_{i}", (0.012, 0.025, 0.14), (x + W / n - 0.06, 1.385, 0.7), m=mt, bevel=0.004))
    # estantes de pared
    for k, z in enumerate((1.45, 1.85)):
        p.append(box(f"lab_estante_{k + 1}", (2.2, 0.28, 0.03), (-0.6, 1.86, z), m=cab, bevel=0.005))
        for s in (-1, 1):
            p.append(box(f"lab_escuadra_{k + 1}_{s}", (0.02, 0.2, 0.1), (-0.6 + s * 0.95, 1.9, z - 0.065), m=mt))
    cols = [('#1E6FD9', '#F5F7F8'), ('#C62828', '#F5F7F8'), (props.TEAL, '#F5F7F8'), ('#2E2E2E', '#A0662B'),
            ('#F2C230', '#F5F7F8'), ('#1E6FD9', '#A0662B')]
    for k, z in enumerate((1.465, 1.865)):
        for i in range(7):
            c, b = cols[(i + k * 3) % len(cols)]
            r = props.build_frasco(f"lab_frasco_{k}_{i}", cap=c, body=b)
            s = 1.0 + 0.4 * ((i * 7 + k) % 3)
            r.scale = (s, s, s)
            r.location = (-1.55 + i * 0.3, 1.86, z)
            p.append(r)
    # ventana en pared izquierda
    p.append(box("lab_ventana_marco", (0.06, 1.5, 1.2), (-3.44, -0.3, 1.7), m=cab, bevel=0.01))
    p.append(box("lab_ventana_cielo", (0.02, 1.36, 1.06), (-3.41, -0.3, 1.7),
                 m=mat("lab_cielo", '#BFE6FF', emit='#CDEBFF', emit_strength=2.0)))
    p.append(box("lab_ventana_parteluz", (0.03, 0.04, 1.06), (-3.4, -0.3, 1.7), m=cab))
    # cartel en blanco (para el logo o una infografía)
    p.append(box("lab_cartel_marco", (1.0, 0.03, 0.7), (2.0, 1.99, 1.75), m=tl, bevel=0.008))
    p.append(box("lab_cartel", (0.92, 0.01, 0.62), (2.0, 1.972, 1.75), m=mat("lab_cartel_mat", '#FFFFFF', 0.6)))
    # reloj
    p.append(cyl("lab_reloj", 0.17, 0.04, (0.8, 1.98, 2.0), rot=(math.pi / 2, 0, 0), m=cab, verts=64, bevel=0.01))
    p.append(cyl("lab_reloj_esfera", 0.15, 0.005, (0.8, 1.958, 2.0), rot=(math.pi / 2, 0, 0),
                 m=mat("lab_esfera", '#FAFAFA', 0.5), verts=64))
    p.append(box("lab_reloj_aguja_h", (0.012, 0.004, 0.08), (0.8, 1.953, 2.035), m=dk))
    p.append(box("lab_reloj_aguja_m", (0.1, 0.004, 0.01), (0.84, 1.951, 2.0), m=dk))
    # planta
    p.append(lathe("lab_maceta", [(0, 0), (0.14, 0), (0.18, 0.36), (0.19, 0.38), (0, 0.38)], tl, loc=(2.9, 1.5, 0)))
    leaf = mat("lab_hojas", '#3FA35B', rough=0.55)
    import random
    random.seed(4)
    for i in range(14):
        a = random.uniform(0, 2 * math.pi)
        r = random.uniform(0.0, 0.2)
        p.append(sphere(f"lab_hoja_{i}", random.uniform(0.11, 0.17),
                        (2.9 + r * math.cos(a), 1.5 + r * math.sin(a), 0.5 + random.uniform(0, 0.45)),
                        scale=(1, 1, 1.25), m=leaf, seg=20, rings=10))
    # lámparas de techo (paneles emisivos)
    for x in (-1.5, 1.5):
        p.append(box(f"lab_panel_luz_{x:+.0f}", (1.2, 0.6, 0.03), (x, 0.3, 3.15),
                     m=mat("lab_luz", '#FFFFFF', emit='#FFFFFF', emit_strength=3)))
    return root("escenario_laboratorio", p)
