"""
Recibe los episodios de la serie "What if...?" que deja la tarea programada.

La tarea corre en la nube de Claude y no puede descargar archivos: solo sube un
borrador `borradores/epNN_tema.yaml` con la direccion del video terminado. Este
programa, que corre en GitHub, hace el resto:

    1. baja el video (solo desde los servidores de Higgsfield)
    2. comprueba que sea un video vertical, con sonido y al volumen correcto
    3. lo aligera si pesa demasiado y lo deja en reels/epNN_tema.mp4
    4. guarda el texto del post en serie/hechos/epNN_tema.yaml
    5. lo mete en la cola: pronto, nunca pegado a otro video ni a otro episodio

    python recibir.py              recibe los borradores que haya
    python recibir.py --revisar    solo comprueba los borradores, sin bajar nada

Un borrador que no pasa las comprobaciones se queda donde esta y la corrida
termina en rojo: no se publica nada dudoso.
"""
import argparse
import glob
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.parse
import urllib.request

RAIZ = os.path.dirname(os.path.abspath(__file__))
BORRADORES = os.path.join(RAIZ, "borradores")
HECHOS = os.path.join(RAIZ, "serie", "hechos")
REELS = os.path.join(RAIZ, "reels")
COLA = os.path.join(RAIZ, "cola.yaml")
PUBLICADOS = os.path.join(RAIZ, "publicados.json")

SERVIDORES = (".cloudfront.net", ".higgsfield.ai")
TOPE_DESCARGA = 150 * 1024 * 1024
TOPE_REPO = 30 * 1024 * 1024          # por encima, el video se aligera antes de guardarlo
DURACION = (30.0, 75.0)
VOLUMEN_MEDIO = (-25.0, -15.0)        # el nivel que el dueno aprobo ronda -19 / -20 dB
VOLUMEN_PICO_MAX = -0.5
NOMBRE = re.compile(r"ep\d{2}_[a-z0-9_]{3,60}")
SEGUIDOS = 3                          # cuantos episodios de la serie pueden salir en dias seguidos


def leer_yaml(ruta):
    import yaml
    with open(ruta, encoding="utf-8") as fh:
        return yaml.safe_load(fh) or {}


def problemas_del_borrador(nombre, datos):
    """Lo que impide recibir el borrador, sin bajar nada. Lista vacia = todo bien."""
    malos = []
    if not NOMBRE.fullmatch(nombre):
        malos.append(f"{nombre}: el nombre debe ser epNN_tema, en minusculas y con guiones bajos")
    url = str(datos.get("video_url") or "")
    u = urllib.parse.urlparse(url)
    if u.scheme != "https" or not (u.hostname or "").endswith(SERVIDORES) or not u.path.lower().endswith(".mp4"):
        malos.append(f"{nombre}: video_url debe ser una direccion https de Higgsfield que termine en .mp4")
    caption = str(datos.get("caption") or "").strip()
    etiquetas = datos.get("hashtags") or []
    if not caption:
        malos.append(f"{nombre}: falta caption")
    if not isinstance(etiquetas, list) or len(etiquetas) > 30:
        malos.append(f"{nombre}: hashtags debe ser una lista de hasta 30")
    elif len(caption) + sum(len(str(e)) + 2 for e in etiquetas) > 2200:
        malos.append(f"{nombre}: el texto pasa de 2200 caracteres")
    if not str(datos.get("titulo") or "").strip():
        malos.append(f"{nombre}: falta titulo")
    return malos


def bajar(url, destino):
    req = urllib.request.Request(url, headers={"User-Agent": "xupraestate-media"})
    total = 0
    with urllib.request.urlopen(req, timeout=180) as r, open(destino, "wb") as f:
        while True:
            trozo = r.read(1 << 20)
            if not trozo:
                break
            total += len(trozo)
            if total > TOPE_DESCARGA:
                raise ValueError(f"el archivo pasa de {TOPE_DESCARGA >> 20} MB")
            f.write(trozo)
    return total


def medir(ruta):
    """Lo que ffmpeg dice del video: tamano, duracion, sonido y volumen."""
    info = json.loads(subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_type,width,height", "-of", "json", ruta],
        capture_output=True, text=True, check=True).stdout)
    video = next((s for s in info.get("streams", []) if s.get("codec_type") == "video"), {})
    sonido = any(s.get("codec_type") == "audio" for s in info.get("streams", []))
    salida = subprocess.run(["ffmpeg", "-hide_banner", "-i", ruta, "-af", "volumedetect", "-vn", "-f", "null", "-"],
                            capture_output=True, text=True).stderr
    media = re.search(r"mean_volume: (-?[\d.]+) dB", salida)
    pico = re.search(r"max_volume: (-?[\d.]+) dB", salida)
    return {
        "ancho": video.get("width"), "alto": video.get("height"),
        "duracion": float(info.get("format", {}).get("duration") or 0),
        "sonido": sonido,
        "media": float(media.group(1)) if media else None,
        "pico": float(pico.group(1)) if pico else None,
    }


def problemas_del_video(m):
    """Lo que hace impresentable un video ya bajado. Lista vacia = se puede publicar."""
    malos = []
    if (m.get("ancho"), m.get("alto")) != (1080, 1920):
        malos.append(f"mide {m.get('ancho')}x{m.get('alto')}, no 1080x1920")
    if not DURACION[0] <= m.get("duracion", 0) <= DURACION[1]:
        malos.append(f"dura {m.get('duracion', 0):.1f} s, fuera de {DURACION[0]:.0f} a {DURACION[1]:.0f}")
    if not m.get("sonido") or m.get("media") is None:
        malos.append("no tiene sonido")
    else:
        if not VOLUMEN_MEDIO[0] <= m["media"] <= VOLUMEN_MEDIO[1]:
            malos.append(f"volumen medio {m['media']} dB, fuera de {VOLUMEN_MEDIO[0]} a {VOLUMEN_MEDIO[1]}")
        if m["pico"] is not None and m["pico"] > VOLUMEN_PICO_MAX:
            malos.append(f"pico de {m['pico']} dB: satura")
    return malos


# ── La cola ─────────────────────────────────────────────────────

def bloques_de(texto):
    """(cabecera, [bloques]) de cola.yaml: cada bloque es un post, tal como esta escrito."""
    m = re.search(r"^- (?:id|contenido|video|episodio): ", texto, re.M)
    if not m:
        return texto.rstrip("\n"), []
    cabeza, resto = texto[:m.start()].rstrip("\n"), texto[m.start():]
    return cabeza, [b.rstrip("\n") for b in re.split(r"\n+(?=- (?:id|contenido|video|episodio): )", resto.rstrip("\n"))]


def id_de(bloque):
    return re.match(r"- (?:id|contenido|video|episodio): (\S+)", bloque).group(1)


def es_video(bloque):
    return bloque.startswith(("- video:", "- episodio:")) or bool(re.search(r"^\s+tipo: reel\s*$", bloque, re.M))


def es_de_la_serie(bloque):
    return bloque.startswith("- episodio:") or bool(re.search(r"^\s+serie: what_if\s*$", bloque, re.M))


def donde_poner(bloques, publicados):
    """La posicion del episodio nuevo: al frente de la cola, detras de los episodios
    que ya esperan ahi (decision del dueno, 1 dic 2026: quiere estos videos seguidos).
    Tras SEGUIDOS episodios en fila, contando los que acaban de salir, se deja pasar
    un post de otro tipo."""
    ids = [id_de(b) for b in bloques]
    pos = next((i for i, x in enumerate(ids) if x not in publicados), len(ids))
    fila, i = 0, pos - 1
    while i >= 0 and es_de_la_serie(bloques[i]):
        fila, i = fila + 1, i - 1
    while True:
        while pos < len(bloques) and es_de_la_serie(bloques[pos]):
            pos, fila = pos + 1, fila + 1
        if fila < SEGUIDOS or pos >= len(bloques):
            return pos
        pos, fila = pos + 1, 0


def donde_poner_al_final(bloques):
    """La posicion de un video de lista nuevo: hacia el final de la cola y, si se
    puede, entre dos imagenes (los posts de imagen de la semana ya entraron)."""
    n = len(bloques)
    for pos in (n - 2, n - 1, n, n - 3, n - 4):
        if pos < 1:
            continue
        vecinos = [bloques[i] for i in (pos - 1, pos) if 0 <= i < n]
        if not any(es_video(v) for v in vecinos):
            return pos
    return n


def encolar(nombre, cola=COLA, publicados_json=PUBLICADOS):
    with open(cola, encoding="utf-8") as fh:
        cabeza, bloques = bloques_de(fh.read())
    if nombre in [id_de(b) for b in bloques]:
        return None
    try:
        with open(publicados_json, encoding="utf-8") as fh:
            publicados = json.load(fh)
    except (OSError, ValueError):
        publicados = {}
    pos = donde_poner(bloques, publicados)
    bloques.insert(pos, f"- episodio: {nombre}")
    with open(cola, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(cabeza + "\n\n" + "\n\n".join(bloques) + "\n")
    return pos + 1


# ── Recibir ─────────────────────────────────────────────────────

def recibir(ruta):
    """Recibe un borrador. Devuelve la lista de problemas (vacia = quedo en la cola)."""
    nombre = os.path.splitext(os.path.basename(ruta))[0]
    datos = leer_yaml(ruta)
    malos = problemas_del_borrador(nombre, datos)
    if malos:
        return malos
    os.makedirs(REELS, exist_ok=True)
    os.makedirs(HECHOS, exist_ok=True)
    tmp = os.path.join(REELS, f"{nombre}.descarga.mp4")
    final = os.path.join(REELS, f"{nombre}.mp4")
    try:
        peso = bajar(str(datos["video_url"]), tmp)
        with open(tmp, "rb") as fh:
            if fh.read(12)[4:8] != b"ftyp":
                return [f"{nombre}: lo descargado no es un video mp4"]
        malos = [f"{nombre}: {m}" for m in problemas_del_video(medir(tmp))]
        if malos:
            return malos
        if peso > TOPE_REPO:
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-c:v", "libx264", "-preset", "slow", "-crf", "25",
                            "-maxrate", "4500k", "-bufsize", "9000k", "-pix_fmt", "yuv420p", "-c:a", "copy",
                            "-movflags", "+faststart", final], check=True)
        else:
            shutil.move(tmp, final)
    except Exception as e:                     # red, ffmpeg: el borrador se queda para la proxima corrida
        return [f"{nombre}: {e}"]
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)
    shutil.move(ruta, os.path.join(HECHOS, f"{nombre}.yaml"))
    puesto = encolar(nombre)
    print(f"recibido  {nombre}  ({peso >> 20} MB) -> puesto {puesto} de la cola")
    return []


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--revisar", action="store_true", help="solo comprobar los borradores, sin bajar nada")
    args = ap.parse_args()
    rutas = sorted(glob.glob(os.path.join(BORRADORES, "*.yaml")))
    if not rutas:
        print("no hay borradores que recibir")
        return
    problemas = []
    for ruta in rutas:
        nombre = os.path.splitext(os.path.basename(ruta))[0]
        problemas += problemas_del_borrador(nombre, leer_yaml(ruta)) if args.revisar else recibir(ruta)
    for p in problemas:
        print("::error::" + p)
    if problemas:
        sys.exit(1)
    if args.revisar:
        print(f"borradores correctos: {len(rutas)}")


if __name__ == "__main__":
    main()
