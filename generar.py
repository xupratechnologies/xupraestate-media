"""
Fabrica las imagenes de los posts a partir de texto.

Cada archivo de contenido/*.yaml describe un post (sus laminas, su texto y sus
hashtags). Este programa lo convierte en imagenes .jpg de 1080x1350 con el
diseno de la marca y las deja en posts/<id>/. Lo corre GitHub Actions cada vez
que cambia el contenido o la plantilla, asi que para crear un post nuevo basta
con escribir su archivo de texto: nadie tiene que abrir un programa de diseno.

    python generar.py              genera lo que haya cambiado
    python generar.py --todo       regenera todo
    python generar.py --revisar    solo comprueba los archivos de contenido
    python generar.py --estado     cuantos posts faltan por salir y de que tratan

Un post mal escrito no detiene a los demas: se salta, queda anotado en
problemas/imagenes.txt y la corrida termina en rojo.

El texto nunca lo dibuja un modelo de IA: sale tal cual esta escrito.
Los videos no se fabrican aqui (llevan voz y pantallas grabadas): se suben ya
hechos a reels/.
"""
import argparse
import base64
import glob
import hashlib
import html
import json
import os
import re
import sys

RAIZ = os.path.dirname(os.path.abspath(__file__))
CONTENIDO = os.path.join(RAIZ, "contenido")
PLANTILLA = os.path.join(RAIZ, "plantilla")
POSTS = os.path.join(RAIZ, "posts")
ANCHO, ALTO = 1080, 1350
TIPOS_LAMINA = ("portada", "punto", "mensaje", "pantalla", "frase", "cierre")
TEMAS = ("noche", "claro", "teal")     # ver plantilla/estilo.css

# Lo unico que cambia con el idioma del post.
FIJOS = {
    "en": {"desliza": "Swipe", "gratis": "14 days free · no card", "bio": "→ Link in bio"},
    "es": {"desliza": "Desliza", "gratis": "14 días gratis · sin tarjeta", "bio": "→ Link en la bio"},
}
ARCHIVOS_DE_LAMINA = (("personaje", "personajes"), ("pantalla", "pantallas"), ("foto", "fotos"))
COLORES = {"rojo": "#EF4444", "amarillo": "#F59E0B", "verde": "#10B981", "azul": "#3B82F6", "teal": "#0EA5A0"}


# Lo que cabe en cada lamina: (lineas de titulo, letras por linea, letras de texto).
# Son los tamanos mas largos ya dibujados y revisados; el navegador vuelve a
# comprobarlo al dibujar. "+p" = con personaje, "+f" = con franja de foto.
CABE = {
    "portada": (3, 18, 90), "portada+p": (3, 14, 57),
    "punto": (2, 18, 170), "punto+p": (2, 14, 122), "punto+f": (2, 14, 116),
    "mensaje": (0, 0, 175), "mensaje+p": (0, 0, 110), "mensaje+f": (0, 0, 110),
    "pantalla": (2, 21, 74), "frase": (2, 29, 64), "cierre": (1, 51, 117),
}
MAX_CHIP, MAX_KICK, MAX_ETIQUETA, MAX_LISTA, MAX_FILAS = 20, 25, 10, 25, 3
PROBLEMAS = os.path.join(RAIZ, "problemas")


def largo(texto):
    """Las letras que se ven: los asteriscos de *acento* no cuentan."""
    return len(str(texto or "").replace("*", "").strip())


def problemas_de_tamano(lam):
    """Los textos de la lamina que no caben en su sitio."""
    tipo = lam["tipo"]
    clave = tipo
    if lam.get("personaje") and tipo in ("portada", "punto", "mensaje"):
        clave += "+p"
    elif lam.get("foto") and tipo in ("punto", "mensaje"):
        clave += "+f"
    lineas, por_linea, texto = CABE[clave]
    malos = []
    titulo = [x for x in str(lam.get("titulo") or "").split("\n") if x.strip()]
    if lineas and len(titulo) > lineas:
        malos.append(f"el titulo tiene {len(titulo)} lineas (maximo {lineas})")
    if lineas and titulo and max(largo(x) for x in titulo) > por_linea:
        malos.append(f"una linea del titulo tiene {max(largo(x) for x in titulo)} letras (maximo {por_linea})")
    if largo(lam.get("texto")) > texto:
        malos.append(f"el texto tiene {largo(lam.get('texto'))} letras (maximo {texto})")
    for campo, tope in (("chip", MAX_CHIP), ("kick", MAX_KICK), ("etiqueta", MAX_ETIQUETA)):
        if largo(lam.get(campo)) > tope:
            malos.append(f"{campo} tiene {largo(lam.get(campo))} letras (maximo {tope})")
    filas = lam.get("lista") or []
    if len(filas) > MAX_FILAS:
        malos.append(f"la lista tiene {len(filas)} filas (maximo {MAX_FILAS})")
    for fila in filas:
        if largo((fila or {}).get("texto")) > MAX_LISTA:
            malos.append(f"una fila de la lista tiene {largo(fila.get('texto'))} letras (maximo {MAX_LISTA})")
    return malos


def anotar_problemas(nombre, problemas):
    """Deja lo que fallo en problemas/<nombre>.txt (vacio = nada), para quien escribe los posts."""
    os.makedirs(PROBLEMAS, exist_ok=True)
    with open(os.path.join(PROBLEMAS, f"{nombre}.txt"), "w", encoding="utf-8", newline="\n") as fh:
        fh.write("".join(p + "\n" for p in problemas))


def leer_yaml(ruta):
    import yaml
    with open(ruta, encoding="utf-8") as fh:
        return yaml.safe_load(fh) or {}


def archivos_de_contenido():
    return sorted(glob.glob(os.path.join(CONTENIDO, "*.yaml")))


def leer_post(ruta):
    post = leer_yaml(ruta)
    post.setdefault("id", os.path.splitext(os.path.basename(ruta))[0])
    return post


def archivos_del_post(post):
    """Las imagenes que le corresponden: posts/<id>/1.jpg, 2.jpg..."""
    return [f"posts/{post['id']}/{i}.jpg" for i in range(1, len(post.get("laminas") or []) + 1)]


def problemas_del_post(post, plantilla=PLANTILLA):
    """Lo que impediria fabricar o publicar el post. Lista vacia = todo bien."""
    pid = post.get("id", "?")
    malos = []
    laminas = post.get("laminas") or []
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", str(pid)):
        malos.append(f"{pid}: el id solo lleva minusculas, numeros y guiones")
    if post.get("idioma", "en") not in FIJOS:
        malos.append(f"{pid}: idioma debe ser en o es")
    if not str(post.get("caption", "")).strip():
        malos.append(f"{pid}: falta caption")
    etiquetas = post.get("hashtags") or []
    if not isinstance(etiquetas, list) or len(etiquetas) > 30:
        malos.append(f"{pid}: hashtags debe ser una lista de hasta 30")
    elif len(str(post.get("caption", ""))) + sum(len(str(e)) + 2 for e in etiquetas) > 2200:
        malos.append(f"{pid}: el texto del post pasa de 2200 caracteres")
    if not 1 <= len(laminas) <= 10:
        malos.append(f"{pid}: un post lleva de 1 a 10 laminas, tiene {len(laminas)}")
    for n, lam in enumerate(laminas, 1):
        tipo = (lam or {}).get("tipo")
        if tipo not in TIPOS_LAMINA:
            malos.append(f"{pid}: lamina {n}: tipo debe ser uno de {', '.join(TIPOS_LAMINA)}")
            continue
        if not str(lam.get("titulo", "")).strip() and tipo != "mensaje":
            malos.append(f"{pid}: lamina {n}: falta titulo")
        if tipo == "mensaje" and not str(lam.get("texto", "")).strip():
            malos.append(f"{pid}: lamina {n}: falta texto")
        for campo, carpeta in ARCHIVOS_DE_LAMINA:
            nombre = lam.get(campo)
            if nombre and not os.path.isfile(os.path.join(plantilla, carpeta, str(nombre))):
                malos.append(f"{pid}: lamina {n}: no existe plantilla/{carpeta}/{nombre}")
        tema = lam.get("tema", post.get("tema", "noche"))
        if tema not in TEMAS:
            malos.append(f"{pid}: lamina {n}: tema debe ser uno de {', '.join(TEMAS)}")
        if lam.get("personaje") and tema != "noche":
            malos.append(f"{pid}: lamina {n}: los personajes solo van con el tema noche (su fondo es navy)")
        if lam.get("personaje") and lam.get("foto"):
            malos.append(f"{pid}: lamina {n}: personaje o foto, no los dos")
        if tipo == "pantalla" and not lam.get("pantalla"):
            malos.append(f"{pid}: lamina {n}: falta pantalla")
        for fila in lam.get("lista") or []:
            if (fila or {}).get("color", "teal") not in COLORES:
                malos.append(f"{pid}: lamina {n}: color debe ser uno de {', '.join(COLORES)}")
        malos += [f"{pid}: lamina {n}: {m}" for m in problemas_de_tamano(lam)]
    return malos


# ── Texto → HTML ────────────────────────────────────────────────

def t(texto):
    """Texto del post a HTML: escapa todo, *asi* resalta en teal, salto de linea = <br>."""
    seguro = html.escape(str(texto or "").strip(), quote=False)
    seguro = re.sub(r"\*([^*\n]+)\*", r'<span class="hl">\1</span>', seguro)
    return seguro.replace("\n", "<br>")


def data_uri(ruta):
    ext = os.path.splitext(ruta)[1].lower().lstrip(".")
    mime = "image/jpeg" if ext in ("jpg", "jpeg") else "image/png"
    with open(ruta, "rb") as fh:
        return f"data:{mime};base64," + base64.b64encode(fh.read()).decode()


def cabecera(etiqueta, logo):
    return (f'<div class="topbar"><div class="brand"><img src="{logo}" alt="">'
            f'<span class="wm">Xupra<span class="e">Estate</span></span></div>'
            f'<span class="count">{html.escape(str(etiqueta or ""))}</span></div>')


def html_lamina(lam, n, numeradas, total_numeradas, fijos, logo, plantilla=PLANTILLA, tema_post="noche"):
    tipo = lam["tipo"]
    tema = lam.get("tema", tema_post)
    clases = ["slide", f"t-{tema}"]
    fondo = ""          # lo que va detras del texto: un personaje 3D o una foto real
    foto = data_uri(os.path.join(plantilla, "fotos", lam["foto"])) if lam.get("foto") else None
    if lam.get("personaje"):
        clases.append("con-personaje")
        fondo = (f'<img class="char" src="{data_uri(os.path.join(plantilla, "personajes", lam["personaje"]))}" alt="">'
                 '<div class="scrim"></div>')
    elif foto and tipo in ("punto", "mensaje"):
        clases.append("con-franja")        # la foto arriba, el contenido debajo
        fondo = f'<div class="franja"><img src="{foto}" alt=""></div>'
    elif foto:
        clases.append("con-foto")          # la foto a sangre, con duotono y velo
        fondo = f'<img class="foto-bg" src="{foto}" alt=""><div class="foto-tinte"></div><div class="foto-velo"></div>'
    burbujas = '<div class="bub b1"></div><div class="bub b2"></div><div class="bub b3"></div>'
    abre = lambda extra="": f'<div class="{" ".join(clases + ([extra] if extra else []))}" id="s{n}">'

    if tipo == "cierre":
        return (f'{abre("cta")}{burbujas}{fondo}<img class="cta-logo" src="{logo}" alt="">'
                f'<h2 class="cta-h disp">{t(lam["titulo"])}</h2><p class="cta-sub">{t(lam.get("texto"))}</p>'
                f'<div class="cta-btn">{fijos["gratis"]}</div><div class="cta-link">{fijos["bio"]}</div>'
                f'<div class="wmf">Xupra<span class="e">Estate</span></div></div>')

    if tipo == "frase":
        sub = f'<p class="frase-sub">{t(lam["texto"])}</p>' if lam.get("texto") else ""
        return (f'{abre("frase")}{burbujas}{fondo}{cabecera(lam.get("etiqueta"), logo)}'
                f'<div class="comilla">“</div><h2 class="frase-h">{t(lam["titulo"])}</h2>{sub}</div>')

    if tipo == "portada":
        kick = f'<span class="kick">● {t(lam["kick"])}</span>' if lam.get("kick") else ""
        sub = f'<p class="cover-sub">{t(lam["texto"])}</p>' if lam.get("texto") else ""
        desliza = "" if lam.get("sola") else f'<div class="swipe"><span class="arrow">→</span> {fijos["desliza"]}</div>'
        return (f'{abre()}{burbujas}{fondo}{cabecera(lam.get("etiqueta"), logo)}'
                f'<div class="body">{kick}<h1 class="cover-h disp">{t(lam["titulo"])}</h1>{sub}{desliza}</div></div>')

    if tipo == "pantalla":
        kick = f'<span class="kick" style="margin-top:44px">● {t(lam["kick"])}</span>' if lam.get("kick") else ""
        sub = f'<p class="pt-sub">{t(lam["texto"])}</p>' if lam.get("texto") else ""
        corte = int(lam.get("subir", 0))   # px que se sube la captura para mostrar otra parte
        img = data_uri(os.path.join(plantilla, "pantallas", lam["pantalla"]))
        return (f'{abre("pantalla")}{burbujas}{cabecera(lam.get("etiqueta"), logo)}'
                f'<div class="body">{kick}<h1 class="pt-h disp">{t(lam["titulo"])}</h1>{sub}'
                f'<div class="phone"><img src="{img}" style="margin-top:-{corte}px" alt=""></div></div></div>')

    # punto y mensaje: laminas numeradas
    etiqueta = lam.get("etiqueta") or f"{numeradas:02d} / {total_numeradas:02d}"
    cabeza = (f'<div class="msg-head"><div class="numC">{numeradas}</div>'
              f'<div class="chip">{t(lam.get("chip"))}</div></div>')
    titulo = f'<div class="pt-title">{t(lam["titulo"])}</div>' if lam.get("titulo") else ""
    if tipo == "mensaje":
        cuerpo = (f'<div class="chatwrap"><div class="bubble">{t(lam["texto"])}'
                  f'<span class="meta">{html.escape(str(lam.get("hora", "10:24 AM")))}<span class="ok">✓✓</span></span></div></div>')
    elif lam.get("lista"):
        filas = "".join(f'<div class="fila"><span class="dot" style="color:{COLORES[f.get("color", "teal")]}"></span>'
                        f'<span>{t(f.get("texto"))}</span></div>' for f in lam["lista"])
        cuerpo = f'<div class="lista">{filas}</div>'
    elif lam.get("personaje") or lam.get("foto"):
        cuerpo = f'<p class="plain">{t(lam.get("texto"))}</p>'
    else:
        clase = "card quote" if lam.get("cita") else "card"
        cuerpo = f'<div class="cardwrap"><div class="{clase}">{t(lam.get("texto"))}</div></div>'
    return (f'{abre()}<div class="bub b1"></div><div class="bub b3"></div>{fondo}'
            f'{cabecera(etiqueta, logo)}<div class="body">{cabeza}{titulo}{cuerpo}</div></div>')


def html_del_post(post, plantilla=PLANTILLA):
    fijos = FIJOS[post.get("idioma", "en")]
    logo = data_uri(os.path.join(plantilla, "logo.png"))
    with open(os.path.join(plantilla, "estilo.css"), encoding="utf-8") as fh:
        css = fh.read()
    laminas = post["laminas"]
    total = sum(1 for l in laminas if l["tipo"] in ("punto", "mensaje"))
    partes, numeradas = [], 0
    for n, lam in enumerate(laminas, 1):
        if lam["tipo"] in ("punto", "mensaje"):
            numeradas += 1
        partes.append(html_lamina(lam, n, numeradas, total, fijos, logo, plantilla, post.get("tema", "noche")))
    fuentes = ('<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>'
               '<link href="https://fonts.googleapis.com/css2?family=Sora:wght@600;700;800&family=DM+Sans:ital,wght@0,400;0,500;0,600;0,700;1,500&display=swap" rel="stylesheet">')
    return f'<!DOCTYPE html><html><head><meta charset="UTF-8">{fuentes}<style>{css}</style></head><body>{"".join(partes)}</body></html>'


def huella(post, plantilla=PLANTILLA):
    """Cambia cuando cambia el contenido del post o el diseno: asi solo se rehace lo necesario."""
    h = hashlib.sha256(json.dumps(post, sort_keys=True, ensure_ascii=False).encode())
    # Los saltos de linea se igualan: el mismo archivo en Windows y en GitHub da la misma huella.
    for ruta in (os.path.join(plantilla, "estilo.css"), os.path.abspath(__file__)):
        with open(ruta, "rb") as fh:
            h.update(fh.read().replace(bytes([13, 10]), bytes([10])))
    with open(os.path.join(plantilla, "logo.png"), "rb") as fh:
        h.update(fh.read())
    for lam in post.get("laminas") or []:
        for campo, carpeta in ARCHIVOS_DE_LAMINA:
            if lam.get(campo):
                with open(os.path.join(plantilla, carpeta, lam[campo]), "rb") as fh:
                    h.update(fh.read())
    return h.hexdigest()[:16]


# Comprueba en el navegador que nada se salga de su lamina ni quede cortado.
REVISION_JS = """
() => {
  const malos = [];
  if (!document.fonts.check("800 40px Sora") || !document.fonts.check("500 40px 'DM Sans'")) malos.push('las fuentes de la marca no cargaron');
  document.querySelectorAll('.slide').forEach((s, i) => {
    const caja = s.getBoundingClientRect();
    const zona = s.querySelector('.body') || s;
    if (zona.scrollHeight > zona.clientHeight + 2) malos.push(`lamina ${i + 1}: el texto no cabe (sobran ${zona.scrollHeight - zona.clientHeight}px)`);
    s.querySelectorAll('.cover-h,.cover-sub,.pt-title,.card,.bubble,.plain,.lista,.cta-h,.cta-sub,.cta-btn,.pt-h,.pt-sub,.kick,.chip,.frase-h,.frase-sub').forEach(el => {
      const r = el.getBoundingClientRect();
      if (r.right > caja.right - 40 || r.left < caja.left + 40) malos.push(`lamina ${i + 1}: un texto se sale por un lado`);
      if (el.scrollWidth > el.clientWidth + 2) malos.push(`lamina ${i + 1}: una palabra es demasiado larga para su caja`);
    });
  });
  return [...new Set(malos)];
}
"""


def generar(posts, destino=POSTS, plantilla=PLANTILLA):
    """Dibuja las laminas de cada post. Devuelve la lista de problemas encontrados."""
    from playwright.sync_api import sync_playwright
    problemas = []
    with sync_playwright() as p:
        canal = os.environ.get("NAVEGADOR")           # en un computador con Edge: NAVEGADOR=msedge
        navegador = p.chromium.launch(channel=canal) if canal else p.chromium.launch()
        pagina = navegador.new_page(viewport={"width": ANCHO, "height": ALTO}, device_scale_factor=1)
        for post in posts:
            pagina.set_content(html_del_post(post, plantilla), wait_until="networkidle")
            pagina.evaluate("() => document.fonts.ready")
            pagina.wait_for_timeout(500)
            # Una captura nunca se sube mas de lo que mide: el telefono no queda con un hueco abajo.
            pagina.evaluate("""() => document.querySelectorAll('.phone img').forEach(img => {
              const pedido = -parseFloat(img.style.marginTop || '0');
              const tope = Math.max(0, img.getBoundingClientRect().height - img.parentElement.clientHeight + 18);
              img.style.marginTop = `-${Math.min(pedido, tope)}px`;
            })""")
            malos = pagina.evaluate(REVISION_JS)
            if malos:
                problemas += [f"{post['id']}: {m}" for m in malos]
                continue                                   # no se guarda una imagen defectuosa
            carpeta = os.path.join(destino, post["id"])
            os.makedirs(carpeta, exist_ok=True)
            for viejo in glob.glob(os.path.join(carpeta, "*.jpg")):
                os.remove(viejo)
            for n in range(1, len(post["laminas"]) + 1):
                pagina.locator(f"#s{n}").screenshot(path=os.path.join(carpeta, f"{n}.jpg"), type="jpeg", quality=92)
            with open(os.path.join(carpeta, "huella.txt"), "w", encoding="utf-8") as fh:
                fh.write(huella(post, plantilla) + "\n")
            print(f"hecho  {post['id']}  ({len(post['laminas'])} laminas)")
        navegador.close()
    return problemas


def al_dia(post, destino=POSTS, plantilla=PLANTILLA):
    carpeta = os.path.join(destino, post["id"])
    try:
        with open(os.path.join(carpeta, "huella.txt"), encoding="utf-8") as fh:
            guardada = fh.read().strip()
    except OSError:
        return False
    completas = all(os.path.isfile(os.path.join(os.path.dirname(destino), a)) for a in archivos_del_post(post))
    return completas and guardada == huella(post, plantilla)


def encolar_nuevos(posts, cola=os.path.join(RAIZ, "cola.yaml")):
    """Anade al final de la cola los posts que aun no estan en ella. Devuelve cuales."""
    import yaml
    with open(cola, encoding="utf-8") as fh:
        texto = fh.read()
    ya = {str(f.get("contenido") or f.get("video") or f.get("episodio") or f.get("id")) for f in (yaml.safe_load(texto) or [])}
    nuevos = [p["id"] for p in posts if p["id"] not in ya]
    if nuevos:
        with open(cola, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(texto.rstrip() + "\n" + "".join(f"- contenido: {i}\n" for i in nuevos))
    return nuevos


def estado(posts):
    """Lo que necesita saber quien va a escribir posts nuevos: cuanto hay en espera y de que."""
    import recibir
    with open(os.path.join(RAIZ, "cola.yaml"), encoding="utf-8") as fh:
        _, bloques = recibir.bloques_de(fh.read())
    try:
        with open(os.path.join(RAIZ, "publicados.json"), encoding="utf-8") as fh:
            publicados = json.load(fh)
    except (OSError, ValueError):
        publicados = {}
    espera = [b for b in bloques if recibir.id_de(b) not in publicados]
    videos = sum(1 for b in espera if recibir.es_video(b))
    print(f"en espera: {len(espera)} posts ({len(espera) - videos} de imagen, {videos} videos)")
    print(f"publicados: {len(publicados)}")
    print("posts de imagen ya escritos (id | tema | laminas | titulo):")
    for post in posts:
        laminas = post.get("laminas") or []
        titulo = " ".join(str((laminas[0] if laminas else {}).get("titulo", "")).split()).replace("*", "")
        forma = " ".join(str(l.get("tipo", "?"))[:3] + ("+p" if l.get("personaje") else "") + ("+f" if l.get("foto") else "") for l in laminas)
        print(f"  {post['id']} | {post.get('tema', 'noche')} | {forma} | {titulo}")
    print("videos de lista ya escritos (id | tema | gancho):")
    for ruta in sorted(glob.glob(os.path.join(RAIZ, "videos", "*.yaml"))):
        v = leer_yaml(ruta)
        print(f"  {os.path.splitext(os.path.basename(ruta))[0]} | {v.get('tema', 'noche')} | {str(v.get('gancho', '')).replace('*', '')}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--todo", action="store_true", help="regenerar todos los posts")
    ap.add_argument("--revisar", action="store_true", help="solo comprobar los archivos de contenido")
    ap.add_argument("--estado", action="store_true", help="cuantos posts faltan por salir y de que tratan")
    args = ap.parse_args()

    posts = [leer_post(r) for r in archivos_de_contenido()]
    ids = [p["id"] for p in posts]
    problemas, buenos = [], []
    for post in posts:
        malos = problemas_del_post(post)
        if ids.count(post["id"]) > 1:
            malos.append(f"{post['id']}: id repetido")
        problemas += malos
        if not malos:
            buenos.append(post)
    if args.estado:
        estado(posts)
        return
    if args.revisar:
        if problemas:
            print("\n".join(problemas))
            sys.exit(1)
        print(f"contenido correcto: {len(posts)} posts")
        return

    # Un post mal escrito se salta: los demas se dibujan y entran a la cola.
    pendientes = buenos if args.todo else [p for p in buenos if not al_dia(p)]
    if not pendientes:
        print(f"nada que generar: {len(buenos)} posts al dia")
    else:
        problemas += generar(pendientes)
    nuevos = encolar_nuevos([p for p in buenos if al_dia(p)])
    if nuevos:
        print("anadidos al final de la cola: " + ", ".join(nuevos))
    anotar_problemas("imagenes", problemas)
    if problemas:
        print("\n".join("::error::" + m for m in problemas))
        sys.exit(1)


if __name__ == "__main__":
    main()
