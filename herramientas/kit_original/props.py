"""Modelos de objetos de laboratorio. Origen en la base, Z arriba, frente hacia -Y. Escala real (metros)."""
import math
from lib import *

TEAL = '#14A3A0'
NAVY = '#1F3A5F'
WHITE = '#F7F9FA'
CAPS = {'morado': '#7B3FA0', 'rojo': '#C62828', 'celeste': '#4FA3E0', 'verde': '#2E9E4F',
        'amarillo': '#F2C230', 'gris': '#8A8F96'}


def glass():
    return mat("vidrio", '#EAF6FA', rough=0.03, trans=1.0, ior=1.45)


# ---------------------------------------------------------------- tubo
def tube(prefix='tubo', cap='morado', loc=(0, 0, 0), fill=0.6, liquid='#8E0E14'):
    R, H, w = 0.0065, 0.09, 0.0007
    outer = [(0, 0)] + [(R * math.sin(math.radians(a)), R - R * math.cos(math.radians(a))) for a in range(15, 91, 15)]
    outer += [(R, H)]
    inner = [(R - w, H), (R - w, R)] + [((R - w) * math.sin(math.radians(a)), R - (R - w) * math.cos(math.radians(a)))
                                       for a in range(75, -1, -15)]
    inner[-1] = (0, w)
    g = lathe(f"{prefix}_vidrio", outer + inner, glass(), segs=40, angle=60)
    Ri = R - w - 0.0001
    lh = H * fill
    liq = [(0, w + 0.0001)] + [(Ri * math.sin(math.radians(a)), R - Ri * math.cos(math.radians(a))) for a in range(15, 91, 15)]
    liq += [(Ri, lh), (0, lh)]
    l = lathe(f"{prefix}_liquido", liq, mat(f"liquido_{liquid}", liquid, rough=0.12, coat=0.3), segs=40, angle=60)
    cp = [(0, H - 0.006), (R + 0.0012, H - 0.006), (R + 0.0018, H - 0.004)]
    cp += [(R + 0.0022, H + 0.004), (R + 0.0016, H + 0.006), (R + 0.0022, H + 0.008), (R + 0.0022, H + 0.014),
           (R + 0.0012, H + 0.0165), (0, H + 0.0165)]
    c = lathe(f"{prefix}_tapa", cp, mat(f"tapa_{cap}", CAPS[cap], rough=0.45), segs=40, angle=50)
    lab = [(R + 0.0002, 0.03), (R + 0.0005, 0.03), (R + 0.0005, 0.075), (R + 0.0002, 0.075)]
    e = lathe(f"{prefix}_etiqueta", lab, mat("etiqueta", '#FFFFFF', rough=0.7), segs=32,
              arc=(math.radians(-160), math.radians(100)), close_bottom=False, angle=60)
    parts = [g, l, c, e]
    for p in parts:
        p.location = loc
    return parts


def build_tubo():
    return root("tubo_ensayo", tube())


# ---------------------------------------------------------------- gradilla
def build_gradilla(prefix='gradilla', n=6, caps=None, with_tubes=True):
    caps = caps or ['morado', 'rojo', 'celeste', 'verde', 'amarillo', 'gris']
    pitch = 0.024
    L = pitch * n + 0.012
    m = mat("plastico_teal", TEAL, rough=0.4)
    top = box(f"{prefix}_placa_sup", (L, 0.034, 0.004), (0, 0, 0.055), m=m, bevel=0.0012)
    for i in range(n):
        x = -pitch * (n - 1) / 2 + i * pitch
        bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.0078, depth=0.02, location=(x, 0, 0.055))
        boolean_diff(top, bpy.context.active_object)
    base = box(f"{prefix}_base", (L, 0.034, 0.004), (0, 0, 0.002), m=m, bevel=0.0012)
    mid = box(f"{prefix}_placa_media", (L, 0.034, 0.003), (0, 0, 0.025), m=m, bevel=0.001)
    for i in range(n):
        x = -pitch * (n - 1) / 2 + i * pitch
        bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.0074, depth=0.02, location=(x, 0, 0.025))
        boolean_diff(mid, bpy.context.active_object)
    ends = [box(f"{prefix}_lateral_{s}", (0.004, 0.034, 0.057), (s * (L / 2 - 0.002), 0, 0.0285), m=m, bevel=0.0012)
            for s in (-1, 1)]
    parts = [top, base, mid] + ends
    if with_tubes:
        for i in range(n):
            x = -pitch * (n - 1) / 2 + i * pitch
            parts += tube(f"{prefix}_tubo{i + 1}", caps[i % len(caps)], loc=(x, 0, 0.004),
                          fill=0.45 + 0.1 * (i % 3), liquid='#8E0E14' if caps[i % len(caps)] != 'amarillo' else '#E8C25A')
    return root("gradilla_tubos", parts)


# ---------------------------------------------------------------- microscopio
def build_microscopio():
    wm = mat("plastico_blanco", WHITE, rough=0.35)
    dk = mat("negro_mate", '#24282D', rough=0.55)
    mt = mat("metal", '#C9CED4', rough=0.2, metal=1.0)
    tl = mat("plastico_teal", TEAL, rough=0.4)
    p = []
    p.append(box("micro_base", (0.17, 0.23, 0.035), (0, 0.0, 0.0175), m=wm, bevel=0.012))
    p.append(box("micro_columna", (0.06, 0.06, 0.27), (0, 0.075, 0.17), m=wm, bevel=0.014))
    p.append(box("micro_cabezal", (0.075, 0.13, 0.055), (0, 0.025, 0.31), m=wm, bevel=0.016))
    p.append(box("micro_banda", (0.0765, 0.1315, 0.008), (0, 0.025, 0.292), m=tl, bevel=0.003))
    p.append(box("micro_platina", (0.13, 0.11, 0.009), (0, -0.01, 0.135), m=dk, bevel=0.003))
    p.append(box("micro_soporte_platina", (0.05, 0.04, 0.03), (0, 0.04, 0.125), m=wm, bevel=0.006))
    p.append(box("micro_portaobjetos", (0.075, 0.025, 0.0012), (0, -0.015, 0.1403), m=glass(), bevel=0.0003))
    p.append(box("micro_muestra", (0.016, 0.014, 0.0006), (0, -0.015, 0.1412), m=mat("muestra", '#D45D8C', rough=0.4)))
    p.append(cyl("micro_condensador", 0.018, 0.03, (0, -0.015, 0.115), m=dk))
    p.append(cyl("micro_luz", 0.016, 0.004, (0, -0.015, 0.037),
                 m=mat("luz_calida", '#FFF4D6', emit='#FFE9B0', emit_strength=6)))
    p.append(cyl("micro_revolver", 0.03, 0.014, (0, -0.005, 0.278), m=dk))
    for i, (ang, col) in enumerate(((-35, '#D93B3B'), (0, '#F2C230'), (35, '#3B7BD9'))):
        a = math.radians(ang)
        x, y = 0.017 * math.sin(a), -0.005 - 0.017 * math.cos(a) * 0.3
        rot = (math.radians(8) * math.cos(a), -math.radians(14) * math.sin(a), 0)
        p.append(cyl(f"micro_objetivo{i + 1}", 0.0065, 0.04, (x, y, 0.25), rot=rot, m=mt))
        p.append(cyl(f"micro_objetivo{i + 1}_anillo", 0.0068, 0.003, (x, y, 0.257), rot=rot, m=mat(f"anillo{i}", col, 0.4)))
    t = math.radians(40)
    d = Vector((0, -math.sin(t), math.cos(t)))
    for s in (-1, 1):
        base = Vector((s * 0.019, -0.02, 0.335))
        p.append(cyl(f"micro_ocular_tubo_{'L' if s > 0 else 'R'}", 0.011, 0.075, base + d * 0.035, rot=(t, 0, 0), m=wm))
        p.append(cyl(f"micro_ocular_{'L' if s > 0 else 'R'}", 0.0095, 0.022, base + d * 0.078, rot=(t, 0, 0), m=dk))
    for s in (-1, 1):
        p.append(cyl(f"micro_enfoque_{'L' if s > 0 else 'R'}", 0.022, 0.014, (s * 0.037, 0.075, 0.1),
                     rot=(0, math.radians(90), 0), m=dk))
        p.append(cyl(f"micro_enfoque_fino_{'L' if s > 0 else 'R'}", 0.012, 0.012, (s * 0.049, 0.075, 0.1),
                     rot=(0, math.radians(90), 0), m=mt))
    return root("microscopio", p)


# ---------------------------------------------------------------- centrífuga
def build_centrifuga():
    wm = mat("plastico_blanco", WHITE, rough=0.35)
    dk = mat("negro_mate", '#24282D', rough=0.55)
    tl = mat("plastico_teal", TEAL, rough=0.4)
    p = []
    prof = [(0, 0), (0.185, 0), (0.2, 0.008)] + arc_pts(0.19, 0.02, 0.018, -40, 0, 4)[1:] + [(0.208, 0.17)] + \
           arc_pts(0.19, 0.17, 0.018, 0, 90, 5)[1:] + [(0, 0.188)]
    p.append(lathe("centrifuga_cuerpo", prof, wm, segs=64))
    p.append(lathe("centrifuga_banda", [(0.2085, 0.12), (0.2095, 0.121), (0.2095, 0.137), (0.2085, 0.138)], tl, segs=64))
    # panel frontal inclinado
    pan = box("centrifuga_panel", (0.2, 0.07, 0.075), (0, -0.19, 0.045), rot=(math.radians(-25), 0, 0), m=wm, bevel=0.01)
    p.append(pan)
    scr = box("centrifuga_pantalla", (0.08, 0.004, 0.03), (-0.03, -0.226, 0.052), rot=(math.radians(-25), 0, 0),
              m=mat("pantalla_digitos", '#0B2530', rough=0.2, emit='#38E0C8', emit_strength=1.2))
    p.append(scr)
    for i, col in enumerate(('#2E9E4F', '#C62828')):
        p.append(cyl(f"centrifuga_boton{i + 1}", 0.009, 0.008, (0.04 + i * 0.03, -0.225, 0.05),
                     rot=(math.radians(65), 0, 0), m=mat(f"boton{i}", col, 0.4)))
    # tapa con bisagra atrás
    lid = lathe("centrifuga_tapa", [(0.192, 0)] + arc_pts(0.17, 0.0, 0.022, 0, 70, 4)[1:] +
                [(0.12, 0.035), (0.085, 0.04), (0.085, 0.042), (0, 0.042)], wm, segs=64, close_bottom=True,
                loc=(0, 0, 0.188))
    win = lathe("centrifuga_ventana", [(0, 0.041), (0.086, 0.041), (0.086, 0.0435), (0, 0.0435)],
                mat("vidrio_ahumado", '#2A3A44', rough=0.05, coat=1.0), segs=64, loc=(0, 0, 0.188))
    set_origin(lid, (0, 0.19, 0.188))
    mw = win.matrix_world.copy()
    win.parent = lid
    win.matrix_world = mw
    p += [lid, win]
    p.append(box("centrifuga_bisagra", (0.08, 0.02, 0.02), (0, 0.195, 0.188), m=dk, bevel=0.005))
    return root("centrifuga", p)


# ---------------------------------------------------------------- analizador
def build_analizador():
    wm = mat("plastico_blanco", WHITE, rough=0.35)
    gr = mat("gris_claro", '#DCE2E8', rough=0.45)
    dk = mat("negro_mate", '#24282D', rough=0.55)
    tl = mat("plastico_teal", TEAL, rough=0.4)
    p = []
    p.append(box("analizador_cuerpo_inferior", (0.9, 0.62, 0.44), (0, 0, 0.22), m=gr, bevel=0.02))
    p.append(box("analizador_cuerpo_superior", (0.9, 0.46, 0.27), (0, 0.08, 0.575), m=wm, bevel=0.025))
    p.append(box("analizador_franja", (0.902, 0.622, 0.025), (0, 0, 0.41), m=tl, bevel=0.006))
    p.append(box("analizador_led", (0.5, 0.004, 0.006), (0.1, -0.311, 0.41),
                 m=mat("led_teal", '#7FFFF0', emit='#5CFFE6', emit_strength=8)))
    for x in (-0.15, 0.15):
        p.append(box(f"analizador_ranura_{'izq' if x < 0 else 'der'}", (0.003, 0.004, 0.33), (x, -0.31, 0.2), m=dk))
    for x in (-0.3, 0.0, 0.3):
        p.append(box(f"analizador_tirador_{int(x * 10)}", (0.08, 0.012, 0.012), (x, -0.318, 0.34), m=mat("metal", '#C9CED4', 0.2, 1.0),
                     bevel=0.004))
    for i in range(5):
        p.append(box(f"analizador_rejilla{i}", (0.004, 0.2, 0.012), (0.451, 0.05, 0.12 + i * 0.03), m=dk))
    # pantalla táctil
    tilt = (math.radians(-12), 0, 0)
    p.append(box("analizador_marco_pantalla", (0.3, 0.02, 0.2), (-0.24, -0.16, 0.59), rot=tilt, m=dk, bevel=0.008))
    ui = mat("pantalla_ui", '#0E2A47', rough=0.2, emit='#123C66', emit_strength=1.0)
    p.append(box("analizador_pantalla", (0.27, 0.004, 0.17), (-0.24, -0.1715, 0.5925), rot=tilt, m=ui))
    bar = mat("ui_barras", '#3EE6CF', emit='#3EE6CF', emit_strength=2.5)
    wbar = mat("ui_texto", '#FFFFFF', emit='#FFFFFF', emit_strength=1.6)
    for i, (w, z, mm) in enumerate(((0.2, 0.65, wbar), (0.14, 0.62, bar), (0.18, 0.595, bar), (0.09, 0.57, bar),
                                    (0.12, 0.545, wbar))):
        y = -0.1745 - (z - 0.5925) * math.tan(math.radians(12))
        p.append(box(f"analizador_ui{i}", (w, 0.002, 0.012), (-0.24 - (0.2 - w) / 2, y, z), rot=tilt, m=mm))
    # bandeja de muestras en el escalón frontal
    p.append(box("analizador_bandeja", (0.34, 0.12, 0.012), (0.2, -0.22, 0.446), m=dk, bevel=0.004))
    for i in range(8):
        cap = list(CAPS)[i % 6]
        parts = tube(f"analizador_tubo{i + 1}", cap, loc=(0.06 + i * 0.04, -0.22, 0.452), fill=0.55)
        p += parts
    p.append(box("analizador_placa_logo", (0.22, 0.004, 0.08), (0.25, -0.151, 0.62),
                 m=mat("placa_logo", '#FFFFFF', rough=0.5)))
    p.append(box("analizador_placa_logo_borde", (0.23, 0.003, 0.09), (0.25, -0.1495, 0.62), m=tl))
    return root("analizador", p)


# ---------------------------------------------------------------- micropipeta
def build_micropipeta():
    tl = mat("plastico_teal", TEAL, rough=0.4)
    wm = mat("plastico_blanco", WHITE, rough=0.35)
    gr = mat("gris_claro", '#DCE2E8', rough=0.45)
    tip = mat("punta_amarilla", '#F6D46A', rough=0.15, trans=0.6)
    p = []
    p.append(lathe("pipeta_punta", [(0, 0), (0.0007, 0.0), (0.0034, 0.05), (0.0042, 0.056), (0, 0.056)], tip, segs=32))
    p.append(lathe("pipeta_vastago", [(0, 0.05), (0.0032, 0.05), (0.0048, 0.11), (0.0062, 0.125), (0, 0.125)], gr, segs=40))
    p.append(lathe("pipeta_eyector", [(0.0068, 0.1), (0.0075, 0.1), (0.0075, 0.125), (0.0068, 0.125)], wm, segs=40))
    hp = [(0, 0.125), (0.011, 0.125), (0.013, 0.14), (0.0135, 0.18), (0.0125, 0.215), (0.011, 0.228), (0, 0.228)]
    p.append(lathe("pipeta_cuerpo", hp, tl, segs=48))
    p.append(box("pipeta_gancho", (0.016, 0.03, 0.012), (0, 0.022, 0.215), rot=(math.radians(-20), 0, 0), m=wm,
                 bevel=0.004))
    p.append(box("pipeta_visor", (0.012, 0.004, 0.022), (0, -0.0125, 0.17),
                 m=mat("visor", '#10202A', rough=0.2, emit='#E9FFF9', emit_strength=0.6), bevel=0.001))
    p.append(cyl("pipeta_embolo", 0.0045, 0.03, (0, 0, 0.24), m=gr))
    p.append(lathe("pipeta_boton", [(0, 0.252), (0.0095, 0.252), (0.0098, 0.258)] + arc_pts(0.0, 0.258, 0.0098, 0, 90, 5)[1:],
                   wm, segs=40))
    p.append(cyl("pipeta_boton_eyector", 0.004, 0.012, (0, 0.016, 0.232), m=wm))
    return root("micropipeta", p)


# ---------------------------------------------------------------- frasco de reactivo
def build_frasco(name="frasco_reactivo", cap='#1E6FD9', body='#E6EEF2', stripe=TEAL):
    p = []
    prof = [(0, 0), (0.028, 0)] + arc_pts(0.028, 0.005, 0.005, -90, 0, 3)[1:] + [(0.033, 0.1)] + \
           arc_pts(0.017, 0.1, 0.016, 0, 70, 6)[1:] + [(0.013, 0.122), (0.013, 0.128), (0, 0.128)]
    p.append(lathe(f"{name}_cuerpo", prof, mat(f"{name}_hdpe", body, rough=0.35, trans=0.0), segs=56))
    p.append(lathe(f"{name}_etiqueta", [(0.0332, 0.025), (0.0336, 0.025), (0.0336, 0.088), (0.0332, 0.088)],
                   mat("etiqueta", '#FFFFFF', rough=0.7), segs=56))
    p.append(lathe(f"{name}_franja", [(0.0337, 0.072), (0.034, 0.072), (0.034, 0.08), (0.0337, 0.08)],
                   mat(f"{name}_franja_mat", stripe, rough=0.5), segs=56))
    cp = [(0, 0.124), (0.0155, 0.124), (0.016, 0.126), (0.016, 0.146), (0.0148, 0.149), (0, 0.149)]
    p.append(lathe(f"{name}_tapa", cp, mat(f"{name}_tapa_mat", cap, rough=0.4), segs=56))
    return root(name, p)
