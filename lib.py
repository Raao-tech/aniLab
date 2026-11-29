"""Helpers de modelado para el kit 3D (Blender como módulo de Python)."""
import bpy, bmesh, math, os
from mathutils import Vector, Quaternion, Matrix


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def hexc(h):
    h = h.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c)


def mat(name, color, rough=0.5, metal=0.0, trans=0.0, emit=None, emit_strength=0.0,
        alpha=1.0, coat=0.0, ior=1.45):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    try:
        m.use_nodes = True
    except Exception:
        pass
    col = hexc(color) if isinstance(color, str) else color
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*col, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["IOR"].default_value = ior
    if trans:
        b.inputs["Transmission Weight"].default_value = trans
    if coat:
        b.inputs["Coat Weight"].default_value = coat
        b.inputs["Coat Roughness"].default_value = 0.05
    if emit:
        ec = hexc(emit) if isinstance(emit, str) else emit
        b.inputs["Emission Color"].default_value = (*ec, 1)
        b.inputs["Emission Strength"].default_value = emit_strength
    if alpha < 1:
        b.inputs["Alpha"].default_value = alpha
    m.diffuse_color = (*col, 1)
    return m


def _activate(o):
    for x in bpy.context.selected_objects:
        x.select_set(False)
    o.select_set(True)
    bpy.context.view_layer.objects.active = o


def finish(o, m=None, smooth=True, bevel=0.0, seg=3, angle=35):
    if m is not None:
        o.data.materials.clear()
        o.data.materials.append(m)
    if bevel:
        mod = o.modifiers.new("bevel", 'BEVEL')
        mod.width = bevel
        mod.segments = seg
        mod.limit_method = 'ANGLE'
        mod.harden_normals = False
    if smooth:
        _activate(o)
        try:
            bpy.ops.object.shade_smooth_by_angle(angle=math.radians(angle))
        except Exception:
            bpy.ops.object.shade_smooth()
    return o


def _new(name):
    o = bpy.context.active_object
    o.name = name
    o.data.name = name
    return o


def apply_scale(o):
    _activate(o)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)


def apply_all(o):
    _activate(o)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)


def box(name, size, loc, rot=(0, 0, 0), m=None, bevel=0.0, seg=3):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    o = _new(name)
    o.scale = size
    apply_scale(o)
    return finish(o, m, bevel=bevel, seg=seg)


def cyl(name, r, depth, loc, rot=(0, 0, 0), m=None, verts=48, bevel=0.0):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=depth, location=loc, rotation=rot)
    return finish(_new(name), m, bevel=bevel)


def sphere(name, r, loc, scale=(1, 1, 1), rot=(0, 0, 0), m=None, seg=48, rings=24):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=rings, radius=r, location=loc, rotation=rot)
    o = _new(name)
    o.scale = scale
    apply_scale(o)
    return finish(o, m, angle=80)


def lathe(name, prof, m=None, segs=48, close_bottom=False, close_top=False, arc=None, loc=(0, 0, 0),
          angle=40):
    """Revoluciona un perfil [(r, z), ...] alrededor de Z."""
    bm = bmesh.new()
    if arc:
        angs = [arc[0] + (arc[1] - arc[0]) * i / segs for i in range(segs + 1)]
        wrap = False
    else:
        angs = [2 * math.pi * i / segs for i in range(segs)]
        wrap = True
    n = len(angs)
    rings = []
    for r, z in prof:
        if r < 1e-7:
            rings.append([bm.verts.new((0, 0, z))])
        else:
            rings.append([bm.verts.new((r * math.cos(a), r * math.sin(a), z)) for a in angs])
    rng = range(n) if wrap else range(n - 1)
    for a, b in zip(rings, rings[1:]):
        if len(a) == 1 and len(b) == 1:
            continue
        for i in rng:
            j = (i + 1) % n
            if len(a) == 1:
                bm.faces.new((a[0], b[j], b[i]))
            elif len(b) == 1:
                bm.faces.new((a[i], a[j], b[0]))
            else:
                bm.faces.new((a[i], a[j], b[j], b[i]))
    if close_bottom and len(rings[0]) > 1:
        bm.faces.new(list(reversed(rings[0])))
    if close_top and len(rings[-1]) > 1:
        bm.faces.new(rings[-1])
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-7)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    o.location = loc
    return finish(o, m, angle=angle)


def arc_pts(cx, cz, r, a0, a1, n=8):
    """Puntos (r, z) de un arco en el plano del perfil (ángulos en grados)."""
    out = []
    for i in range(n + 1):
        a = math.radians(a0 + (a1 - a0) * i / n)
        out.append((cx + r * math.cos(a), cz + r * math.sin(a)))
    return out


def boolean_diff(target, cutter):
    mod = target.modifiers.new("bool", 'BOOLEAN')
    mod.operation = 'DIFFERENCE'
    mod.object = cutter
    mod.solver = 'EXACT'
    _activate(target)
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(cutter, do_unlink=True)


def apply_mods(o):
    _activate(o)
    for mod in list(o.modifiers):
        bpy.ops.object.modifier_apply(modifier=mod.name)


def root(name, children):
    e = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(e)
    e.empty_display_size = 0.1
    bpy.context.view_layer.update()
    for c in children:
        if c.parent is None:
            mw = c.matrix_world.copy()
            c.parent = e
            c.matrix_world = mw
    return e


def set_origin(o, point):
    _activate(o)
    bpy.context.scene.cursor.location = point
    bpy.ops.object.origin_set(type='ORIGIN_CURSOR')
    bpy.context.scene.cursor.location = (0, 0, 0)


def export_glb(path, animations=False):
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', export_apply=True, export_yup=True,
                              export_animations=animations,
                              export_animation_mode='ACTIONS' if animations else 'ACTIVE_ACTIONS',
                              export_lights=False, export_cameras=False)


def bbox():
    lo = Vector((1e9,) * 3)
    hi = Vector((-1e9,) * 3)
    dg = bpy.context.evaluated_depsgraph_get()
    for o in bpy.context.scene.objects:
        if o.type != 'MESH' or o.name.startswith('Icosphere'):
            continue
        oe = o.evaluated_get(dg)
        for c in oe.bound_box:
            w = oe.matrix_world @ Vector(c)
            lo = Vector(map(min, lo, w))
            hi = Vector(map(max, hi, w))
    return lo, hi


def look_at(obj, target):
    d = Vector(target) - obj.location
    obj.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()


def setup_render(res=(640, 640), samples=48, bg='#EEF2F5'):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 8
    sc.cycles.transmission_bounces = 8
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    sc.render.film_transparent = False
    sc.view_settings.view_transform = 'AgX'
    for lk in ('AgX - Medium High Contrast', 'Medium High Contrast', 'None'):
        try:
            sc.view_settings.look = lk
            break
        except TypeError:
            pass
    sc.render.image_settings.file_format = 'PNG'
    w = bpy.data.worlds.new("world")
    sc.world = w
    try:
        w.use_nodes = True
    except Exception:
        pass
    bgn = w.node_tree.nodes.get("Background")
    bgn.inputs[0].default_value = (*hexc(bg), 1)
    bgn.inputs[1].default_value = 0.6


def preview_stage(path, res=(640, 640), dir3=(0.75, -1.0, 0.55), samples=48, fill=1.0, lens=50):
    lo, hi = bbox()
    c = (lo + hi) / 2
    size = (hi - lo).length
    setup_render(res, samples)
    # suelo blanco
    bpy.ops.mesh.primitive_plane_add(size=size * 30, location=(c.x, c.y, lo.z))
    fl = bpy.context.active_object
    fl.data.materials.append(mat("_suelo_preview", '#F3F5F7', rough=0.6))
    cam_d = bpy.data.cameras.new("cam")
    cam_d.lens = lens
    cam = bpy.data.objects.new("cam", cam_d)
    bpy.context.scene.collection.objects.link(cam)
    d = Vector(dir3).normalized()
    dist = size * 1.7 * fill * (lens / 50)
    cam.location = c + d * dist
    look_at(cam, c)
    bpy.context.scene.camera = cam
    for nm, pos, en, sz in (("key", (1.2, -1.2, 1.6), 140, 1.5), ("fill", (-1.5, -0.8, 0.8), 45, 2.0),
                            ("rim", (-0.5, 1.5, 1.4), 80, 1.5)):
        ld = bpy.data.lights.new(nm, 'AREA')
        ld.energy = en * size * size
        ld.size = sz * size
        lo_ = bpy.data.objects.new(nm, ld)
        bpy.context.scene.collection.objects.link(lo_)
        lo_.location = c + Vector(pos) * size * 1.3
        look_at(lo_, c)
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


# ---------------------------------------------------------------- catálogo (modelos nuevos)
RAIZ = os.path.dirname(os.path.abspath(__file__))
RECURSOS = os.environ.get('KIT_DIR', os.path.join(RAIZ, 'recursos'))
ANIMS_PERSONAJE = ('idle', 'saludar', 'caminar', 'celebrar', 'senalar')
TIPOS = ('personaje', 'equipo', 'objeto', 'escenario')


def registrar_en_catalogo(entrada):
    """Añade o sustituye (por id) una entrada en recursos/manifest.json."""
    import json
    path = os.path.join(RECURSOS, 'manifest.json')
    man = json.load(open(path, encoding='utf-8'))
    man['assets'] = [a for a in man['assets'] if a['id'] != entrada['id']] + [entrada]
    json.dump(man, open(path, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)


def medir():
    lo, hi = bbox()
    d = hi - lo
    return dict(ancho_x=round(d.x, 3), fondo_y=round(d.y, 3), alto_z=round(d.z, 3))


def guardar_modelo(id, tipo, descripcion, partes_animables=None):
    """Para scripts de modelos nuevos: exporta la escena actual a recursos/modelos/<id>.glb y la registra."""
    assert tipo in TIPOS, f"tipo debe ser uno de {TIPOS}"
    assert id.replace('_', '').isalnum() and id.islower(), "id: minúsculas, números y guiones bajos"
    tam = medir()
    out = os.path.join(RECURSOS, 'modelos', f'{id}.glb')
    anims = [a.name for a in bpy.data.actions if a.name.split('_')[0] in ANIMS_PERSONAJE]
    export_glb(out, animations=bool(anims))
    e = dict(id=id, archivo=f'modelos/{id}.glb', tipo=tipo, descripcion=descripcion, tamano_m=tam,
             partes_animables=partes_animables or {})
    if anims:
        e['animaciones'] = sorted({a.split('_')[0] for a in anims})
    registrar_en_catalogo(e)
    print(f"▶ Modelo '{id}' guardado ({tam['ancho_x']} x {tam['fondo_y']} x {tam['alto_z']} m) y añadido al catálogo")
