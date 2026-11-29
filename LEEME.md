# aniLab — vídeos 3D para laboratorios a partir de guiones

Crea vídeos verticales animados en 3D (Reels, TikTok, Shorts) con la mascota **Gotita** y equipos de laboratorio.
Los vídeos se describen en un **guion JSON** que cualquier IA puede escribir. Después, el motor (Blender, sin interfaz)
lo renderiza solo en tu ordenador.

## Requisito previo (una sola vez)
- **Linux o macOS** (en Windows: usar WSL).
- **Miniconda**. Si no lo tienes:
  ```bash
  wget https://repo.anaconda.com/miniconda/Miniconda3-latest-Linux-x86_64.sh
  bash Miniconda3-latest-Linux-x86_64.sh      # acepta todo y cierra/abre la terminal
  ```
No hace falta instalar Python, Blender ni ffmpeg: el script crea su propio entorno `anilab` con Python 3.13, Blender
(bpy 5.3) y ffmpeg, separado del resto del sistema.

## Uso
```bash
./crear_video.sh
```
La primera vez instala el entorno (~1 GB, unos minutos). Después muestra un menú:

1. **Crear un vídeo**: eliges el guion y luego:
   - *Vista previa*: una imagen de cada plano en 1–2 minutos, para revisar encuadres y textos.
   - *Un solo plano* en vídeo.
   - *Vídeo completo*, en calidad borrador (432×768, rápido) o final (1080×1920, para publicar).
2. **Añadir modelos 3D nuevos** (ver abajo).
3. **Contexto para la IA**: copia al portapapeles el texto que hay que pegar en ChatGPT, Gemini, Claude… para que
   escriba guiones o modelos correctos.

Los vídeos salen en `videos/`. Si un render se corta (Ctrl+C, apagón), al repetir lo mismo continúa donde iba.
El detalle técnico de cada ejecución queda en `videos/registro.log`.

## Crear un guion nuevo con cualquier IA (sin API ni pagos)
1. Menú → 3 → 1: copia el contexto de guiones (o abre `docs/CONTEXTO_GUIONES_IA.md`).
2. Pégalo en la IA y debajo escribe la idea, por ejemplo: *"Gotita presenta el Laboratorio Aro de Barinas, camina
   hasta el microscopio y celebra"*.
3. Guarda el JSON que te devuelva en `guiones/<nombre>.json`.
4. `./crear_video.sh` → 1. Si el guion tiene errores, el script los enseña: cópialos a la IA para que lo corrija.

## Añadir modelos 3D nuevos
Dos formas, las dos se dejan en `recursos/modelos_nuevos/`:
- **Pedírselo a una IA**: menú → 3 → 2, pega el contexto de modelos y describe el objeto. Guarda el script que te
  dé como `recursos/modelos_nuevos/<nombre>.py`.
- **Un `.glb` hecho fuera** (Blender, Sketchfab…). Opcionalmente, un `<nombre>.json` al lado:
  `{"tipo": "equipo", "descripcion": "Nevera de muestras"}`. Escala en metros.

Después, menú → 2. El modelo se mide, se registra en el catálogo y el contexto para la IA se actualiza solo.
Los personajes nuevos necesitan esqueleto y las animaciones `idle`, `saludar`, `caminar`, `celebrar` y `senalar`;
si no las traen, se registran como objeto.

## Estructura
```
crear_video.sh            ← lo único que hay que ejecutar
motor.py                  ← guion → escena → vídeo
guion_schema.py           ← formato del guion, validador y contexto para la IA
lib.py                    ← funciones de modelado (las usan los scripts de modelos)
guiones/                  ← guiones JSON (Aro, Nardo, ejemplo)
recursos/modelos/         ← modelos .glb      recursos/manifest.json ← catálogo
recursos/modelos_nuevos/  ← deja aquí modelos por registrar
docs/                     ← contextos para pegar en una IA
herramientas/             ← registro de modelos, generador de contexto, kit original
videos/                   ← resultados (no se sube a git)
prompt_a_guion.py         ← OPCIONAL: genera guiones con la API de Claude (requiere saldo y
                            pip install -r requirements-ia-opcional.txt)
```

## Uso directo del motor (avanzado)
```bash
conda activate anilab
python motor.py guiones/x.json --info                      # planos y fotogramas
python motor.py guiones/x.json videos/x.mp4 --validar
python motor.py guiones/x.json videos/prev --previas
python motor.py guiones/x.json videos/x.mp4 --calidad final [--frames 61-132] [--blend]
```
`--blend` guarda la escena montada para abrirla y retocarla en Blender.
Para usar otro Python en lugar del entorno conda: `ANILAB_PYTHON=/ruta/python ./crear_video.sh`.

## Tiempos orientativos (CPU, sin gráfica NVIDIA)
Borrador: 4–10 s por fotograma (12 s de vídeo ≈ 15–45 min). Final: mucho más. Con una gráfica NVIDIA baja mucho.
El script aprende la velocidad de tu equipo y ajusta sus estimaciones.
