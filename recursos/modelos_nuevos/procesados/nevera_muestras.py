import sys, os, math
sys.path.insert(0, os.getcwd())
from lib import *

ID = "nevera_muestras"
reset()
blanco = mat("plastico_blanco", '#F7F9FA', rough=0.35)
teal = mat("plastico_teal", '#14A3A0', rough=0.4)
negro = mat("negro_mate", '#24282D', rough=0.55)
vidrio = mat("vidrio", '#EAF6FA', rough=0.03, trans=1.0)
metal = mat("metal", '#C9CED4', rough=0.2, metal=1.0)
p = []
p.append(box(f"{ID}_cuerpo", (0.7, 0.65, 1.75), (0, 0, 0.925), m=blanco, bevel=0.03))
p.append(box(f"{ID}_zocalo", (0.66, 0.6, 0.05), (0, 0, 0.025), m=negro))
p.append(box(f"{ID}_franja", (0.705, 0.655, 0.04), (0, 0, 1.62), m=teal, bevel=0.008))
p.append(box(f"{ID}_cristal", (0.56, 0.01, 1.3), (0, -0.326, 0.9), m=vidrio, bevel=0.004))
for i, z in enumerate((0.45, 0.8, 1.15, 1.45)):
    p.append(box(f"{ID}_estante{i}", (0.6, 0.55, 0.012), (0, 0, z), m=metal))
    for j in range(5):
        p.append(cyl(f"{ID}_bote{i}_{j}", 0.025, 0.09, (-0.22 + j * 0.11, -0.05, z + 0.051),
                     m=mat(f"bote{j}", ['#C62828', '#F2C230', '#14A3A0', '#1E6FD9', '#7B3FA0'][j], 0.4)))
p.append(box(f"{ID}_tirador", (0.02, 0.03, 0.4), (0.3, -0.345, 0.95), m=metal, bevel=0.006))
p.append(box(f"{ID}_display", (0.14, 0.006, 0.05), (0, -0.328, 1.67),
             m=mat("display", '#0B2530', emit='#38E0C8', emit_strength=1.5)))
root(ID, p)
guardar_modelo(ID, "equipo", "Nevera vertical para muestras con puerta de cristal y estantes con botes de colores")
