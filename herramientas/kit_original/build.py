import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from lib import *
import props

OUT = os.path.join(os.path.dirname(__file__), 'out')
os.makedirs(f"{OUT}/modelos", exist_ok=True)
os.makedirs(f"{OUT}/previews", exist_ok=True)

BUILDERS = {
    'tubo_ensayo': (props.build_tubo, dict(dir3=(0.6, -1, 0.35), fill=0.9)),
    'gradilla_tubos': (props.build_gradilla, dict(dir3=(0.5, -1, 0.55), fill=0.75)),
    'microscopio': (props.build_microscopio, dict(dir3=(0.8, -1, 0.45), fill=0.85)),
    'centrifuga': (props.build_centrifuga, dict(dir3=(0.6, -1, 0.6), fill=0.85)),
    'analizador': (props.build_analizador, dict(dir3=(0.7, -1, 0.5), fill=0.8)),
    'micropipeta': (props.build_micropipeta, dict(dir3=(0.6, -1, 0.3), fill=0.85)),
    'frasco_reactivo': (props.build_frasco, dict(dir3=(0.6, -1, 0.4), fill=0.9)),
}

if __name__ == '__main__':
    names = sys.argv[1:] or list(BUILDERS)
    for n in names:
        fn, pv = BUILDERS[n]
        reset()
        fn()
        export_glb(f"{OUT}/modelos/{n}.glb")
        preview_stage(f"{OUT}/previews/{n}.png", samples=int(os.environ.get('SAMPLES', 32)), **pv)
        print("OK", n)
