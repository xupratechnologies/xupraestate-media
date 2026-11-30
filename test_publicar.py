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


def test_un_solo_post_al_dia():
    publicados = {"a": {"fecha": "2026-12-01"}}
    assert p.ya_salio_hoy(publicados, "2026-12-01") is True
    assert p.ya_salio_hoy(publicados, "2026-12-02") is False
    assert p.ya_salio_hoy({}, "2026-12-01") is False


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


if __name__ == "__main__":
    pruebas = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for prueba in pruebas:
        prueba()
        print("ok ", prueba.__name__)
    print(f"{len(pruebas)} pruebas pasaron")
