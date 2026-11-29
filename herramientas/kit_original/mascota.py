"""Mascota 'Gotita': gota de sangre con rig simple y animaciones (idle, saludar, caminar, celebrar, señalar)."""
import math
from lib import *
from mathutils import Vector, Quaternion

RS, ZS, ZC = 0.47, 0.45, 0.67   # escala radial, semialtura, centro del cuerpo


def drop_pt(t, phi):
    r = math.sin(t) * math.sin(t / 2) * RS
    return Vector((r * math.cos(phi), r * math.sin(phi), ZC + math.cos(t) * ZS))


def drop_body(m):
    segs, rings = 64, 48
    prof = []
    for i in range(rings + 1):
        t = math.pi * i / rings
        r = math.sin(t) * math.sin(t / 2) * RS
        prof.append((r if 0 < i < rings else 0.0, ZC + math.cos(t) * ZS))
    prof.reverse()  # de abajo a arriba
    o = lathe("gotita_cuerpo", prof, m, segs=segs, angle=89)
    return o


def face_obj(o, t, phi, push=0.0):
    p = drop_pt(t, phi)
    n = Vector((math.cos(phi), math.sin(phi), 0.25)).normalized()
    o.location = p + n * push
    o.rotation_euler = (0, 0, phi + math.pi / 2)
    return o


def tag(o, group):
    vg = o.vertex_groups.new(name=group)
    vg.add(list(range(len(o.data.vertices))), 1.0, 'REPLACE')


def build_mascota():
    red = mat("gotita_rojo", '#D3161B', rough=0.3, coat=0.6)
    red2 = mat("gotita_rojo_osc", '#AE1016', rough=0.35, coat=0.4)
    wh = mat("gotita_blanco", '#FFFFFF', rough=0.3)
    bk = mat("gotita_negro", '#141418', rough=0.15, coat=1.0)
    pink = mat("gotita_mejillas", '#FF8A8A', rough=0.6)
    mouth = mat("gotita_boca", '#5A0E12', rough=0.5)
    teal = mat("gotita_teal", '#14A3A0', rough=0.4)
    groups = {}

    def g(o, grp):
        groups.setdefault(grp, []).append(o)
        return o

    g(drop_body(red), 'body')
    FRONT = -math.pi / 2
    for s, nm in ((1, 'L'), (-1, 'R')):
        phi = FRONT + s * 0.36
        e = face_obj(sphere(f"ojo_{nm}", 1, (0, 0, 0), scale=(0.075, 0.035, 0.1), m=wh), 1.42, phi, -0.005)
        apply_all(e); g(e, 'eyes')
        pu = face_obj(sphere(f"pupila_{nm}", 1, (0, 0, 0), scale=(0.045, 0.03, 0.06), m=bk), 1.46, phi - s * 0.02, 0.022)
        apply_all(pu); g(pu, 'eyes')
        hl = face_obj(sphere(f"brillo_{nm}", 1, (0, 0, 0), scale=(0.015, 0.012, 0.018), m=wh), 1.37, phi + 0.04, 0.042)
        apply_all(hl); g(hl, 'eyes')
        ch = face_obj(sphere(f"mejilla_{nm}", 1, (0, 0, 0), scale=(0.05, 0.015, 0.03), m=pink), 1.72, FRONT + s * 0.62, -0.002)
        apply_all(ch); g(ch, 'body')
    # sonrisa: medio toro
    bpy.ops.mesh.primitive_torus_add(major_radius=0.06, minor_radius=0.012, major_segments=48, minor_segments=12,
                                     rotation=(math.pi / 2, 0, 0))
    sm = bpy.context.active_object
    sm.name = "boca"
    apply_all(sm)
    bm = bmesh.new(); bm.from_mesh(sm.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z > 0.004], context='VERTS')
    bm.to_mesh(sm.data); bm.free()
    finish(sm, mouth, angle=80)
    face_obj(sm, 1.66, FRONT, -0.005)
    sm.rotation_euler = (0, 0, 0)
    sm.location.z += 0.04
    apply_all(sm); g(sm, 'body')
    # credencial
    bd = box("credencial", (0.09, 0.012, 0.11), (0, 0, 0), m=wh, bevel=0.01)
    face_obj(bd, 2.05, FRONT + 0.45, 0.0)
    bd.rotation_euler.x = math.radians(-18)
    apply_all(bd); g(bd, 'body')
    bs = box("credencial_banda", (0.091, 0.013, 0.025), (0, 0, 0), m=teal, bevel=0.004)
    face_obj(bs, 2.05, FRONT + 0.45, 0.0)
    bs.rotation_euler.x = math.radians(-18)
    bs.location.z += 0.035
    apply_all(bs); g(bs, 'body')
    # brazos y piernas
    bones = {}
    for s, nm in ((1, 'L'), (-1, 'R')):
        sh = Vector((s * 0.33, 0, 0.56))
        hand = sh + Vector((s * math.sin(math.radians(28)), 0, -math.cos(math.radians(28)))) * 0.26
        mid = (sh + hand) / 2
        d = hand - sh
        arm = cyl(f"brazo_{nm}", 0.04, d.length, mid, m=red2, verts=24)
        arm.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
        apply_all(arm); g(arm, f'arm.{nm}')
        sp = sphere(f"hombro_{nm}", 0.042, sh, m=red2, seg=24, rings=12); g(sp, f'arm.{nm}')
        gl = sphere(f"guante_{nm}", 0.062, hand, scale=(1, 0.9, 1.05), m=wh); g(gl, f'arm.{nm}')
        th = sphere(f"pulgar_{nm}", 0.025, hand + Vector((-s * 0.04, -0.035, 0.02)), m=wh, seg=24, rings=12)
        g(th, f'arm.{nm}')
        cu = cyl(f"puno_{nm}", 0.05, 0.03, sh + d * 0.83, m=wh, verts=24)
        cu.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
        apply_all(cu); g(cu, f'arm.{nm}')
        bones[f'arm.{nm}'] = (sh, hand, 'body')
        hip = Vector((s * 0.12, 0, 0.3))
        foot = Vector((s * 0.12, 0, 0.07))
        lg = cyl(f"pierna_{nm}", 0.045, (hip - foot).length, (hip + foot) / 2, m=red2, verts=24)
        g(lg, f'leg.{nm}')
        sh_ = sphere(f"zapato_{nm}", 1, (s * 0.12, -0.035, 0.05), scale=(0.075, 0.11, 0.055), m=teal); g(sh_, f'leg.{nm}')
        so = box(f"suela_{nm}", (0.14, 0.2, 0.02), (s * 0.12, -0.035, 0.01), m=wh, bevel=0.009); g(so, f'leg.{nm}')
        bones[f'leg.{nm}'] = (hip, foot, 'root')
    bones['root'] = (Vector((0, 0, 0)), Vector((0, 0, 0.15)), None)
    bones['body'] = (Vector((0, 0, 0.25)), Vector((0, 0, 1.0)), 'root')
    bones['eyes'] = (Vector((0, 0, ZC + math.cos(1.42) * ZS)), Vector((0, 0, ZC + math.cos(1.42) * ZS + 0.15)), 'body')

    # armadura
    ad = bpy.data.armatures.new("gotita_rig")
    arm_o = bpy.data.objects.new("gotita_rig", ad)
    bpy.context.scene.collection.objects.link(arm_o)
    from lib import _activate
    _activate(arm_o)
    bpy.ops.object.mode_set(mode='EDIT')
    for nm in ('root', 'body', 'eyes', 'arm.L', 'arm.R', 'leg.L', 'leg.R'):
        h, t, par = bones[nm]
        eb = ad.edit_bones.new(nm)
        eb.head, eb.tail = h, t
        eb.roll = 0
        if par:
            eb.parent = ad.edit_bones[par]
    bpy.ops.object.mode_set(mode='OBJECT')

    # unir malla con pesos rígidos
    objs = []
    for grp, lst in groups.items():
        for o in lst:
            apply_mods(o)
            tag(o, grp)
            objs.append(o)
    for x in bpy.context.selected_objects:
        x.select_set(False)
    for o in objs:
        o.select_set(True)
    body = groups['body'][0]
    bpy.context.view_layer.objects.active = body
    bpy.ops.object.join()
    body.name = "gotita_malla"
    mod = body.modifiers.new("rig", 'ARMATURE')
    mod.object = arm_o
    body.parent = arm_o
    arm_o.name = "mascota_gotita"
    make_actions(arm_o)
    return arm_o


# ---------------------------------------------------------------- animación
def _local_q(arm, bone, axis, ang):
    R = arm.data.bones[bone].matrix_local.to_3x3()
    ax = (R.inverted() @ Vector(axis)).normalized()
    return Quaternion(ax, math.radians(ang))


def _local_v(arm, bone, v):
    R = arm.data.bones[bone].matrix_local.to_3x3()
    return R.inverted() @ Vector(v)


def key(arm, f, bone, rot=None, loc=None, scale=None):
    pb = arm.pose.bones[bone]
    pb.rotation_mode = 'QUATERNION'
    if rot is not None:
        q = Quaternion()
        for axis, ang in rot:
            q = _local_q(arm, bone, axis, ang) @ q
        pb.rotation_quaternion = q
        pb.keyframe_insert('rotation_quaternion', frame=f)
    if loc is not None:
        pb.location = _local_v(arm, bone, loc)
        pb.keyframe_insert('location', frame=f)
    if scale is not None:
        pb.scale = scale
        pb.keyframe_insert('scale', frame=f)


def rest(arm, f):
    for b in arm.pose.bones:
        key(arm, f, b.name, rot=[], loc=(0, 0, 0), scale=(1, 1, 1))


Y = (0, 1, 0); X = (1, 0, 0); Z = (0, 0, 1)


def make_actions(arm):
    ad = arm.animation_data_create()
    defs = {}

    def idle(a):
        for f in (1, 49):
            rest(a, f)
        key(a, 13, 'body', rot=[(Y, 3)], scale=(1.02, 0.98, 1.02))
        key(a, 25, 'body', rot=[], scale=(1, 1, 1))
        key(a, 37, 'body', rot=[(Y, -3)], scale=(1.02, 0.98, 1.02))
        for s, nm in ((1, 'L'), (-1, 'R')):
            key(a, 25, f'arm.{nm}', rot=[(Y, -s * 6)])
        key(a, 30, 'eyes', scale=(1, 1, 1)); key(a, 32, 'eyes', scale=(1, 0.1, 1)); key(a, 34, 'eyes', scale=(1, 1, 1))
    defs['idle'] = idle

    def saludar(a):
        rest(a, 1); rest(a, 49)
        key(a, 8, 'arm.R', rot=[(Y, 140)])
        for i, f in enumerate(range(12, 42, 6)):
            key(a, f, 'arm.R', rot=[(Y, 125 if i % 2 == 0 else 160)])
        key(a, 44, 'arm.R', rot=[(Y, 140)])
        key(a, 10, 'body', rot=[(Y, -5)]); key(a, 40, 'body', rot=[(Y, -5)])
        key(a, 20, 'eyes', scale=(1, 1, 1)); key(a, 22, 'eyes', scale=(1, 0.15, 1)); key(a, 24, 'eyes', scale=(1, 1, 1))
    defs['saludar'] = saludar

    def caminar(a):
        for f, ph in ((1, 1), (7, 0), (13, -1), (19, 0), (25, 1)):
            key(a, f, 'leg.L', rot=[(X, -28 * ph)])
            key(a, f, 'leg.R', rot=[(X, 28 * ph)])
            key(a, f, 'arm.L', rot=[(X, 22 * ph)])
            key(a, f, 'arm.R', rot=[(X, -22 * ph)])
            key(a, f, 'root', loc=(0, 0, 0.035 if ph == 0 else 0.0))
            key(a, f, 'body', rot=[(Z, 4 * ph), (X, -4)])
    defs['caminar'] = caminar

    def celebrar(a):
        rest(a, 1); rest(a, 37)
        key(a, 6, 'root', loc=(0, 0, 0)); key(a, 6, 'body', scale=(1.08, 0.88, 1.08))
        for nm, s in (('L', -1), ('R', 1)):
            key(a, 6, f'arm.{nm}', rot=[(Y, s * 40)])
            key(a, 14, f'arm.{nm}', rot=[(Y, s * 155)])
            key(a, 26, f'arm.{nm}', rot=[(Y, s * 150)])
        key(a, 14, 'root', loc=(0, 0, 0.3)); key(a, 14, 'body', scale=(0.95, 1.08, 0.95))
        key(a, 22, 'root', loc=(0, 0, 0.0)); key(a, 22, 'body', scale=(1.1, 0.86, 1.1))
        key(a, 28, 'body', scale=(1, 1, 1))
    defs['celebrar'] = celebrar

    def senalar(a):
        rest(a, 1); rest(a, 49)
        for f in (10, 40):
            key(a, f, 'arm.L', rot=[(Y, -75), (Z, 10)])
            key(a, f, 'body', rot=[(Z, 12)])
        key(a, 25, 'arm.L', rot=[(Y, -82), (Z, 10)])
    defs['senalar'] = senalar

    for name, fn in defs.items():
        act = bpy.data.actions.new(name)
        act.use_fake_user = True
        ad.action = act
        fn(arm)
        tr = ad.nla_tracks.new()
        tr.name = name
        tr.strips.new(name, 1, act)
        tr.mute = True
        ad.action = None
    for b in arm.pose.bones:
        b.rotation_quaternion = (1, 0, 0, 0); b.location = (0, 0, 0); b.scale = (1, 1, 1)
