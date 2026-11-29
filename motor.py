"""
Motor de escenas: guion JSON -> vídeo MP4 vertical (Reels / TikTok / Shorts).

Uso:
  python motor.py guion.json salida.mp4            # render completo
  python motor.py guion.json salida.mp4 --validar  # solo comprueba el guion
  python motor.py guion.json foto.png --fotograma 60   # un solo fotograma (previsualización rápida)
  python motor.py guion.json carpeta --previas          # una imagen por plano + todas.png
  python motor.py guion.json tramo.mp4 --frames 61-132  # solo un tramo, ya en MP4
  python motor.py guion.json --info                     # lista de planos y sus fotogramas
  Opciones: --calidad borrador|final  (sustituye la del guion)
"""
import sys, os, json, math, time, subprocess, shutil, textwrap

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lib import *
from mathutils import Vector

from guion_schema import *


# ================================================================ utilidades
def descendants(o):
    out = [o]
    for c in o.children:
        out += descendants(c)
    return out


def base_name(n):
    return n.split('.')[0]


def heading_to(src, dst):
    d = Vector(dst) - Vector(src)
    return math.atan2(d.y, d.x) + math.pi / 2       # el frente del modelo es -Y


def ease(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3 - 2 * u)


def set_interp(kind):
    bpy.context.preferences.edit.keyframe_new_interpolation_type = kind


class Actor:
    def __init__(self, spec, fps):
        self.id, self.spec = spec['id'], spec
        self.info = ASSETS[spec['asset']]
        self.tipo = self.info['tipo']
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=os.path.join(KIT, self.info['archivo']))
        new = [o for o in bpy.data.objects if o not in before]
        for o in new:
            if o.name.startswith('Icosphere'):
                o.hide_render = True; o.hide_viewport = True
        tops = [o for o in new if o.parent is None and not o.name.startswith('Icosphere')]
        arms = [o for o in tops if o.type == 'ARMATURE']
        self.obj = arms[0] if arms else tops[0]
        for o in tops:
            if o is not self.obj:          # malla con skin suelta: colgarla del esqueleto
                mw = o.matrix_world.copy(); o.parent = self.obj; o.matrix_world = mw
        self.parts = {base_name(o.name): o for o in descendants(self.obj)}
        self.arm = self.obj if self.obj.type == 'ARMATURE' else None
        if self.arm and self.arm.animation_data:
            ad = self.arm.animation_data
            ad.action = None                   # que las claves de posición no caigan dentro de 'caminar'
            for tr in list(ad.nla_tracks):
                ad.nla_tracks.remove(tr)
        tz = self.info['tamano_m']
        self.w, self.d, self.h = tz['ancho_x'], tz['fondo_y'], tz['alto_z']
        if self.tipo == 'personaje':
            self.w, self.d = 0.8, 0.45
        self.z = SUPERFICIES[spec.get('sobre', 'suelo')]
        self.pos = Vector(spec['posicion'])
        self.rz = math.radians(spec.get('rotacion', 0)) if isinstance(spec.get('rotacion', 0), (int, float)) else 0
        self.obj.rotation_mode = 'XYZ'
        self.obj.location = (self.pos.x, self.pos.y, self.z)
        self.obj.rotation_euler = (0, 0, self.rz)
        self.clips = []           # (accion, f0, f1)

    def key_tf(self, f, loc=None, rz=None):
        o = self.obj
        if loc is not None:
            o.location = (loc[0], loc[1], self.z if len(loc) == 2 else loc[2])
            o.keyframe_insert('location', frame=f)
        if rz is not None:
            o.rotation_euler = (0, 0, rz)
            o.keyframe_insert('rotation_euler', frame=f)

    def center(self):
        l = self.obj.matrix_world.translation
        return Vector((l.x, l.y, l.z + self.h * 0.5))


def resolve_point(actors, walker, dest):
    """Punto [x,y] de destino. Si es un actor, se detiene delante de él."""
    if isinstance(dest, list):
        p = Vector(dest)
    else:
        t = actors[dest]
        stop = max(t.w, t.d) / 2 + 0.35
        v = walker.pos - t.pos
        if v.length < 1e-3:
            v = Vector((0, -1))
        p = t.pos + v.normalized() * stop
        if t.z > 0.5:                     # objeto sobre la encimera: quedarse delante de ella
            p = Vector((t.pos.x + v.normalized().x * 0.25, min(p.y, ZONA_LIBRE['y'][1])))
    p.x = max(ZONA_LIBRE['x'][0], min(ZONA_LIBRE['x'][1], p.x))
    p.y = max(ZONA_LIBRE['y'][0], min(ZONA_LIBRE['y'][1], p.y))
    return p


def face_point(actors, a, objetivo):
    if objetivo in (None, 'camara'):
        return 0.0
    if isinstance(objetivo, (int, float)):
        return math.radians(objetivo)
    tgt = actors[objetivo].pos if isinstance(objetivo, str) else Vector(objetivo)
    return heading_to(a.pos, tgt)


def shortest(a, b):
    return a + (b - a + math.pi) % (2 * math.pi) - math.pi


# ================================================================ construcción
def build(g, calidad):
    fps = g.get('formato', {}).get('fps', 24)
    reset()
    set_interp('LINEAR')
    bpy.ops.import_scene.gltf(filepath=os.path.join(KIT, ASSETS[g.get('escenario', 'escenario_laboratorio')]['archivo']))
    actors = {}
    for s in g['actores']:
        actors[s['id']] = Actor(s, fps)
    for a in actors.values():
        m = a.spec.get('mirando')
        if a.tipo == 'personaje' and m is not None:
            a.rz = face_point(actors, a, m)
            a.obj.rotation_euler = (0, 0, a.rz)

    # --- tiempos
    t0, planos = 0.0, []
    for p in g['planos']:
        f0 = round(t0 * fps) + 1
        f1 = round((t0 + p['duracion']) * fps)
        planos.append((p, f0, f1))
        t0 += p['duracion']
    total = planos[-1][2]
    sc = bpy.context.scene
    sc.frame_start, sc.frame_end = 1, total
    sc.render.fps = fps

    # estado inicial
    for a in actors.values():
        a.key_tf(1, loc=a.pos, rz=a.rz)
        if a.tipo != 'personaje':
            first = [ac for p, _, _ in planos for ac in p.get('acciones', []) if ac.get('actor') == a.id]
            if first and first[0]['accion'] == 'aparecer':
                a.obj.scale = (0, 0, 0)
                a.obj.keyframe_insert('scale', frame=1)

    # --- acciones (en orden temporal)
    events = []
    for p, f0, f1 in planos:
        for ac in p.get('acciones', []):
            fs = f0 + round(ac.get('inicio', 0) * fps)
            events.append((fs, ac, f1))
    events.sort(key=lambda e: e[0])
    for fs, ac, fplano_end in events:
        a = actors[ac['actor']]
        what = ac['accion']
        dur = ac.get('duracion')
        if what == 'caminar_hasta':
            dest = resolve_point(actors, a, ac['destino'])
            dist = (dest - a.pos).length
            dur = dur or max(0.8, dist / 0.55)
            fe = fs + round(dur * fps)
            turn = min(8, max(2, round(0.3 * fps)))
            new_rz = shortest(a.rz, heading_to(a.pos, dest))
            a.key_tf(fs, loc=a.pos, rz=a.rz)
            a.key_tf(fs + turn, rz=new_rz)
            a.key_tf(fe, loc=dest)
            a.pos, a.rz = dest, new_rz
            a.key_tf(fe, rz=a.rz)
            a.clips.append(('caminar', fs, fe))
            continue
        dur = dur or DUR.get(what, 1.0)
        fe = fs + max(1, round(dur * fps))
        if a.tipo == 'personaje':
            obj_ = ac.get('objetivo', ac.get('destino'))
            if what == 'girar_hacia':
                new = shortest(a.rz, face_point(actors, a, obj_))
                a.key_tf(fs, rz=a.rz); a.key_tf(fe, rz=new); a.rz = new
            elif what == 'senalar':
                if obj_ is not None and obj_ != 'camara':
                    tgt = actors[obj_].pos if isinstance(obj_, str) else Vector(obj_)
                    d = tgt - a.pos
                    new = shortest(a.rz, math.atan2(d.y, d.x))       # brazo izquierdo (+X local) hacia el objetivo
                    a.key_tf(fs, rz=a.rz); a.key_tf(fs + 6, rz=new); a.rz = new
                a.clips.append(('senalar', fs, fe))
            elif what in ('saludar', 'celebrar'):
                a.clips.append((what, fs, fe))
        else:
            if what in ('abrir', 'cerrar'):
                lid = next(o for k, o in a.parts.items() if 'tapa' in k)
                lid.rotation_mode = 'XYZ'
                ang = (0, math.radians(-100)) if what == 'abrir' else (math.radians(-100), 0)
                set_interp('BEZIER')
                lid.rotation_euler.x = ang[0]; lid.keyframe_insert('rotation_euler', index=0, frame=fs)
                lid.rotation_euler.x = ang[1]; lid.keyframe_insert('rotation_euler', index=0, frame=fe)
                set_interp('LINEAR')
            elif what in ('aparecer', 'desaparecer'):
                set_interp('BEZIER')
                seq = [(fs, 0), (fs + int((fe - fs) * 0.7), 1.15), (fe, 1)] if what == 'aparecer' else \
                      [(fs, 1), (fs + int((fe - fs) * 0.3), 1.15), (fe, 0)]
                for f, s in seq:
                    a.obj.scale = (s, s, s); a.obj.keyframe_insert('scale', frame=f)
                set_interp('LINEAR')
            elif what == 'girar':
                v = ac.get('vueltas', 1)
                a.key_tf(fs, rz=a.rz); a.rz += 2 * math.pi * v; a.key_tf(fe, rz=a.rz)
            elif what == 'mover_a':
                dest = Vector(ac['destino']) if isinstance(ac['destino'], list) else actors[ac['destino']].pos
                a.key_tf(fs, loc=a.pos); a.key_tf(fe, loc=dest); a.pos = dest

    # --- NLA de personajes: idle de base + acciones encima
    for a in actors.values():
        if not a.arm:
            continue
        ad = a.arm.animation_data
        for tr in list(ad.nla_tracks):
            ad.nla_tracks.remove(tr)
        acts = {}
        for act in bpy.data.actions:
            for nm in ('idle', 'saludar', 'caminar', 'celebrar', 'senalar'):
                if act.name.startswith(nm):
                    acts[nm] = act
        obj_action = ad.action
        base = ad.nla_tracks.new(); base.name = 'base'
        add_strip(base, 'idle', 1, acts['idle'], repeat=math.ceil(total / 48) + 1, hold=True)
        tracks = []
        for nm, fs, fe in sorted(a.clips, key=lambda c: c[1]):
            tr = next((t for t in tracks if t['end'] <= fs), None)
            if tr is None:
                t = ad.nla_tracks.new(); t.name = f'acciones{len(tracks) + 1}'
                tr = {'t': t, 'end': 0}
                tracks.append(tr)
            act = acts[nm]
            n = act.frame_range[1] - act.frame_range[0]
            if nm == 'caminar':
                add_strip(tr['t'], nm, fs, act, repeat=max(0.5, (fe - fs) / n), blend=4)
            else:
                add_strip(tr['t'], nm, fs, act, scale=max(0.3, (fe - fs) / n), blend=5)
            tr['end'] = fe + 1
        ad.action = obj_action
    return actors, planos, fps, total


def add_strip(track, name, start, act, repeat=1.0, scale=1.0, blend=0, hold=False):
    s = track.strips.new(name, int(start), act)
    try:
        if getattr(s, 'action_slot', None) is None and len(act.slots):
            s.action_slot = act.slots[0]
    except Exception:
        pass
    s.scale = scale
    s.repeat = repeat
    s.extrapolation = 'HOLD' if hold else 'NOTHING'
    L = s.frame_end - s.frame_start
    if blend:
        b = min(blend, L / 3)
        s.blend_in = s.blend_out = b
    return s


# ================================================================ cámara
def frame_targets(actors, targets):
    lo = Vector((1e9,) * 3); hi = Vector((-1e9,) * 3)
    for t in targets:
        a = actors[t]
        l = a.obj.matrix_world.translation
        s = a.obj.scale.x if a.obj.scale.x > 0 else 1
        lo_ = Vector((l.x - a.w / 2, l.y - a.d / 2, l.z)); hi_ = Vector((l.x + a.w / 2, l.y + a.d / 2, l.z + a.h * max(s, 1)))
        lo = Vector(map(min, lo, lo_)); hi = Vector(map(max, hi, hi_))
    return lo, hi


def camera_for(lo, hi, cam, u, actors, targets):
    enc = cam.get('encuadre', 'medio')
    az = math.radians(ANGULOS[cam.get('angulo', 'frontal')])
    el = math.radians(ALTURAS[cam.get('altura', 'normal')])
    mov = cam.get('movimiento', 'fijo')
    if mov == 'orbita':
        az += math.radians(-22 + 44 * ease(u))
    lo, hi = lo.copy(), hi.copy()
    h = hi.z - lo.z
    if enc == 'general':
        cx = (lo.x + hi.x) / 2 * 0.6
        lo.x, hi.x = min(lo.x, cx - 1.2), max(hi.x, cx + 1.2)
        lo.z, hi.z = 0.0, max(hi.z, 1.9)
        hi.y = max(hi.y, 1.9)
        margin = 0.95
    elif enc == 'medio':
        margin = 0.78
    else:
        single = len(targets) == 1 and actors[targets[0]].tipo == 'personaje'
        if single:      # cara: recortar al tercio superior
            cx, cy = (lo.x + hi.x) / 2, (lo.y + hi.y) / 2
            lo = Vector((cx - 0.22, cy - 0.15, lo.z + h * 0.42)); hi = Vector((cx + 0.22, cy + 0.15, hi.z - h * 0.02))
            margin = 0.95
        else:
            margin = 0.82
    c = (lo + hi) / 2
    d = Vector((math.sin(az) * math.cos(el), -math.cos(az) * math.cos(el), math.sin(el)))
    f = -d
    r = f.cross(Vector((0, 0, 1))).normalized()
    up = r.cross(f)
    th, tv = math.tan(HFOV / 2) * margin, math.tan(VFOV / 2) * margin
    dist = 0.45
    for x in (lo.x, hi.x):
        for y in (lo.y, hi.y):
            for z in (lo.z, hi.z):
                q = Vector((x, y, z)) - c
                dist = max(dist, q.dot(d) + abs(q.dot(r)) / th, q.dot(d) + abs(q.dot(up)) / tv)
    if mov == 'acercar':
        dist *= 1.25 - 0.3 * ease(u)
    elif mov == 'alejar':
        dist *= 0.95 + 0.3 * ease(u)
    pos = c + d * dist
    if mov in ('paneo_izq', 'paneo_der'):
        k = (0.5 - ease(u)) if mov == 'paneo_izq' else (ease(u) - 0.5)
        shift = r * k * dist * 0.35
        pos += shift; c += shift
    pos.z = max(0.25, min(3.0, pos.z))
    pos.x = max(-3.3, pos.x)
    pos.y = max(-2.9, pos.y)          # no salir de la sala (se vería el borde del techo y del suelo)
    return pos, c


def animate_camera(actors, planos, total):
    sc = bpy.context.scene
    cd = bpy.data.cameras.new('camara'); cd.lens = LENS; cd.clip_start = 0.02; cd.clip_end = 60
    cam = bpy.data.objects.new('camara', cd); sc.collection.objects.link(cam); sc.camera = cam
    every = [a.id for a in actors.values()]
    for p, f0, f1 in planos:
        c = p.get('camara', {})
        tg = c.get('objetivo') or every
        tg = tg if isinstance(tg, list) else [tg]
        mov = c.get('movimiento', 'fijo')
        if mov != 'seguir':
            sc.frame_set(f0); a0 = frame_targets(actors, tg)
            sc.frame_set(f1); a1 = frame_targets(actors, tg)
            static = (Vector(map(min, a0[0], a1[0])), Vector(map(max, a0[1], a1[1])))
        sm = None
        for f in range(f0, f1 + 1):
            u = (f - f0) / max(1, f1 - f0)
            if mov == 'seguir':
                sc.frame_set(f); lo, hi = frame_targets(actors, tg)
            else:
                lo, hi = static
            pos, look = camera_for(lo, hi, c, u, actors, tg)
            if mov == 'seguir':
                sm = (pos, look) if sm is None else (sm[0].lerp(pos, 0.12), sm[1].lerp(look, 0.15))
                pos, look = sm
            cam.location = pos
            look_at(cam, look)
            cam.keyframe_insert('location', frame=f)
            cam.keyframe_insert('rotation_euler', frame=f)
    return cam


# ================================================================ textos
def add_texts(cam, planos):
    font = bpy.data.fonts.load(FONT) if os.path.exists(FONT) else None
    dz = 0.15
    half_h, half_w = dz * math.tan(VFOV / 2), dz * math.tan(HFOV / 2)
    white = mat('texto_blanco', '#FFFFFF', emit='#FFFFFF', emit_strength=2.2)
    plate = mat('texto_fondo', '#0E6E6C', rough=1, emit='#0F7C79', emit_strength=1.4)
    for i, (p, f0, f1) in enumerate(planos):
        t = p.get('texto')
        if not t or not t.get('contenido'):
            continue
        lines = textwrap.wrap(t['contenido'], 22)
        size = half_w * 2 * 0.82 / 22 / 0.6
        td = bpy.data.curves.new(f'texto{i}', 'FONT')
        td.body = '\n'.join(lines)
        td.align_x, td.align_y = 'CENTER', 'CENTER'
        td.size = size
        td.space_line = 1.05
        if font:
            td.font = font
        to = bpy.data.objects.new(f'texto{i}', td)
        to.data.materials.append(white)
        holder = bpy.data.objects.new(f'texto_grupo{i}', None)
        for o in (holder, to):
            bpy.context.scene.collection.objects.link(o)
        bpy.context.view_layer.update()
        tw, th = to.dimensions.x, to.dimensions.y
        bpy.ops.mesh.primitive_plane_add(size=1)
        pl = bpy.context.active_object
        pl.scale = (tw + size * 1.2, size * 1.25 * len(lines) + size * 0.9, 1)
        pl.data.materials.append(plate)
        ypos = half_h * (0.62 if t.get('posicion', 'abajo') == 'arriba' else -0.6)
        holder.parent = cam
        holder.location = (0, ypos, -dz)
        to.parent = holder; to.location = (0, size * 0.12, 0.0004)
        pl.parent = holder; pl.location = (0, 0, 0)
        set_interp('BEZIER')
        for f, s in ((f0 - 1, 0), (f0 + 1, 0), (f0 + 6, 1), (f1 - 4, 1), (f1, 0)):
            if f < 1:
                continue
            holder.scale = (s, s, s); holder.keyframe_insert('scale', frame=f)
        set_interp('LINEAR')


# ================================================================ luces y render
def lights():
    box("lab_suelo_ext", (30, 30, 0.02), (0, 0, -0.0105), m=mat("lab_suelo", '#D5DDE3', rough=0.35))
    box("lab_techo", (30, 30, 0.05), (0, 0, 3.22), m=mat("lab_techo", '#F2F4F6', rough=0.9))
    for x in (-1.5, 1.5):
        box(f"lab_plafon{x:+.0f}", (1.2, 0.6, 0.02), (x, 0.3, 3.19), m=mat("lab_plafon", '#FFFFFF', emit='#FFFFFF', emit_strength=3))
    for nm, loc, tgt, en, sz in (("techo1", (-1.0, 0.6, 3.0), (-0.3, 1.0, 0.5), 120, 1.6),
                                 ("techo2", (1.2, 0.6, 3.0), (0.5, 1.0, 0.5), 120, 1.6),
                                 ("key", (1.6, -1.6, 1.9), (0, 0.3, 0.6), 110, 1.2),
                                 ("fill", (-2.0, -1.2, 1.2), (0, 0.3, 0.6), 35, 2.0)):
        ld = bpy.data.lights.new(nm, 'AREA'); ld.energy = en; ld.size = sz
        o = bpy.data.objects.new(nm, ld); bpy.context.scene.collection.objects.link(o)
        o.location = loc; look_at(o, tgt)


def render_setup(calidad):
    q = CALIDAD[calidad]
    setup_render(q['res'], q['samples'], bg='#DDE6EC')
    sc = bpy.context.scene
    sc.world.node_tree.nodes['Background'].inputs[1].default_value = 0.25
    sc.cycles.max_bounces = q['bounces']
    sc.cycles.transmission_bounces = q['bounces']
    sc.cycles.glossy_bounces = min(4, q['bounces'])
    sc.cycles.use_adaptive_sampling = True
    sc.render.use_persistent_data = True
    sc.render.threads_mode = 'AUTO'
    sc.cycles.caustics_reflective = sc.cycles.caustics_refractive = False
    sc.cycles.use_auto_tile = False
    if calidad == 'borrador':
        sc.cycles.use_adaptive_sampling = False
        sc.cycles.denoiser = 'OPENIMAGEDENOISE'
        sc.cycles.texture_limit_render = '512'
        sc.render.use_simplify = True
        sc.render.simplify_subdivision_render = 0


def plan(guion):
    """Planos con su rango de fotogramas, sin montar la escena."""
    fps = guion.get('formato', {}).get('fps', 24)
    t0, out = 0.0, []
    for i, p in enumerate(guion['planos'], 1):
        f0, f1 = round(t0 * fps) + 1, round((t0 + p['duracion']) * fps)
        out.append(dict(n=i, f0=f0, f1=f1, duracion=p['duracion'], texto=(p.get('texto') or {}).get('contenido', '')))
        t0 += p['duracion']
    return out, fps


def _codec():
    """Elige el mejor codificador de vídeo que tenga el ffmpeg instalado (el de Fedora no trae libx264)."""
    try:
        enc = subprocess.run(['ffmpeg', '-hide_banner', '-encoders'], capture_output=True, text=True).stdout
    except FileNotFoundError:
        sys.exit("✘ No encuentro ffmpeg. Instálalo: conda install -c conda-forge ffmpeg")
    if ' libx264 ' in enc:
        return ['-c:v', 'libx264', '-preset', 'veryfast', '-crf', '20']
    if ' libopenh264 ' in enc:
        return ['-c:v', 'libopenh264', '-b:v', '6M']
    return ['-c:v', 'mpeg4', '-q:v', '3']


def encode(frames_dir, start, fps, salida):
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-framerate', str(fps), '-start_number', str(start),
                    '-i', os.path.join(frames_dir, 'f_%04d.png'), *_codec(),
                    '-pix_fmt', 'yuv420p', '-movflags', '+faststart', salida], check=True)


def main():
    args = sys.argv[1:]
    if len(args) < 2 and not (args and '--info' in args):
        print(__doc__); sys.exit(1)
    guion = json.load(open(args[0], encoding='utf-8'))
    errs = validar(guion)
    if errs:
        print("GUION NO VÁLIDO:"); [print(" -", e) for e in errs]; sys.exit(2)
    if '--validar' in args:
        print("Guion válido"); return
    if '--info' in args:
        pl, fps = plan(guion)
        for p in pl:
            print(f"PLANO|{p['n']}|{p['f0']}|{p['f1']}|{p['duracion']}|{p['texto']}")
        return
    salida = os.path.abspath(args[1])
    calidad = args[args.index('--calidad') + 1] if '--calidad' in args else guion.get('formato', {}).get('calidad', 'borrador')
    t = time.time()
    actors, planos, fps, total = build(guion, calidad)
    cam = animate_camera(actors, planos, total)
    add_texts(cam, planos)
    lights()
    render_setup(calidad)
    sc = bpy.context.scene
    print(f"▶ Escena montada: {len(actors)} actores, {len(planos)} planos, {total} fotogramas ({total / fps:.1f} s)")
    if '--blend' in args:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.splitext(salida)[0] + '.blend')
    if '--fotograma' in args:
        sc.frame_set(int(args[args.index('--fotograma') + 1]))
        sc.render.filepath = salida
        bpy.ops.render.render(write_still=True)
        print("▶ OK", salida); return
    if '--previas' in args:                       # una imagen del centro de cada plano
        os.makedirs(salida, exist_ok=True)
        for i, (p, f0, f1) in enumerate(planos, 1):
            sc.frame_set((f0 + f1) // 2)
            sc.render.filepath = os.path.join(salida, f'plano_{i:02d}.png')
            bpy.ops.render.render(write_still=True)
            print(f"▶ Previa plano {i}/{len(planos)} lista")
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', os.path.join(salida, 'plano_%02d.png'),
                        '-vf', f'tile={len(planos)}x1', os.path.join(salida, 'todas.png')], check=False)
        print("▶ OK", salida); return
    start, end = 1, total
    if '--frames' in args:
        a_, b_ = args[args.index('--frames') + 1].split('-'); start, end = int(a_), int(b_)
    sc.frame_start, sc.frame_end = start, end
    frames = os.path.join(os.path.dirname(salida), '.fotogramas_' + os.path.splitext(os.path.basename(salida))[0])
    os.makedirs(frames, exist_ok=True)
    sc.render.filepath = os.path.join(frames, 'f_')
    sc.render.use_file_extension = True
    sc.render.use_overwrite = False          # permite reanudar un render interrumpido
    n = end - start + 1
    state = {'i': len([f for f in os.listdir(frames) if f.endswith('.png')]), 't': time.time()}

    def progreso(scene, *_):
        state['i'] += 1
        el = time.time() - state['t']
        print(f"▶ Fotograma {min(state['i'], n)}/{n}", flush=True)
    bpy.app.handlers.render_post.append(progreso)
    bpy.ops.render.render(animation=True)
    encode(frames, start, fps, salida)
    shutil.rmtree(frames, ignore_errors=True)
    print(f"▶ OK {salida}  ({time.time() - t:.0f} s)")


if __name__ == '__main__':
    main()
