"""
Escribe calendario.json: lo que lee la pagina del calendario (index.html).

Junta la cola, lo ya publicado y el ritmo de publicacion en un solo archivo.
Lo corren los dos workflows (al generar imagenes y al publicar), de modo que la
pagina siempre muestra la cola real. Nunca escribe llaves: de Instagram solo
dice si esta conectado o no.

    python calendario.py
"""
import datetime
import json
import os

import publicar as p

SALIDA = os.path.join(p.RAIZ, "calendario.json")


def portada_de(fila):
    """La imagen que representa al post en el calendario."""
    if fila["tipo"] == "reel":
        nombre = os.path.splitext(os.path.basename(fila["archivos"][0]))[0]
        return f"reels/portadas/{nombre}.jpg"
    return fila["archivos"][0]


def titulo_de(fila):
    """La primera linea del texto del post, sin emojis colgando al final."""
    for linea in str(fila.get("caption", "")).splitlines():
        if linea.strip():
            return linea.strip()
    return fila["id"]


def armar(cola, publicados, por_dia, conectado, ahora):
    posts = []
    for fila in cola:
        hecho = publicados.get(str(fila["id"]))
        posts.append({
            "id": str(fila["id"]),
            "tipo": fila["tipo"],
            "archivos": [str(a) for a in fila["archivos"]],
            "portada": portada_de(fila),
            "titulo": titulo_de(fila),
            "caption": p.texto_del_post(fila),
            "serie": bool(fila.get("serie")),
            "publicado": {"fecha": hecho.get("fecha", ""), "enlace": hecho.get("enlace", "")} if hecho else None,
        })
    return {
        "generado": ahora.isoformat(timespec="seconds"),
        "zona": "America/New_York",
        "por_dia": por_dia,
        "horas": [p.FRANJAS[f] for f in p.franjas_activas(por_dia)],
        "conectado": bool(conectado),
        # Dias en que sale la serie, como los cuenta el navegador (domingo = 0).
        "dias_de_serie": sorted((d + 1) % 7 for d in p.DIAS_DE_SERIE),
        "minimo_en_cola": p.MINIMO_EN_COLA,
        "posts": posts,
    }


def hacer_portadas(cola, raiz=p.RAIZ):
    """Saca un cuadro de cada video que aun no tenga portada. Sin ffmpeg, no hace nada."""
    import shutil
    import subprocess
    ffmpeg = shutil.which("ffmpeg")
    hechas = []
    for fila in cola:
        if fila["tipo"] != "reel":
            continue
        destino = os.path.join(raiz, portada_de(fila))
        video = os.path.join(raiz, fila["archivos"][0])
        if os.path.isfile(destino) or not ffmpeg or not os.path.isfile(video):
            continue
        os.makedirs(os.path.dirname(destino), exist_ok=True)
        subprocess.run([ffmpeg, "-loglevel", "error", "-y", "-ss", "2.5", "-i", video, "-frames:v", "1",
                        "-vf", "scale=540:-2", "-q:v", "4", destino], check=False)
        if os.path.isfile(destino):
            hechas.append(fila["id"])
    return hechas


def igual_salvo_la_hora(a, b):
    """True cuando lo unico distinto es el momento en que se genero."""
    return {k: v for k, v in a.items() if k != "generado"} == {k: v for k, v in b.items() if k != "generado"}


def main():
    cola = p.lo_que_sale(p.leer_cola())
    nuevas = hacer_portadas(cola)
    if nuevas:
        print("portadas de video nuevas: " + ", ".join(nuevas))
    conectado = os.environ.get("FB_PAGE_TOKEN", "").strip() and os.environ.get("IG_USER_ID", "").strip()
    if not os.environ.get("GITHUB_ACTIONS"):
        # Fuera de GitHub no estan las llaves: se conserva lo que ya decia el
        # archivo, para que una corrida de prueba no marque la cuenta como desconectada.
        try:
            with open(SALIDA, encoding="utf-8") as fh:
                conectado = json.load(fh).get("conectado", False)
        except (OSError, ValueError):
            pass
    datos = armar(cola, p.leer_publicados(), p.posts_por_dia(os.environ.get("POSTS_POR_DIA")),
                  conectado, datetime.datetime.now(p.ZONA))
    try:
        with open(SALIDA, encoding="utf-8") as fh:
            if igual_salvo_la_hora(json.load(fh), datos):
                print("calendario.json: sin cambios")      # no se reescribe: no hay nada nuevo que guardar
                return
    except (OSError, ValueError):
        pass
    with open(SALIDA, "w", encoding="utf-8", newline="\n") as fh:
        json.dump(datos, fh, ensure_ascii=False, indent=1)
        fh.write("\n")
    pendientes = sum(1 for x in datos["posts"] if not x["publicado"])
    print(f"calendario.json: {len(datos['posts'])} posts, {pendientes} por publicar, {datos['por_dia']} al dia")


if __name__ == "__main__":
    main()
