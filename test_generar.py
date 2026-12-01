"""Pruebas del generador de imagenes. Se corren con: python test_generar.py
No abren el navegador: comprueban el texto, las reglas y la cola."""
import os
import shutil
import tempfile

import generar as g
import publicar as p


def post_de_prueba():
    return {
        "id": "prueba-1", "idioma": "en", "caption": "hola", "hashtags": ["x"],
        "laminas": [
            {"tipo": "portada", "titulo": "Hola *mundo*", "texto": "sub"},
            {"tipo": "punto", "chip": "uno", "titulo": "Titulo", "texto": "texto"},
            {"tipo": "mensaje", "chip": "dos", "texto": "Hi [name]"},
            {"tipo": "cierre", "titulo": "Fin", "texto": "adios"},
        ],
    }


def test_el_texto_se_escapa_y_el_asterisco_resalta():
    assert g.t("Hola *mundo*") == 'Hola <span class="hl">mundo</span>'
    assert g.t("a\nb") == "a<br>b"
    assert g.t("<script>alert(1)</script>") == "&lt;script&gt;alert(1)&lt;/script&gt;"
    assert g.t(None) == ""


def test_cada_lamina_tiene_su_imagen():
    assert g.archivos_del_post(post_de_prueba()) == [f"posts/prueba-1/{n}.jpg" for n in (1, 2, 3, 4)]


def test_un_post_correcto_no_tiene_problemas():
    assert g.problemas_del_post(post_de_prueba()) == []


def test_detecta_lo_que_impediria_dibujar_o_publicar():
    malo = post_de_prueba()
    malo["id"] = "Con Espacios"
    malo["caption"] = ""
    malo["idioma"] = "fr"
    malo["laminas"] = [
        {"tipo": "poster", "titulo": "x"},
        {"tipo": "punto", "chip": "a"},
        {"tipo": "mensaje", "chip": "a"},
        {"tipo": "pantalla", "titulo": "x"},
        {"tipo": "portada", "titulo": "x", "personaje": "no-existe.jpg"},
        {"tipo": "punto", "titulo": "x", "lista": [{"color": "morado", "texto": "x"}]},
    ]
    texto = " | ".join(g.problemas_del_post(malo))
    for esperado in ("el id solo lleva", "falta caption", "idioma debe ser", "lamina 1: tipo debe ser", "lamina 2: falta titulo",
                     "lamina 3: falta texto", "lamina 4: falta pantalla", "lamina 5: no existe plantilla/personajes/no-existe.jpg",
                     "lamina 6: color debe ser"):
        assert esperado in texto, esperado
    assert "de 1 a 10 laminas" in " ".join(g.problemas_del_post({**post_de_prueba(), "laminas": []}))


def test_el_html_numera_solo_los_puntos_y_cambia_con_el_idioma():
    en = g.html_del_post(post_de_prueba())
    assert "01 / 02" in en and "02 / 02" in en          # la portada y el cierre no cuentan
    assert "14 days free" in en and "Swipe" in en
    es = g.html_del_post({**post_de_prueba(), "idioma": "es"})
    assert "14 días gratis" in es and "Desliza" in es
    assert 'id="s1"' in en and 'id="s4"' in en


def test_la_huella_cambia_con_el_contenido():
    a, b = post_de_prueba(), post_de_prueba()
    assert g.huella(a) == g.huella(b)
    b["laminas"][1]["texto"] = "otro texto"
    assert g.huella(a) != g.huella(b)


def test_un_post_nuevo_entra_al_final_de_la_cola_una_sola_vez():
    with tempfile.TemporaryDirectory() as raiz:
        cola = os.path.join(raiz, "cola.yaml")
        with open(cola, "w", encoding="utf-8") as fh:
            fh.write("# cabecera\n- id: video-1\n  tipo: reel\n- contenido: viejo\n")
        posts = [{"id": "viejo"}, {"id": "nuevo-1"}, {"id": "nuevo-2"}]
        assert g.encolar_nuevos(posts, cola) == ["nuevo-1", "nuevo-2"]
        assert g.encolar_nuevos(posts, cola) == []
        with open(cola, encoding="utf-8") as fh:
            texto = fh.read()
        assert texto.startswith("# cabecera\n- id: video-1")
        assert texto.endswith("- contenido: viejo\n- contenido: nuevo-1\n- contenido: nuevo-2\n")


def test_la_cola_lee_el_post_desde_su_archivo_de_contenido():
    with tempfile.TemporaryDirectory() as raiz:
        os.makedirs(os.path.join(raiz, "contenido"))
        import yaml
        with open(os.path.join(raiz, "contenido", "prueba-1.yaml"), "w", encoding="utf-8") as fh:
            yaml.safe_dump(post_de_prueba(), fh, allow_unicode=True)
        fila = p.desde_contenido({"contenido": "prueba-1"}, raiz)
        assert fila["id"] == "prueba-1" and fila["tipo"] == "carrusel"
        assert fila["archivos"] == [f"posts/prueba-1/{n}.jpg" for n in (1, 2, 3, 4)]
        assert fila["caption"] == "hola" and fila["hashtags"] == ["x"]
        # una sola lamina es una foto; un video pasa sin tocar
        with open(os.path.join(raiz, "contenido", "sola.yaml"), "w", encoding="utf-8") as fh:
            yaml.safe_dump({**post_de_prueba(), "id": "sola", "laminas": post_de_prueba()["laminas"][:1]}, fh)
        assert p.desde_contenido({"contenido": "sola"}, raiz)["tipo"] == "foto"
        video = {"id": "v", "tipo": "reel", "archivos": ["reels/v.mp4"], "caption": "x"}
        assert p.desde_contenido(video, raiz) is video
        # un contenido que no existe se nota en la revision, no se publica a ciegas
        assert p.problemas_de([p.desde_contenido({"contenido": "fantasma"}, raiz)], raiz) != []


def test_todo_el_contenido_real_esta_bien():
    # Un post recien escrito aun no esta en la cola: ponerlo es trabajo del
    # generador, y la revision de la cola corre despues de el.
    # En GitHub no se comprueba aqui: alli un post mal escrito se salta sin
    # detener a los demas, y eso lo decide generar.py.
    if os.environ.get("GITHUB_ACTIONS"):
        return
    posts = [g.leer_post(r) for r in g.archivos_de_contenido()]
    assert posts, "no hay contenido"
    for post in posts:
        assert g.problemas_del_post(post) == [], post["id"]


def test_un_texto_que_no_cabe_se_detecta_sin_abrir_el_navegador():
    def malos(lam):
        return " ".join(g.problemas_de_tamano(lam))
    assert malos({"tipo": "portada", "titulo": "Short *title*\nsecond line", "texto": "x" * 90}) == ""
    assert "4 lineas" in malos({"tipo": "portada", "titulo": "a\nb\nc\nd"})
    assert "19 letras" in malos({"tipo": "portada", "titulo": "x" * 19})
    assert malos({"tipo": "portada", "titulo": "*" + "x" * 18 + "*"}) == ""          # los asteriscos no cuentan
    assert "maximo 14" in malos({"tipo": "portada", "titulo": "x" * 15, "personaje": "llave.jpg"})
    assert malos({"tipo": "portada", "titulo": "x" * 18, "foto": "sala.jpg"}) == ""  # la foto de portada va de fondo
    assert "maximo 116" in malos({"tipo": "punto", "titulo": "a", "texto": "x" * 117, "foto": "sala.jpg"})
    assert "maximo 122" in malos({"tipo": "punto", "titulo": "a", "texto": "x" * 123, "personaje": "llave.jpg"})
    assert malos({"tipo": "punto", "titulo": "a", "texto": "x" * 170}) == ""
    assert "maximo 175" in malos({"tipo": "mensaje", "texto": "x" * 176})
    assert "chip" in malos({"tipo": "punto", "titulo": "a", "chip": "x" * 21})
    assert "4 filas" in malos({"tipo": "punto", "titulo": "a", "lista": [{"texto": "a"}] * 4})
    post = post_de_prueba()
    post["hashtags"] = ["x"] * 31
    assert "hasta 30" in " ".join(g.problemas_del_post(post))
    post["hashtags"], post["caption"] = ["x"], "y" * 2200
    assert "2200" in " ".join(g.problemas_del_post(post))


def test_un_video_de_lista_nuevo_queda_entre_dos_imagenes():
    import recibir as r
    import videos as v
    I, V = "- contenido: i{}", "- video: v{}"
    # la semana dejo cuatro imagenes al final: el video va en medio de ellas
    assert r.donde_poner_al_final([V.format(1), I.format(1), I.format(2), I.format(3), I.format(4)]) == 3
    # si el final de la cola son videos, se busca un hueco antes
    assert r.donde_poner_al_final([I.format(1), I.format(2), I.format(3), V.format(1)]) == 2
    assert r.donde_poner_al_final([]) == 0 and r.donde_poner_al_final([V.format(1)]) == 1
    with tempfile.TemporaryDirectory() as raiz:
        cola = os.path.join(raiz, "cola.yaml")
        with open(cola, "w", encoding="utf-8") as fh:
            fh.write("# cabecera\n\n- video: a\n- contenido: b\n- contenido: c\n- contenido: d\n")
        assert v.encolar_nuevos([{"id": "nuevo"}], cola) == ["nuevo"]
        with open(cola, encoding="utf-8") as fh:
            cabeza, bloques = r.bloques_de(fh.read())
        assert cabeza == "# cabecera" and bloques == ["- video: a", "- contenido: b", "- video: nuevo", "- contenido: c", "- contenido: d"]


def test_el_calendario_junta_la_cola_y_lo_publicado():
    import calendario as c
    import datetime
    cola = [
        {"id": "v", "tipo": "reel", "archivos": ["reels/v.mp4"], "caption": chr(10).join(["", "Primera linea", "segunda"]), "hashtags": ["a"]},
        {"id": "f", "tipo": "foto", "archivos": ["posts/f/1.jpg"], "caption": "Foto"},
    ]
    d = c.armar(cola, {"v": {"fecha": "2026-12-01", "media_id": "1", "enlace": "https://x"}}, 2, "", datetime.datetime(2026, 12, 2, 9, 0))
    assert d["por_dia"] == 2 and d["horas"] == ["12:30", "19:00"] and d["conectado"] is False
    assert d["posts"][0]["portada"] == "reels/portadas/v.jpg" and d["posts"][1]["portada"] == "posts/f/1.jpg"
    assert d["posts"][0]["titulo"] == "Primera linea"
    assert d["posts"][0]["publicado"] == {"fecha": "2026-12-01", "enlace": "https://x"} and d["posts"][1]["publicado"] is None
    assert "media_id" not in json_texto(d) and c.armar(cola, {}, 1, "x", datetime.datetime(2026, 12, 2))["horas"] == ["19:00"]
    otra = dict(d, generado="otra hora")
    assert c.igual_salvo_la_hora(d, otra) and not c.igual_salvo_la_hora(d, dict(d, por_dia=1))


def test_los_temas_y_las_fotos():
    post = post_de_prueba()
    post["tema"] = "claro"
    post["laminas"][0]["foto"] = "puerta.jpg"                 # portada: foto a sangre
    post["laminas"][1]["foto"] = "sala.jpg"                   # punto: foto en franja
    post["laminas"].insert(3, {"tipo": "frase", "titulo": "Una *frase*", "tema": "teal"})
    assert g.problemas_del_post(post) == []
    h = g.html_del_post(post)
    assert 'class="slide t-claro con-foto"' in h and 'class="slide t-claro con-franja"' in h
    assert 'class="slide t-teal frase"' in h and 'class="foto-velo"' in h
    malo = post_de_prueba()
    malo["tema"] = "morado"
    assert "tema debe ser" in " ".join(g.problemas_del_post(malo))
    malo = post_de_prueba()
    malo["tema"] = "claro"
    malo["laminas"][0]["personaje"] = "mujer-1.jpg"
    assert "solo van con el tema noche" in " ".join(g.problemas_del_post(malo))
    malo = post_de_prueba()
    malo["laminas"][0]["foto"] = "no-existe.jpg"
    assert "no existe plantilla/fotos/no-existe.jpg" in " ".join(g.problemas_del_post(malo))


def video_de_prueba():
    return {
        "id": "v-prueba", "idioma": "en", "tema": "teal", "caption": "hola", "hashtags": ["x"],
        "chip": "Save this", "gancho": "3 things to do *before* a showing", "sub": "Five minutes.", "etiqueta": "Step", "burbuja": False,
        "puntos": [{"cat": "a", "titulo": "Uno", "texto": "texto uno"}, {"cat": "b", "texto": "texto dos"}, {"cat": "c", "texto": "texto tres"}],
        "cierre": "Every showing, *on time*",
    }


def test_un_video_de_lista_se_valida_antes_de_armarlo():
    import videos as v
    bueno = video_de_prueba()
    assert v.problemas_del_video(bueno) == []
    assert v.segundos(bueno) == 16.8                       # 3 s + 3 puntos de 3.4 s + 3.6 s
    assert v.largo("5 things *after* an open house") == 28   # los asteriscos no cuentan
    props = v.props_de(bueno)
    assert "caption" not in props and props["puntos"][1] == {"cat": "b", "texto": "texto dos"}
    malo = video_de_prueba()
    malo["tema"] = "morado"
    malo["gancho"] = "x" * 90
    malo["puntos"] = malo["puntos"][:2]
    malo["caption"] = ""
    texto = " | ".join(v.problemas_del_video(malo))
    for esperado in ("tema debe ser", "gancho tiene 90 caracteres", "de 3 a 6 puntos", "falta caption"):
        assert esperado in texto, esperado
    largo = video_de_prueba()
    largo["puntos"][0]["texto"] = "y" * 180
    assert "el texto tiene 180 caracteres" in " ".join(v.problemas_del_video(largo))
    largo["burbuja"] = True                                # un mensaje de chat admite algo mas
    assert v.problemas_del_video(largo) == []
    assert v.huella(bueno) == v.huella(video_de_prueba()) and v.huella(bueno) != v.huella(dict(bueno, tema="claro"))
    assert v.huella(bueno) == v.huella(dict(bueno, caption="otro texto"))   # el texto del post no cambia el video


def test_el_control_de_volumen_rechaza_lo_que_suena_mal():
    import videos as v
    assert v.problemas_de_sonido((-19.4, -3.3)) == []
    assert "volumen medio" in v.problemas_de_sonido((-30.0, -12.0))[0]      # la musica no se oiria
    assert "satura" in v.problemas_de_sonido((-17.0, 0.0))[0]
    assert v.problemas_de_sonido(None) == ["no se pudo medir el sonido"]


def test_un_video_entra_a_la_cola_y_la_cola_lo_entiende():
    import videos as v
    with tempfile.TemporaryDirectory() as raiz:
        cola = os.path.join(raiz, "cola.yaml")
        with open(cola, "w", encoding="utf-8") as fh:
            fh.write("- contenido: viejo\n- video: ya-estaba\n")
        assert v.encolar_nuevos([{"id": "ya-estaba"}, {"id": "v-prueba"}], cola) == ["v-prueba"]
        assert v.encolar_nuevos([{"id": "ya-estaba"}, {"id": "v-prueba"}], cola) == []
        os.makedirs(os.path.join(raiz, "videos"))
        import yaml
        with open(os.path.join(raiz, "videos", "v-prueba.yaml"), "w", encoding="utf-8") as fh:
            yaml.safe_dump(video_de_prueba(), fh)
        fila = p.desde_contenido({"video": "v-prueba"}, raiz)
        assert fila == {"id": "v-prueba", "tipo": "reel", "archivos": ["reels/v-prueba.mp4"], "caption": "hola", "hashtags": ["x"]}
        assert "no existe reels/v-prueba.mp4" in " ".join(p.problemas_de([fila], raiz))   # sin el archivo armado no se publica


def test_un_borrador_de_la_serie_se_revisa_antes_de_bajarlo():
    import recibir as r
    bueno = {"titulo": "What if 2", "video_url": "https://d2ol7oe51mr4n9.cloudfront.net/user_x/abc.mp4", "caption": "hola", "hashtags": ["a"]}
    assert r.problemas_del_borrador("ep02_open_house", bueno) == []
    assert "epNN_tema" in " ".join(r.problemas_del_borrador("Episodio 2", bueno))
    for url in ("http://d2ol7oe51mr4n9.cloudfront.net/a.mp4", "https://evil.example.com/a.mp4", "https://x.cloudfront.net/a.zip", ""):
        assert "video_url" in " ".join(r.problemas_del_borrador("ep02_x_y", dict(bueno, video_url=url))), url
    assert "falta caption" in " ".join(r.problemas_del_borrador("ep02_x_y", dict(bueno, caption="")))
    assert "2200" in " ".join(r.problemas_del_borrador("ep02_x_y", dict(bueno, caption="x" * 2300)))


def test_un_video_que_no_sirve_no_entra():
    import recibir as r
    bien = {"ancho": 1080, "alto": 1920, "duracion": 52.0, "sonido": True, "media": -20.6, "pico": -1.2}
    assert r.problemas_del_video(bien) == []
    assert "no 1080x1920" in r.problemas_del_video(dict(bien, ancho=1920, alto=1080))[0]
    assert "dura" in r.problemas_del_video(dict(bien, duracion=12.0))[0]
    assert "no tiene sonido" in r.problemas_del_video(dict(bien, sonido=False, media=None))[0]
    assert "volumen medio" in r.problemas_del_video(dict(bien, media=-34.0))[0]
    assert "satura" in r.problemas_del_video(dict(bien, pico=0.0))[0]


def test_el_episodio_entra_al_frente_y_van_tres_seguidos_como_mucho():
    import recibir as r
    V, I, E = "- id: v{}NLX  tipo: reel".replace("NLX", chr(10)), "- contenido: i{}", "- episodio: e{}"
    cola = [V.format(1), I.format(1), V.format(2), I.format(2), I.format(3), V.format(3), I.format(4), I.format(5)]
    # nada publicado: es el siguiente en salir
    assert r.donde_poner(cola, {}) == 0 and r.donde_poner([], {}) == 0
    # con el primero publicado, va justo despues
    assert r.donde_poner(cola, {"v1": {}}) == 1
    # detras de los episodios que ya esperan al frente
    assert r.donde_poner([E.format(1), E.format(2)] + cola, {}) == 2
    # tres en fila: se deja pasar un post de otro tipo
    tres = [E.format(1), E.format(2), E.format(3)]
    assert r.donde_poner(tres + cola, {}) == 4
    # los que acaban de salir tambien cuentan
    assert r.donde_poner(tres + cola, {"e1": {}, "e2": {}, "e3": {}}) == 4
    assert r.donde_poner(tres + cola, {"e1": {}, "e2": {}, "e3": {}, "v1": {}}) == 4
    assert r.donde_poner(tres[:2] + cola, {"e1": {}, "e2": {}}) == 2
    assert r.donde_poner(tres, {}) == 3
    assert r.es_video(E.format(1)) and r.es_video("- video: x") and not r.es_video(I.format(1))
    assert r.es_de_la_serie("- id: aNLX  tipo: reelNLX  serie: what_if".replace("NLX", chr(10))) and not r.es_de_la_serie(V.format(1))
    with tempfile.TemporaryDirectory() as raiz:
        ruta, pub = os.path.join(raiz, "cola.yaml"), os.path.join(raiz, "publicados.json")
        with open(ruta, "w", encoding="utf-8") as fh:
            fh.write("# cabecera" + chr(10) + chr(10) + (chr(10) * 2).join(cola) + chr(10))
        assert r.encolar("ep02_x", ruta, pub) == 1 and r.encolar("ep02_x", ruta, pub) is None
        cabeza, bloques = r.bloques_de(open(ruta, encoding="utf-8").read())
        assert cabeza == "# cabecera" and bloques[0] == "- episodio: ep02_x" and len(bloques) == 9
        fila = p.desde_contenido({"episodio": "ep02_x"}, raiz)
        assert fila["tipo"] == "reel" and fila["archivos"] == ["reels/ep02_x.mp4"]


def json_texto(d):
    import json
    return json.dumps(d)


if __name__ == "__main__":
    pruebas = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for prueba in pruebas:
        prueba()
        print("ok ", prueba.__name__)
    print(f"{len(pruebas)} pruebas pasaron")
    shutil.rmtree(os.path.join(os.path.dirname(os.path.abspath(__file__)), "__pycache__"), ignore_errors=True)
