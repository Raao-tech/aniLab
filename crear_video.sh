#!/usr/bin/env bash
# ============================================================================
#  aniLab — crea vídeos 3D verticales a partir de guiones JSON
#  Uso:  ./crear_video.sh            (menú interactivo)
#        ./crear_video.sh --instalar (solo prepara el entorno)
#  Requisito previo único: Miniconda (o Anaconda / Miniforge) instalado.
# ============================================================================
set -uo pipefail
cd "$(dirname "$(readlink -f "$0")")" || exit 1

ENV_NAME="anilab"
PY_VERSION="3.13"          # bpy 5.3 exige exactamente Python 3.13
LOG="videos/registro.log"
mkdir -p videos guiones recursos/modelos_nuevos

if [ -t 1 ]; then B=$'\e[1m'; V=$'\e[32m'; R=$'\e[31m'; A=$'\e[33m'; C=$'\e[36m'; N=$'\e[0m'; else B=''; V=''; R=''; A=''; C=''; N=''; fi
titulo() { echo; echo "${B}${C}== $* ==${N}"; }
ok()     { echo "${V}✔ $*${N}"; }
aviso()  { echo "${A}⚠ $*${N}"; }
error()  { echo "${R}✘ $*${N}"; }
preguntar_sn() {  # $1 pregunta, $2 valor por defecto (s/n)
    local r; read -r -p "$1 [$( [ "$2" = s ] && echo S/n || echo s/N )]: " r
    r=${r:-$2}; [[ "$r" =~ ^[sSyY] ]]
}
pausa() { read -r -p "Pulsa Enter para continuar…" _; }

# ---------------------------------------------------------------- entorno
preparar_entorno() {
    if [ -n "${ANILAB_PYTHON:-}" ]; then PY="$ANILAB_PYTHON"; return 0; fi   # usuarios avanzados

    local base=""
    if command -v conda >/dev/null 2>&1; then
        base="$(conda info --base 2>/dev/null)"
    else
        for d in "$HOME/miniconda3" "$HOME/anaconda3" "$HOME/miniforge3" "/opt/conda"; do
            [ -x "$d/bin/conda" ] && base="$d" && break
        done
    fi
    if [ -z "$base" ]; then
        error "No encuentro conda en este ordenador."
        echo "Instala Miniconda (una sola vez) y vuelve a ejecutar este script:"
        echo "  wget https://repo.anaconda.com/miniconda/Miniconda3-latest-Linux-x86_64.sh"
        echo "  bash Miniconda3-latest-Linux-x86_64.sh      # acepta todo y reinicia la terminal"
        exit 1
    fi
    # shellcheck disable=SC1091
    source "$base/etc/profile.d/conda.sh"

    if ! conda env list | awk '{print $1}' | grep -qx "$ENV_NAME"; then
        titulo "Primera vez: hay que instalar el entorno (~1 GB, unos minutos)"
        preguntar_sn "¿Instalar ahora?" s || exit 0
        conda create -y -n "$ENV_NAME" --override-channels -c conda-forge "python=$PY_VERSION" ffmpeg || {
            error "Falló la creación del entorno conda."; exit 1; }
    fi
    conda activate "$ENV_NAME" || { error "No pude activar el entorno '$ENV_NAME'."; exit 1; }
    PY="python"
    if ! $PY -c "import bpy" >/dev/null 2>&1; then
        echo "Instalando Blender para Python (bpy)…"
        $PY -m pip install -r requirements.txt || { error "Falló pip install."; exit 1; }
    fi
    if [ ! -x "${CONDA_PREFIX:-/nonexistent}/bin/ffmpeg" ]; then   # el ffmpeg del sistema puede venir recortado
        echo "Instalando ffmpeg completo en el entorno…"
        conda install -y --override-channels -c conda-forge ffmpeg || { error "Falló la instalación de ffmpeg."; exit 1; }
    fi
}

# Ejecuta el motor mostrando solo lo importante; el detalle completo queda en videos/registro.log
ejecutar() {
    echo "----- $(date '+%F %T')  $*" >> "$LOG"
    local inicio=$SECONDS
    "$PY" "$@" 2>&1 | tee -a "$LOG" | { prog=0; while IFS= read -r l; do
        case "$l" in
            *CUEW*|*"INFO:"*) continue ;;              # avisos normales (sin gráfica NVIDIA, importador)
            *"▶ Fotograma"*) printf "\r  %s   " "${l#*▶ }"; prog=1; continue ;;
            *"▶"*) msg="  ${l#*▶ }" ;;
            *"GUION NO VÁLIDO"*|" - "*|*Traceback*|*Error*|*rror:*) msg="${R}${l}${N}" ;;
            *) continue ;;
        esac
        [ "$prog" = 1 ] && echo && prog=0
        echo "$msg"
    done; [ "$prog" = 1 ] && echo; }
    local estado=${PIPESTATUS[0]}
    DURACION=$((SECONDS - inicio))
    if [ "$estado" -ne 0 ]; then
        if ! tail -n 40 "$LOG" | grep -q "GUION NO VÁLIDO"; then   # los errores de guion ya se han mostrado
            error "Algo falló. Últimas líneas del registro ($LOG):"
            tail -n 15 "$LOG"
        fi
        return 1
    fi
}

# ---------------------------------------------------------------- utilidades
elegir_guion() {
    mapfile -t GUIONES < <(ls guiones/*.json 2>/dev/null)
    if [ ${#GUIONES[@]} -eq 0 ]; then
        error "No hay guiones en la carpeta guiones/. Crea uno con la IA (opción 3 del menú)."; return 1
    fi
    titulo "Guiones disponibles"
    local i=1
    for g in "${GUIONES[@]}"; do
        local info
        info=$("$PY" -c "
import json,sys
try:
    d=json.load(open(sys.argv[1],encoding='utf-8'))
    print(f\"{d.get('titulo','(sin título)')}  ·  {sum(p.get('duracion',0) for p in d.get('planos',[])):.1f} s\")
except Exception as e: print('(JSON roto:', e, ')')" "$g")
        printf "  %2d) %-32s %s\n" "$i" "$(basename "$g")" "$info"
        i=$((i + 1))
    done
    local n; read -r -p "Número del guion: " n
    if ! [[ "$n" =~ ^[0-9]+$ ]] || [ "$n" -lt 1 ] || [ "$n" -gt ${#GUIONES[@]} ]; then error "Opción no válida"; return 1; fi
    GUION="${GUIONES[$((n - 1))]}"
    NOMBRE="$(basename "$GUION" .json)"
}

seg_por_fotograma() {  # estimación guardada de renders anteriores
    local f=".velocidad_$1"
    if [ -f "$f" ]; then cat "$f"; elif [ "$1" = final ]; then echo 45; else echo 6; fi
}

registrar_modelos() {
    titulo "Modelos 3D nuevos"
    echo "Pon en ${B}recursos/modelos_nuevos/${N} los modelos nuevos:"
    echo "  · scripts .py hechos por una IA con docs/CONTEXTO_MODELOS_IA.md, o"
    echo "  · archivos .glb (opcional: un .json con el mismo nombre con \"tipo\" y \"descripcion\")."
    local hay; hay=$(ls recursos/modelos_nuevos/*.py recursos/modelos_nuevos/*.glb 2>/dev/null | wc -l)
    if [ "$hay" -eq 0 ]; then
        aviso "Ahora mismo la carpeta está vacía."
        preguntar_sn "¿Ya los has copiado? (comprobar de nuevo)" s || return 0
        hay=$(ls recursos/modelos_nuevos/*.py recursos/modelos_nuevos/*.glb 2>/dev/null | wc -l)
        [ "$hay" -eq 0 ] && { aviso "Sigue vacía. Vuelve cuando los tengas."; return 0; }
    fi
    ejecutar herramientas/registrar_modelos.py || aviso "Algún modelo no se pudo registrar (mira el mensaje de arriba)."
    ejecutar herramientas/generar_contexto.py
    ok "Catálogo actualizado. Si vas a pedir guiones a una IA, usa el contexto nuevo (docs/CONTEXTO_GUIONES_IA.md)."
}

contexto_ia() {
    "$PY" herramientas/generar_contexto.py >/dev/null 2>&1
    titulo "Contexto para pedir cosas a cualquier IA (ChatGPT, Gemini, Claude…)"
    echo "  1) Para escribir un GUION nuevo       → docs/CONTEXTO_GUIONES_IA.md"
    echo "  2) Para crear un MODELO 3D nuevo      → docs/CONTEXTO_MODELOS_IA.md"
    local n f; read -r -p "¿Cuál? (1/2): " n
    case "$n" in 1) f=docs/CONTEXTO_GUIONES_IA.md ;; 2) f=docs/CONTEXTO_MODELOS_IA.md ;; *) return 0 ;; esac
    if command -v wl-copy >/dev/null 2>&1; then wl-copy < "$f" && ok "Copiado al portapapeles."
    elif command -v xclip >/dev/null 2>&1; then xclip -selection clipboard < "$f" && ok "Copiado al portapapeles."
    elif command -v pbcopy >/dev/null 2>&1; then pbcopy < "$f" && ok "Copiado al portapapeles."
    else echo "Abre el archivo $f y copia todo su contenido."; fi
    echo "Pégalo en la IA y, debajo, escribe tu idea."
    if [ "$n" = 1 ]; then echo "Guarda el JSON que te dé en ${B}guiones/<nombre>.json${N}."
    else echo "Guarda el script que te dé en ${B}recursos/modelos_nuevos/<nombre>.py${N} y usa la opción 2 del menú."; fi
}

abrir() {
    if command -v xdg-open >/dev/null 2>&1; then xdg-open "$1" >/dev/null 2>&1 &
    elif command -v open >/dev/null 2>&1; then open "$1"
    else echo "Ábrelo desde la carpeta: $1"; fi
}

# ---------------------------------------------------------------- crear vídeo
crear_video() {
    elegir_guion || return

    if preguntar_sn "¿Este guion usa modelos 3D nuevos que todavía no has añadido?" n; then
        registrar_modelos
    fi

    echo "Comprobando el guion…"
    if ! ejecutar motor.py "$GUION" --validar; then
        aviso "Copia los errores de arriba en la IA con la que hiciste el guion y pídele que lo corrija."
        aviso "Si dice 'asset desconocido', falta añadir ese modelo (opción 2 del menú)."
        return
    fi
    ok "Guion válido"

    mapfile -t PLANOS < <("$PY" motor.py "$GUION" --info 2>/dev/null | grep '^PLANO|')
    local total; total=$(echo "${PLANOS[-1]}" | cut -d'|' -f4)
    local sb; sb=$(seg_por_fotograma borrador)

    titulo "¿Qué quieres hacer con «$NOMBRE»?"
    echo "  1) Vista previa: una imagen de cada plano  (~$(( ${#PLANOS[@]} * 15 / 60 + 1 )) min)"
    echo "  2) Probar un solo plano en vídeo"
    echo "  3) Vídeo completo                           ($total fotogramas)"
    local modo; read -r -p "Opción (1/2/3): " modo

    if [ "$modo" = 1 ]; then
        local dir="videos/${NOMBRE}_previas"
        ejecutar motor.py "$GUION" "$dir" --previas --calidad borrador || return
        ok "Previas en $dir/  (todas.png las muestra juntas)"
        preguntar_sn "¿Abrir la imagen?" s && abrir "$dir/todas.png"
        return
    fi

    local rango="" sufijo="" n_frames=$total
    if [ "$modo" = 2 ]; then
        titulo "Planos"
        for p in "${PLANOS[@]}"; do
            IFS='|' read -r _ n f0 f1 dur txt <<< "$p"
            printf "  %d) %4s s  fotogramas %3d-%-3d  %s\n" "$n" "$dur" "$f0" "$f1" "$txt"
        done
        local np; read -r -p "Número de plano: " np
        local linea; linea=$(printf '%s\n' "${PLANOS[@]}" | awk -F'|' -v n="$np" '$2==n')
        [ -z "$linea" ] && { error "Plano no válido"; return; }
        IFS='|' read -r _ _ f0 f1 _ _ <<< "$linea"
        rango="$f0-$f1"; sufijo="_plano$np"; n_frames=$((f1 - f0 + 1))
    elif [ "$modo" != 3 ]; then
        error "Opción no válida"; return
    fi

    titulo "Calidad"
    local sf; sf=$(seg_por_fotograma final)
    echo "  1) Borrador 432x768    (~$(( n_frames * sb / 60 + 1 )) min) — para revisar"
    echo "  2) Final   1080x1920   (~$(( n_frames * sf / 60 + 1 )) min) — para publicar"
    local q calidad; read -r -p "Opción (1/2): " q
    if [ "$q" = 2 ]; then calidad=final; else calidad=borrador; fi

    local salida="videos/${NOMBRE}${sufijo}_${calidad}.mp4"
    echo "Renderizando… puedes dejarlo trabajando. Si lo cortas (Ctrl+C), al repetir lo mismo continúa donde iba."
    if [ -n "$rango" ]; then
        ejecutar motor.py "$GUION" "$salida" --calidad "$calidad" --frames "$rango" || return
    else
        ejecutar motor.py "$GUION" "$salida" --calidad "$calidad" || return
    fi
    [ "$n_frames" -gt 0 ] && [ "$DURACION" -gt 0 ] && echo $(( (DURACION + n_frames - 1) / n_frames )) > ".velocidad_$calidad"
    ok "Vídeo listo: $salida  ($((DURACION / 60)) min $((DURACION % 60)) s)"
    preguntar_sn "¿Abrir el vídeo?" s && abrir "$salida"
}

# ---------------------------------------------------------------- inicio
preparar_entorno
[ "${1:-}" = "--instalar" ] && { ok "Entorno listo."; exit 0; }

while true; do
    titulo "aniLab · vídeos 3D para laboratorios"
    echo "  1) Crear un vídeo a partir de un guion"
    echo "  2) Añadir modelos 3D nuevos"
    echo "  3) Contexto para pedir guiones o modelos a una IA"
    echo "  4) Salir"
    read -r -p "Opción: " op || exit 0
    case "$op" in
        1) crear_video ;;
        2) registrar_modelos ;;
        3) contexto_ia ;;
        4|q|Q) exit 0 ;;
        *) error "Opción no válida" ;;
    esac
done
