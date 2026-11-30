"""
Fabrica los videos de listas a partir de texto.

Cada archivo de videos/*.yaml describe un video ("5 cosas"): el gancho, los
puntos y el cierre. Este programa lo arma con Remotion (carpeta video/), le pone
la musica, comprueba el volumen y lo deja en reels/<id>.mp4. Lo corre GitHub
Actions cada vez que cambia un texto, asi que para crear un video basta con
escribir su archivo: nadie tiene que abrir un programa de edicion.

    python videos.py              arma lo que haya cambiado
    python videos.py --todo       vuelve a armar todos
    python videos.py --revisar    solo comprueba los archivos de texto

Estos videos llevan musica y no llevan voz. Los videos narrados, con pantallas
grabadas de la app, se siguen haciendo aparte y se suben ya hechos a reels/.
"""
import argparse
import glob
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

RAIZ = os.path.dirname(os.path.abspath(__file__))
TEXTOS = os.path.join(RAIZ, "videos")
PROYECTO = os.path.join(RAIZ, "video")
REELS = os.path.join(RAIZ, "reels")
TEMAS = ("noche", "claro", "teal")
IDIOMAS = ("en", "es")

# Lo que cabe en pantalla. Un texto mas largo se saldria de su tarjeta.
MAX_GANCHO, MAX_SUB, MAX_TITULO, MAX_TEXTO, MAX_TEXTO_BURBUJA, MAX_CIERRE = 70, 60, 44, 170, 210, 60
# El volumen que el dueno aprobo: unos -19 dB de media, sin saturar.
VOLUMEN_MEDIO = (-22.0, -16.0)
VOLUMEN_PICO_MAX = -0.5


def leer_yaml(ruta):
    import yaml
    with open(ruta, encoding="utf-8") as fh:
        return yaml.safe_load(fh) or {}


def archivos_de_texto():
    return sorted(glob.glob(os.path.join(TEXTOS, "*.yaml")))


def leer_video(ruta):
    video = leer_yaml(ruta)
    video.setdefault("id", os.path.splitext(os.path.basename(ruta))[0])
    return video


def largo(texto):
    """Los caracteres que se ven: los asteriscos de *acento* no cuentan."""
    return len(str(texto or "").replace("*", "").strip())


def problemas_del_video(video):
    """Lo que impediria armar o publicar el video. Lista vacia = todo bien."""
    vid = video.get("id", "?")
    malos = []
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", str(vid)):
        malos.append(f"{vid}: el id solo lleva minusculas, numeros y guiones")
    if video.get("idioma", "en") not in IDIOMAS:
        malos.append(f"{vid}: idioma debe ser en o es")
    if video.get("tema", "noche") not in TEMAS:
        malos.append(f"{vid}: tema debe ser uno de {', '.join(TEMAS)}")
    if not str(video.get("caption", "")).strip():
        malos.append(f"{vid}: falta caption")
    for campo, tope in (("gancho", MAX_GANCHO), ("sub", MAX_SUB), ("cierre", MAX_CIERRE)):
        if not largo(video.get(campo)):
            malos.append(f"{vid}: falta {campo}")
        elif largo(video[campo]) > tope:
            malos.append(f"{vid}: {campo} tiene {largo(video[campo])} caracteres (maximo {tope})")
    for campo in ("chip", "etiqueta"):
        if not largo(video.get(campo)):
            malos.append(f"{vid}: falta {campo}")
    puntos = video.get("puntos") or []
    if not 3 <= len(puntos) <= 6:
        malos.append(f"{vid}: un video lleva de 3 a 6 puntos, tiene {len(puntos)}")
    tope_texto = MAX_TEXTO_BURBUJA if video.get("burbuja") else MAX_TEXTO
    for n, punto in enumerate(puntos, 1):
        punto = punto or {}
        if not largo(punto.get("cat")):
            malos.append(f"{vid}: punto {n}: falta cat")
        if not largo(punto.get("texto")):
            malos.append(f"{vid}: punto {n}: falta texto")
        elif largo(punto["texto"]) > tope_texto:
            malos.append(f"{vid}: punto {n}: el texto tiene {largo(punto['texto'])} caracteres (maximo {tope_texto})")
        if largo(punto.get("titulo")) > MAX_TITULO:
            malos.append(f"{vid}: punto {n}: el titulo tiene {largo(punto['titulo'])} caracteres (maximo {MAX_TITULO})")
    return malos


def props_de(video):
    """Lo que recibe el video: solo lo que se ve, nada del texto del post."""
    return {
        "idioma": video.get("idioma", "en"),
        "tema": video.get("tema", "noche"),
        "chip": str(video["chip"]).strip(),
        "gancho": str(video["gancho"]).strip(),
        "sub": str(video["sub"]).strip(),
        "etiqueta": str(video["etiqueta"]).strip(),
        "burbuja": bool(video.get("burbuja")),
        "puntos": [{"cat": str(p["cat"]).strip(), "texto": str(p["texto"]).strip(),
                    **({"titulo": str(p["titulo"]).strip()} if p.get("titulo") else {})} for p in video["puntos"]],
        "cierre": str(video["cierre"]).strip(),
    }


def segundos(video):
    """Lo que dura: 3 s de gancho, 3.4 s por punto y 3.6 s de cierre (ver video/src/Lista.tsx)."""
    return round((90 + len(video.get("puntos") or []) * 102 + 108) / 30, 1)


def huella(video):
    """Cambia cuando cambia lo que se ve o el armador: asi solo se rehace lo necesario."""
    h = hashlib.sha256(json.dumps(props_de(video), sort_keys=True, ensure_ascii=False).encode())
    for nombre in ("src/Lista.tsx", "src/Root.tsx", "package.json", "public/musica/fondo.mp3", "public/logo.png"):
        with open(os.path.join(PROYECTO, nombre), "rb") as fh:
            h.update(fh.read().replace(bytes([13, 10]), bytes([10])) if nombre.endswith((".tsx", ".json")) else fh.read())
    return h.hexdigest()[:16]


def ruta_del_video(video):
    return os.path.join(REELS, f"{video['id']}.mp4")


def al_dia(video):
    try:
        with open(os.path.join(REELS, f"{video['id']}.huella"), encoding="utf-8") as fh:
            return fh.read().strip() == huella(video) and os.path.isfile(ruta_del_video(video))
    except OSError:
        return False


def volumen(ruta):
    """(media, pico) en dB segun ffmpeg, o None si no se pudo medir."""
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        return None                      # sin medir no se guarda: ver problemas_de_sonido
    salida = subprocess.run([ffmpeg, "-hide_banner", "-i", ruta, "-af", "volumedetect", "-vn", "-f", "null", "-"],
                            capture_output=True, text=True).stderr
    media = re.search(r"mean_volume: (-?[\d.]+) dB", salida)
    pico = re.search(r"max_volume: (-?[\d.]+) dB", salida)
    return (float(media.group(1)), float(pico.group(1))) if media and pico else None


def problemas_de_sonido(medida):
    if not medida:
        return ["no se pudo medir el sonido"]
    media, pico = medida
    malos = []
    if not VOLUMEN_MEDIO[0] <= media <= VOLUMEN_MEDIO[1]:
        malos.append(f"volumen medio {media} dB, fuera de {VOLUMEN_MEDIO[0]} a {VOLUMEN_MEDIO[1]}")
    if pico > VOLUMEN_PICO_MAX:
        malos.append(f"pico de {pico} dB: satura")
    return malos


def armar(video):
    """Arma un video. Devuelve la lista de problemas (vacia = guardado)."""
    npx = shutil.which("npx") or shutil.which("npx.cmd")
    if not npx:
        return [f"{video['id']}: falta Node (npx) para armar el video"]
    with tempfile.TemporaryDirectory() as tmp:
        props = os.path.join(tmp, "props.json")
        with open(props, "w", encoding="utf-8") as fh:
            json.dump(props_de(video), fh, ensure_ascii=False)
        borrador = os.path.join(tmp, "video.mp4")
        hecho = subprocess.run([npx, "remotion", "render", "src/index.ts", "Lista", borrador, f"--props={props}",
                                "--codec=h264", "--pixel-format=yuv420p", "--log=error"],
                               cwd=PROYECTO, capture_output=True, text=True)
        if hecho.returncode != 0 or not os.path.isfile(borrador):
            return [f"{video['id']}: no se pudo armar: {(hecho.stderr or hecho.stdout).strip()[-400:]}"]
        malos = problemas_de_sonido(volumen(borrador))
        if malos:
            return [f"{video['id']}: {m}" for m in malos]      # no se guarda un video que suena mal
        os.makedirs(REELS, exist_ok=True)
        shutil.move(borrador, ruta_del_video(video))
    with open(os.path.join(REELS, f"{video['id']}.huella"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write(huella(video) + "\n")
    print(f"hecho  {video['id']}  ({segundos(video)} s, tema {video.get('tema', 'noche')})")
    return []


def encolar_nuevos(videos, cola=os.path.join(RAIZ, "cola.yaml")):
    """Mete en la cola los videos que aun no estan: hacia el final y, si se puede,
    entre dos imagenes, para que no salgan dos videos seguidos. Devuelve cuales."""
    import recibir
    with open(cola, encoding="utf-8") as fh:
        cabeza, bloques = recibir.bloques_de(fh.read())
    ya = {recibir.id_de(b) for b in bloques}
    nuevos = [v["id"] for v in videos if v["id"] not in ya]
    for i in nuevos:
        bloques.insert(recibir.donde_poner_al_final(bloques), f"- video: {i}")
    if nuevos:
        with open(cola, "w", encoding="utf-8", newline="\n") as fh:
            fh.write((cabeza + "\n\n" if cabeza else "") + "\n\n".join(bloques) + "\n")
    return nuevos


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--todo", action="store_true", help="volver a armar todos los videos")
    ap.add_argument("--revisar", action="store_true", help="solo comprobar los archivos de texto")
    args = ap.parse_args()

    videos = [leer_video(r) for r in archivos_de_texto()]
    ids = [v["id"] for v in videos]
    problemas, buenos = [], []
    for video in videos:
        malos = problemas_del_video(video)
        if ids.count(video["id"]) > 1:
            malos.append(f"{video['id']}: id repetido")
        problemas += malos
        if not malos:
            buenos.append(video)
    if args.revisar:
        if problemas:
            print("\n".join(problemas))
            sys.exit(1)
        print(f"videos correctos: {len(videos)}")
        return

    # Un video mal escrito se salta: los demas se arman y entran a la cola.
    pendientes = buenos if args.todo else [v for v in buenos if not al_dia(v)]
    if not pendientes:
        print(f"nada que armar: {len(buenos)} videos al dia")
    for video in pendientes:
        problemas += armar(video)
    nuevos = encolar_nuevos([v for v in buenos if al_dia(v)])
    if nuevos:
        print("anadidos a la cola: " + ", ".join(nuevos))
    os.makedirs(os.path.join(RAIZ, "problemas"), exist_ok=True)
    with open(os.path.join(RAIZ, "problemas", "videos.txt"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write("".join(p + "\n" for p in problemas))
    if problemas:
        print("\n".join("::error::" + m for m in problemas))
        sys.exit(1)


if __name__ == "__main__":
    main()
