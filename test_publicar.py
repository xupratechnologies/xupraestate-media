"""Pruebas del publicador. Se corren con: python test_publicar.py"""
import os
import tempfile

import publicar as p


def cola_de_prueba(raiz):
    os.makedirs(os.path.join(raiz, "posts", "a"))
    os.makedirs(os.path.join(raiz, "reels"))
    for nombre in ("posts/a/1.jpg", "posts/a/2.jpg", "reels/b.mp4"):
        open(os.path.join(raiz, nombre), "wb").close()
    return [
        {"id": "a", "tipo": "carrusel", "archivos": ["posts/a/1.jpg", "posts/a/2.jpg"], "caption": "hola", "hashtags": ["x"]},
        {"id": "b", "tipo": "reel", "archivos": ["reels/b.mp4"], "caption": "video"},
    ]


def test_cola_correcta_no_tiene_problemas():
    with tempfile.TemporaryDirectory() as raiz:
        assert p.problemas_de(cola_de_prueba(raiz), raiz) == []


def test_detecta_lo_que_haria_fallar_en_meta():
    with tempfile.TemporaryDirectory() as raiz:
        cola = cola_de_prueba(raiz)
        cola.append({"id": "a", "tipo": "foto", "archivos": ["posts/a/1.jpg"], "caption": "x"})          # id repetido
        cola.append({"id": "c", "tipo": "carrusel", "archivos": ["posts/a/1.jpg"], "caption": "x"})      # 1 sola imagen
        cola.append({"id": "d", "tipo": "foto", "archivos": ["posts/no-existe.jpg"], "caption": "x"})    # falta el archivo
        cola.append({"id": "e", "tipo": "foto", "archivos": ["posts/a/1.png"], "caption": "x"})          # no es jpg
        cola.append({"id": "f", "tipo": "reel", "archivos": ["reels/b.mp4"], "caption": ""})             # sin texto
        cola.append({"id": "g", "tipo": "reel", "archivos": ["reels/b.mp4"], "caption": "x" * 2300})     # texto largo
        cola.append({"id": "h", "tipo": "historia", "archivos": ["reels/b.mp4"], "caption": "x"})        # tipo raro
        cola.append({"id": "i", "tipo": "foto", "archivos": ["../secreto.jpg"], "caption": "x"})         # fuera del repo
        texto = " | ".join(p.problemas_de(cola, raiz))
        for esperado in ("a: id repetido", "c: un carrusel lleva de 2 a 10", "d: no existe", "e: posts/a/1.png deberia terminar en .jpg",
                         "f: falta caption", "g: el texto tiene", "h: tipo debe ser", "i: ruta no valida"):
            assert esperado in texto, esperado


def test_sale_el_primero_que_no_se_ha_publicado():
    with tempfile.TemporaryDirectory() as raiz:
        cola = cola_de_prueba(raiz)
        assert p.siguiente(cola, {})["id"] == "a"
        assert p.siguiente(cola, {"a": {"fecha": "2026-12-01"}})["id"] == "b"
        assert p.siguiente(cola, {"a": {}, "b": {}}) is None
        assert [f["id"] for f in p.pendientes(cola, {"a": {}})] == ["b"]


def test_la_serie_sale_primero_todos_los_dias():
    cola = [{"id": "i1"}, {"id": "e1", "serie": "what_if"}, {"id": "i2"}, {"id": "e2", "serie": "what_if"}]
    for fecha in ("2026-12-07", "2026-12-08", "2026-12-09", "2026-12-10", "2026-12-11", "2026-12-12", "2026-12-13"):
        assert p.siguiente(cola, {}, fecha)["id"] == "e1", fecha
    # tres franjas de un dia: primero los episodios, despues lo demas
    hechos, orden = {}, []
    for _ in range(3):
        f = p.siguiente(cola, hechos, "2026-12-07")
        orden.append(f["id"]); hechos[f["id"]] = {}
    assert orden == ["e1", "e2", "i1"]
    # sin episodios, sale lo que haya
    assert p.siguiente([{"id": "i1"}], {}, "2026-12-08")["id"] == "i1"
    assert p.siguiente(cola, {"i1": {}, "e1": {}, "i2": {}, "e2": {}}, "2026-12-08") is None
    assert p.desde_contenido({"episodio": "x"}).get("serie") == "what_if"


def test_cuenta_los_posts_de_cada_dia():
    publicados = {"a": {"fecha": "2026-12-01"}, "b": {"fecha": "2026-12-01"}, "c": {"fecha": "2026-12-02"}}
    assert p.publicados_el(publicados, "2026-12-01") == 2
    assert p.publicados_el(publicados, "2026-12-02") == 1
    assert p.publicados_el({}, "2026-12-01") == 0


def test_el_limite_diario_es_1_2_o_3():
    assert p.posts_por_dia("3") == 3
    assert p.posts_por_dia("2") == 2
    assert p.posts_por_dia("1") == 1
    for raro in (None, "", "dos", "0", "4", "-1"):
        assert p.posts_por_dia(raro) == 1, raro


def test_las_franjas_que_publican_segun_el_ritmo():
    assert p.franjas_activas(1) == ["noche"]
    assert p.franjas_activas(2) == ["tarde", "noche"]
    assert p.franjas_activas(3) == ["manana", "tarde", "noche"]
    assert p.toca_en_franja("manana", 1) is False
    assert p.toca_en_franja("manana", 3) is True
    assert p.FRANJAS == {"manana": "11:00", "tarde": "15:00", "noche": "19:00"}


def test_cada_franja_publica_una_vez():
    pub = {"a": {"fecha": "2026-12-05", "franja": "manana"},
           "b": {"fecha": "2026-12-04"},   # anotado antes de las franjas: era la noche
           "c": {"fecha": "2026-12-05", "franja": "noche"}}
    assert p.publicados_en_franja(pub, "2026-12-05", "manana") == 1
    assert p.publicados_en_franja(pub, "2026-12-05", "tarde") == 0
    assert p.publicados_en_franja(pub, "2026-12-04", "noche") == 1


def test_el_texto_lleva_los_hashtags_con_almohadilla():
    assert p.texto_del_post({"caption": "Hola\n", "hashtags": ["uno", "#dos"]}) == "Hola\n\n#uno #dos"
    assert p.texto_del_post({"caption": "Hola"}) == "Hola"


def test_el_token_nunca_se_imprime():
    os.environ["FB_PAGE_TOKEN"] = "secreto123"
    try:
        assert p.limpiar("error con secreto123 dentro") == "error con <TOKEN-OCULTO> dentro"
    finally:
        del os.environ["FB_PAGE_TOKEN"]


def test_la_cola_real_esta_bien():
    assert p.problemas_de(p.leer_cola()) == []


def test_solo_videos():
    cola = [{"id": "f", "tipo": "foto"}, {"id": "r", "tipo": "reel"}, {"id": "c", "tipo": "carrusel"}]
    assert [f["id"] for f in p.lo_que_sale(cola, True)] == ["r"]
    assert [f["id"] for f in p.lo_que_sale(cola, False)] == ["f", "r", "c"]
    assert p.siguiente(p.lo_que_sale(cola, True), {}, "2026-12-07")["id"] == "r"


if __name__ == "__main__":
    pruebas = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for prueba in pruebas:
        prueba()
        print("ok ", prueba.__name__)
    print(f"{len(pruebas)} pruebas pasaron")

