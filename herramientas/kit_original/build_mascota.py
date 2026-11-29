import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from lib import *
import mascota
OUT = os.path.join(os.path.dirname(__file__), 'out')
reset()
arm = mascota.build_mascota()
export_glb(f"{OUT}/modelos/mascota_gotita.glb", animations=True)
pose = os.environ.get('POSE', 'saludar'); frame = int(os.environ.get('FRAME', 12))
ad = arm.animation_data
ad.action = bpy.data.actions[pose]
try:
    ad.action_slot = ad.action.slots[0]
except Exception as e:
    print("slot", e)
bpy.context.scene.frame_set(frame)
preview_stage(f"{OUT}/previews/mascota_gotita{os.environ.get('SUFFIX','')}.png", samples=int(os.environ.get('SAMPLES', 32)),
              dir3=(0.45, -1, 0.3), fill=0.8)
print("OK mascota")
