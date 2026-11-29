"""Exporta el escenario y monta una escena de prueba importando los .glb (formato vertical Reels)."""
import sys, os, math
sys.path.insert(0, os.path.dirname(__file__))
from lib import *
import escenario

OUT = os.path.join(os.path.dirname(__file__), 'out')
S = int(os.environ.get('SAMPLES', 32))

reset()
escenario.build_escenario()
export_glb(f"{OUT}/modelos/escenario_laboratorio.glb")

# --- escena de prueba
reset()
bpy.ops.import_scene.gltf(filepath=f"{OUT}/modelos/escenario_laboratorio.glb")


def place(name, loc, rz=0.0, s=1.0):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=f"{OUT}/modelos/{name}.glb")
    new = [o for o in bpy.data.objects if o not in before]
    tops = [o for o in new if o.parent is None]
    for t in tops:
        t.location = loc
        t.rotation_mode = 'XYZ'
        t.rotation_euler = (math.radians(90) if t.rotation_mode == 'QUATERNION' else t.rotation_euler.x, 0, rz)
        t.rotation_euler = (0, 0, rz)
        t.scale = (s, s, s)
    return new


TOP = 0.9
place("centrifuga", (-0.78, 1.62, TOP), rz=math.radians(15))
place("microscopio", (-0.32, 1.6, TOP), rz=math.radians(10))
place("gradilla_tubos", (0.08, 1.5, TOP), rz=math.radians(-8))
place("micropipeta", (0.27, 1.52, TOP))
place("analizador", (0.85, 1.65, TOP), rz=math.radians(-12))
new = place("mascota_gotita", (0.02, 0.4, 0), rz=math.radians(10))
arm = [o for o in new if o.type == 'ARMATURE'][0]
pose = os.environ.get('POSE', 'saludar')
act = [a for a in bpy.data.actions if a.name.startswith(pose)][0]
ad = arm.animation_data or arm.animation_data_create()
for tr in ad.nla_tracks:
    tr.mute = True
ad.action = act
try:
    ad.action_slot = act.slots[0]
except Exception as e:
    print("slot", e)
bpy.context.scene.frame_set(int(os.environ.get('FRAME', 14)))

setup_render((int(os.environ.get('W', 720)), int(os.environ.get('H', 1280))), S, bg='#DDE6EC')
bpy.context.scene.world.node_tree.nodes['Background'].inputs[1].default_value = 0.25
cam_d = bpy.data.cameras.new("cam")
cam_d.lens = 32
cam = bpy.data.objects.new("cam", cam_d)
bpy.context.scene.collection.objects.link(cam)
cam.location = (0.1, -2.0, 0.95)
look_at(cam, (0.05, 1.0, 0.78))
bpy.context.scene.camera = cam
for nm, loc, tgt, en, sz in (("techo1", (-1.0, 0.6, 3.0), (-0.3, 1.0, 0.5), 120, 1.6),
                             ("techo2", (1.2, 0.6, 3.0), (0.5, 1.0, 0.5), 120, 1.6),
                             ("key", (1.6, -1.6, 1.9), (0, 0.3, 0.6), 110, 1.2),
                             ("fill", (-2.0, -1.2, 1.2), (0, 0.3, 0.6), 35, 2.0)):
    ld = bpy.data.lights.new(nm, 'AREA'); ld.energy = en; ld.size = sz
    o = bpy.data.objects.new(nm, ld); bpy.context.scene.collection.objects.link(o)
    o.location = loc; look_at(o, tgt)
bpy.context.scene.render.filepath = f"{OUT}/previews/escena_prueba_{pose}.png"
bpy.ops.render.render(write_still=True)
print("OK escena")
