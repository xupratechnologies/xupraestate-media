# xupraestate-media

Publica uno o dos posts al día en el Instagram de XupraEstate, sin depender de
que haya un computador encendido.

GitHub Actions toma el siguiente post de la cola, Instagram descarga la imagen
o el video desde GitHub Pages y la Graph API de Meta lo publica. El repositorio
es público porque Instagram descarga los archivos por URL. Aquí solo hay
material de marketing: ningún dato de clientes y ninguna llave.

## Cómo funciona

```
todos los días, 7:00 pm de Miami
  |
  |-- revisa cola.yaml (archivos, textos, límites de Instagram)
  |-- toma el primer post que no esté en publicados.json
  |-- lo publica (foto, carrusel o Reel)
  |-- lo anota en publicados.json
  |-- si quedan menos de 4 posts, la corrida sale en rojo y GitHub avisa por correo
```

No hay fechas en la cola. Sale uno por día, en orden. Si un día falla, ese post
sale al día siguiente.

## Estructura

| | |
|---|---|
| `cola.yaml` | la cola: tipo, archivos, texto y hashtags de cada post |
| `publicados.json` | lo que ya salió (lo escribe el robot; no editar a mano) |
| `posts/` | imágenes `.jpg` de 1080×1350 |
| `reels/` | videos `.mp4` de 1080×1920 |
| `publicar.py` | el publicador |

## Configuración (una sola vez)

Secrets del repositorio (Settings → Secrets and variables → Actions):

| | |
|---|---|
| `FB_PAGE_TOKEN` | token del usuario del sistema de Meta, con permisos `instagram_basic`, `instagram_content_publish` y `pages_read_engagement` |
| `IG_USER_ID` | id de la cuenta de Instagram profesional vinculada a la página de Facebook |

Variable del repositorio:

| | |
|---|---|
| `PAGES_BASE_URL` | `https://xupratechnologies.github.io/xupraestate-media` |
| `POSTS_POR_DIA` | `1` (solo a las 7:00 pm) o `2` (12:30 pm y 7:00 pm). Sin definir cuenta como 1 |

Mientras falten los secrets, la corrida diaria termina en verde con un aviso y
no publica nada.

## Añadir posts

1. Copia las imágenes a `posts/<nombre>/` o el video a `reels/`.
2. Añade un bloque al final de `cola.yaml`.
3. Comprueba con `python publicar.py --revisar` y haz commit.

No hay revisión antes de publicar: lo que se encola sale tal cual.

## Probar sin publicar

Actions → Publicar en Instagram → Run workflow, marcando **dry_run**. Crea el
contenedor en Meta pero no lo publica; los contenedores caducan solos en 24 h.

## Pausar

Actions → Publicar en Instagram → menú "···" → Disable workflow.
