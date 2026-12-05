#!/usr/bin/env python3
"""publicar.py — publica en el Instagram de XupraEstate el siguiente post de la cola.

De uno a tres posts al dia (variable POSTS_POR_DIA, por defecto 1), en el orden de
cola.yaml. No hay fechas en la cola: cada vez sale "el siguiente que no se ha
publicado". Asi la cola arranca el dia que se conecta la cuenta y un dia
fallido no deja un hueco: el post sale en la siguiente corrida.

Hay tres franjas, hora de Miami: manana (11:00), tarde (15:00) y noche (19:00).
Con 1 post al dia solo publica la noche; con 2, tarde y noche; con 3, las tres.
Cada franja publica una sola vez al dia.

Lo ya publicado se anota en publicados.json (lo commitea el workflow). Ese
archivo es la unica memoria: sin el, el mismo post saldria todos los dias.

Uso:
  python publicar.py --revisar     comprueba la cola y los archivos; no toca Instagram
  python publicar.py --dry-run     crea el contenedor en Meta pero NO publica
  python publicar.py               publica el siguiente
  python publicar.py --vigilar     falla si quedan pocos posts en la cola

Variables: FB_PAGE_TOKEN, IG_USER_ID, PAGES_BASE_URL, POSTS_POR_DIA (1, 2 o 3).
"""
import argparse
import datetime
import json
import os
import sys
import time
from zoneinfo import ZoneInfo

RAIZ = os.path.dirname(os.path.abspath(__file__))
COLA = os.path.join(RAIZ, "cola.yaml")
PUBLICADOS = os.path.join(RAIZ, "publicados.json")
GRAPH = "https://graph.facebook.com/v26.0"
ZONA = ZoneInfo("America/New_York")
MINIMO_EN_COLA = 4
TIPOS = ("foto", "carrusel", "reel")


def log(msg):
    linea = f"[{datetime.datetime.now():%H:%M:%S}] {msg}"
    try:
        print(linea, flush=True)
    except UnicodeEncodeError:
        enc = sys.stdout.encoding or "ascii"
        print(linea.encode(enc, "replace").decode(enc), flush=True)


def limpiar(texto):
    """Quita el token de cualquier texto antes de imprimirlo: los errores de
    la Graph API a veces lo devuelven dentro del mensaje."""
    token = os.environ.get("FB_PAGE_TOKEN", "").strip()
    texto = str(texto)
    return texto.replace(token, "<TOKEN-OCULTO>") if token else texto


def hoy():
    return datetime.datetime.now(ZONA).date().isoformat()


# ── La cola ───────────────────────────────────────────────────

def desde_contenido(fila, raiz=RAIZ):
    """Una fila `- contenido: <id>` toma tipo, archivos, texto y hashtags de
    contenido/<id>.yaml: el post se escribe en un solo sitio y generar.py dibuja
    sus imagenes. Las demas filas (los videos) se devuelven tal cual."""
    import yaml
    if fila.get("episodio"):
        # Un episodio de la serie "What if...?": lo deja la tarea programada y
        # recibir.py lo baja a reels/ y guarda su texto en serie/hechos/.
        ident = str(fila["episodio"])
        ruta = os.path.join(raiz, "serie", "hechos", f"{ident}.yaml")
        post = {}
        if os.path.isfile(ruta):
            with open(ruta, encoding="utf-8") as fh:
                post = yaml.safe_load(fh) or {}
        return {"id": ident, "tipo": "reel", "archivos": [f"reels/{ident}.mp4"], "serie": "what_if",
                "caption": post.get("caption", ""), "hashtags": post.get("hashtags") or []}
    if fila.get("video"):
        # Un video de lista: el texto del post vive en videos/<id>.yaml y el
        # archivo lo arma videos.py en reels/<id>.mp4.
        ident = str(fila["video"])
        ruta = os.path.join(raiz, "videos", f"{ident}.yaml")
        post = {}
        if os.path.isfile(ruta):
            with open(ruta, encoding="utf-8") as fh:
                post = yaml.safe_load(fh) or {}
        return {"id": ident, "tipo": "reel", "archivos": [f"reels/{ident}.mp4"],
                "caption": post.get("caption", ""), "hashtags": post.get("hashtags") or []}
    ident = fila.get("contenido")
    if not ident:
        return fila
    ruta = os.path.join(raiz, "contenido", f"{ident}.yaml")
    if not os.path.isfile(ruta):
        return {"id": str(ident), "tipo": "foto", "archivos": [f"contenido/{ident}.yaml"], "caption": ""}
    with open(ruta, encoding="utf-8") as fh:
        post = yaml.safe_load(fh) or {}
    laminas = post.get("laminas") or []
    return {
        "id": str(ident),
        "tipo": "foto" if len(laminas) == 1 else "carrusel",
        "archivos": [f"posts/{ident}/{n}.jpg" for n in range(1, len(laminas) + 1)],
        "caption": post.get("caption", ""),
        "hashtags": post.get("hashtags") or [],
    }


def leer_cola():
    import yaml
    with open(COLA, encoding="utf-8") as fh:
        return [desde_contenido(fila) for fila in (yaml.safe_load(fh) or [])]


def leer_publicados():
    if not os.path.exists(PUBLICADOS):
        return {}
    with open(PUBLICADOS, encoding="utf-8") as fh:
        return json.load(fh)


def texto_del_post(fila):
    caption = str(fila.get("caption", "")).strip()
    etiquetas = fila.get("hashtags") or []
    if etiquetas:
        caption += "\n\n" + " ".join(f"#{str(h).lstrip('#')}" for h in etiquetas)
    return caption


def problemas_de(cola, raiz=RAIZ):
    """Todo lo que haria fallar una publicacion, antes de que falle en Meta."""
    errores, vistos = [], set()
    for n, fila in enumerate(cola, 1):
        ident = str(fila.get("id") or "")
        donde = ident or f"fila {n}"
        if not ident:
            errores.append(f"{donde}: falta id")
        elif ident in vistos:
            errores.append(f"{donde}: id repetido")
        vistos.add(ident)
        tipo = str(fila.get("tipo") or "")
        if tipo not in TIPOS:
            errores.append(f"{donde}: tipo debe ser {', '.join(TIPOS)}")
            continue
        archivos = fila.get("archivos") or []
        if not isinstance(archivos, list) or not archivos:
            errores.append(f"{donde}: falta archivos")
            continue
        if tipo in ("foto", "reel") and len(archivos) != 1:
            errores.append(f"{donde}: un {tipo} lleva exactamente 1 archivo")
        if tipo == "carrusel" and not 2 <= len(archivos) <= 10:
            errores.append(f"{donde}: un carrusel lleva de 2 a 10 imagenes")
        extension = ".mp4" if tipo == "reel" else ".jpg"
        for ruta in archivos:
            ruta = str(ruta)
            if not ruta.lower().endswith(extension):
                errores.append(f"{donde}: {ruta} deberia terminar en {extension}")
            if ruta.startswith("/") or ".." in ruta or "\\" in ruta:
                errores.append(f"{donde}: ruta no valida {ruta}")
            elif not os.path.isfile(os.path.join(raiz, ruta)):
                errores.append(f"{donde}: no existe {ruta}")
        caption = texto_del_post(fila)
        if not str(fila.get("caption") or "").strip():
            errores.append(f"{donde}: falta caption")
        if len(caption) > 2200:
            errores.append(f"{donde}: el texto tiene {len(caption)} caracteres (maximo 2200)")
        if len(fila.get("hashtags") or []) > 30:
            errores.append(f"{donde}: mas de 30 hashtags")
    return errores


# Los videos de la serie "What if...?" salen primero todos los dias y en cada
# franja (decision del dueno, 4 dic 2026: tres al dia, 11 am, 3 pm y 7 pm). Si no
# hay episodio listo, sale lo siguiente del resto de la cola. Lunes = 0.
# (Antes, del 1 al 4 dic: solo martes, jueves, sabado y domingo.)
DIAS_DE_SERIE = (0, 1, 2, 3, 4, 5, 6)


def es_dia_de_serie(fecha):
    return datetime.date.fromisoformat(str(fecha)).weekday() in DIAS_DE_SERIE


def siguiente(cola, publicados, fecha=None):
    """El primero de la cola que toca ese dia: en dia de serie, el primer episodio
    que espere; los demas dias, el primer post que no sea de la serie. Si de lo
    que toca no queda nada, sale el primero que haya. Sin fecha: el primero."""
    faltan = pendientes(cola, publicados)
    if not faltan:
        return None
    if fecha is None:
        return faltan[0]
    toca = es_dia_de_serie(fecha)
    return next((f for f in faltan if bool(f.get("serie")) == toca), faltan[0])


# Solo videos (decision del dueno, 5 dic 2026): las fotos y carruseles se quedan
# en la cola, pero no salen mientras esto valga True. Para volver a publicar
# imagenes, ponlo en False.
SOLO_VIDEOS = True


def lo_que_sale(cola, solo_videos=None):
    """La cola sin lo que hoy no se publica: con SOLO_VIDEOS, solo los reels."""
    if solo_videos is None:
        solo_videos = SOLO_VIDEOS
    return [f for f in cola if f.get("tipo") == "reel"] if solo_videos else list(cola)


def pendientes(cola, publicados):
    return [f for f in cola if str(f.get("id")) not in publicados]


def publicados_el(publicados, fecha):
    return sum(1 for v in publicados.values() if v.get("fecha") == fecha)


def posts_por_dia(valor):
    """1, 2 o 3. Cualquier otra cosa (vacio, texto, 5) cuenta como 1: ante la duda,
    publicar de menos."""
    try:
        n = int(str(valor).strip())
    except (TypeError, ValueError):
        return 1
    return n if n in (1, 2, 3) else 1


# Franjas en orden, con su hora de Miami.
FRANJAS = {"manana": "11:00", "tarde": "15:00", "noche": "19:00"}


def franjas_activas(limite):
    """Las ultimas `limite` franjas: con 1 solo la noche; con 2, tarde y noche."""
    return list(FRANJAS)[-limite:]


def toca_en_franja(franja, limite):
    return franja in franjas_activas(limite)


def publicados_en_franja(publicados, fecha, franja):
    """Lo ya publicado hoy en esa franja. Lo anotado antes del 4 dic 2026 no
    tiene franja: salia a las 7:00 pm, asi que cuenta como noche."""
    return sum(1 for v in publicados.values()
               if v.get("fecha") == fecha and v.get("franja", "noche") == franja)


# ── Meta ──────────────────────────────────────────────────────

def api(metodo, ruta, **params):
    import requests
    params["access_token"] = os.environ["FB_PAGE_TOKEN"].strip()
    r = getattr(requests, metodo)(f"{GRAPH}/{ruta}", params=params, timeout=120)
    try:
        d = r.json()
    except ValueError:
        raise RuntimeError(f"respuesta no-JSON: {limpiar(r.text[:300])}")
    if "error" in d:
        e = d["error"]
        raise RuntimeError(f"{limpiar(e.get('message'))} (code {e.get('code')})")
    return d


def esperar_contenedor(cid, minutos):
    """Publicar un segundo despues de crear el contenedor falla con "Media ID
    is not available": hay que esperar a que Meta lo deje en FINISHED."""
    limite, ultimo = time.time() + minutos * 60, None
    while time.time() < limite:
        d = api("get", cid, fields="status_code,status")
        estado = d.get("status_code")
        if estado != ultimo:
            log(f"  {cid}: {estado}")
            ultimo = estado
        if estado == "FINISHED":
            return
        if estado in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"el contenedor quedo en {estado}: {limpiar(d.get('status'))}")
        time.sleep(10)
    raise RuntimeError(f"el contenedor no acabo en {minutos} minutos")


def comprobar_url(url, video):
    """Instagram descarga el archivo por URL. Si la URL falla, el contenedor
    queda en ERROR y hay que empezar de cero: se comprueba antes."""
    import requests
    h = requests.head(url, timeout=30, allow_redirects=True)
    tipo = (h.headers.get("Content-Type") or "").lower()
    esperado = "video/" if video else "image/"
    if h.status_code != 200 or not tipo.startswith(esperado):
        raise RuntimeError(f"{url} no es descargable (HTTP {h.status_code}, {tipo or 'sin tipo'})")


def crear_contenedor(ig, fila, base):
    tipo = fila["tipo"]
    urls = [f"{base}/{ruta}" for ruta in fila["archivos"]]
    caption = texto_del_post(fila)
    for url in urls:
        comprobar_url(url, video=(tipo == "reel"))

    if tipo == "reel":
        # share_to_feed: que el Reel salga tambien en la cuadricula del perfil.
        cid = api("post", f"{ig}/media", media_type="REELS", video_url=urls[0],
                  caption=caption, share_to_feed="true")["id"]
        esperar_contenedor(cid, minutos=15)
        return cid
    if tipo == "foto":
        cid = api("post", f"{ig}/media", image_url=urls[0], caption=caption)["id"]
        esperar_contenedor(cid, minutos=5)
        return cid

    hijos = []
    for url in urls:
        hijo = api("post", f"{ig}/media", image_url=url, is_carousel_item="true")["id"]
        esperar_contenedor(hijo, minutos=5)
        hijos.append(hijo)
    cid = api("post", f"{ig}/media", media_type="CAROUSEL", children=",".join(hijos),
              caption=caption)["id"]
    esperar_contenedor(cid, minutos=5)
    return cid


# ── Programa ──────────────────────────────────────────────────

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--revisar", action="store_true", help="comprueba la cola; no toca Instagram")
    ap.add_argument("--vigilar", action="store_true", help="falla si quedan pocos posts")
    ap.add_argument("--dry-run", action="store_true", help="crea el contenedor pero NO publica")
    ap.add_argument("--forzar", action="store_true", help="publica aunque hoy ya se haya llegado al limite")
    ap.add_argument("--franja", choices=tuple(FRANJAS), default="noche")
    a = ap.parse_args()

    cola = leer_cola()
    publicados = leer_publicados()
    errores = problemas_de(cola)
    if errores:
        for e in errores:
            log(f"ERROR en cola.yaml: {e}")
        sys.exit(1)

    cola = lo_que_sale(cola)
    faltan = pendientes(cola, publicados)
    if a.revisar:
        log(f"cola correcta: {len(cola)} posts, {len(faltan)} por publicar")
        if faltan:
            prox = siguiente(cola, publicados, hoy())
            log(f"el siguiente es: {prox['id']} ({prox['tipo']})")
        return

    if a.vigilar:
        if len(faltan) < MINIMO_EN_COLA:
            print(f"::error::Quedan {len(faltan)} posts en la cola de Instagram. Hay que cargar la siguiente tanda.")
            sys.exit(1)
        log(f"cola ok: quedan {len(faltan)} posts")
        return

    token = os.environ.get("FB_PAGE_TOKEN", "").strip()
    ig = os.environ.get("IG_USER_ID", "").strip()
    base = os.environ.get("PAGES_BASE_URL", "").strip().rstrip("/")
    if not token or not ig:
        # Antes de conectar la cuenta esto es lo normal, no un fallo: se avisa
        # y se termina en verde para no mandar un correo de error cada dia.
        print("::warning::Instagram aun no esta conectado (faltan FB_PAGE_TOKEN / IG_USER_ID). No se publica nada.")
        return
    if not base:
        log("ERROR: falta PAGES_BASE_URL")
        sys.exit(1)

    limite = posts_por_dia(os.environ.get("POSTS_POR_DIA"))
    if not toca_en_franja(a.franja, limite) and not a.forzar and not a.dry_run:
        log(f"franja {a.franja}: con {limite} post(s) al dia no publica")
        return

    fecha = hoy()
    # extra.txt: fechas (AAAA-MM-DD, una por linea) en las que sale un post mas a las 7:00 pm.
    try:
        with open(os.path.join(RAIZ, "extra.txt"), encoding="utf-8") as fh:
            extras = {l.split("#")[0].strip() for l in fh}
    except OSError:
        extras = set()
    en_franja = 1
    if a.franja == "noche" and str(fecha) in extras:
        en_franja = 2
        limite += 1
        log(f"hoy ({fecha}) esta en extra.txt: sale un post mas a las 7:00 pm")
    if not a.forzar and not a.dry_run:
        if publicados_en_franja(publicados, fecha, a.franja) >= en_franja:
            log(f"hoy ({fecha}) ya salio el post de la franja {a.franja}; no se publica otro")
            return
        if publicados_el(publicados, fecha) >= limite:
            log(f"hoy ({fecha}) ya se publicaron {limite}; no se publica otro")
            return

    fila = siguiente(cola, publicados, fecha)
    if fila is None:
        print("::error::La cola de Instagram esta vacia: no hay nada que publicar.")
        sys.exit(1)

    log(f"{fecha} | {fila['id']} | {fila['tipo']} | {len(fila['archivos'])} archivo(s)")
    try:
        cid = crear_contenedor(ig, fila, base)
        log(f"contenedor listo: {cid}")
        if a.dry_run:
            log("--dry-run: NO se publica. El contenedor caduca solo en 24 h")
            return
        media_id = api("post", f"{ig}/media_publish", creation_id=cid)["id"]
        enlace = ""
        try:
            enlace = api("get", media_id, fields="permalink").get("permalink", "")
        except Exception:
            pass
        publicados[str(fila["id"])] = {"fecha": fecha, "franja": a.franja, "media_id": media_id, "enlace": enlace}
        with open(PUBLICADOS, "w", encoding="utf-8") as fh:
            json.dump(publicados, fh, ensure_ascii=False, indent=2)
            fh.write("\n")
        log(f"PUBLICADO: {enlace or media_id}")
    except Exception as e:
        log(f"ERROR: {limpiar(e)}")
        sys.exit(1)


if __name__ == "__main__":
    main()
