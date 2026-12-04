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
| `cola.yaml` | la cola: el orden en que sale cada post |
| `contenido/` | un archivo de texto por post de imagen: láminas, texto y hashtags |
| `plantilla/` | el diseño de la marca: estilos, logo, personajes y capturas de la app |
| `generar.py` | convierte cada archivo de `contenido/` en imágenes `.jpg` de 1080×1350 |
| `posts/` | las imágenes ya dibujadas (las escribe el robot; no editar a mano) |
| `reels/` | videos `.mp4` de 1080×1920, que se suben ya hechos |
| `publicados.json` | lo que ya salió (lo escribe el robot; no editar a mano) |
| `publicar.py` | el publicador |

## Calendario

https://xupratechnologies.github.io/xupraestate-media/ muestra qué post sale cada
día, con su imagen y su texto, y lo que ya se publicó. Lee `calendario.json`, que
los dos workflows rehacen (`calendario.py`), así que siempre refleja la cola real.

## Las imágenes se hacen solas

Un post de imagen es un archivo de texto en `contenido/`. Al subirlo, GitHub
Actions (`Generar imagenes`) dibuja sus láminas con el diseño de la marca, las
guarda en `posts/` y pone el post al final de la cola. Nadie abre un programa
de diseño.

```yaml
id: en-c11-ejemplo
idioma: en                 # en | es: cambia "Swipe", "14 days free" y "Link in bio"
caption: |
  El texto que acompaña al post.
hashtags: [realtor, xupraestate]
laminas:
  - tipo: portada          # la primera
    etiqueta: Tips
    kick: copy and paste
    titulo: "5 ways to ask
for a *referral*"     # *asi* sale en teal
    texto: Copy, paste and adapt.
    personaje: mujer-1.jpg                          # opcional, de plantilla/personajes/
  - tipo: punto            # numerada: tarjeta blanca, cita, lista de colores o personaje
    chip: Timing
    titulo: "When do you
need to move?"
    texto: A date tells you *how serious they are*.
  - tipo: mensaje          # numerada: burbuja de chat
    chip: New lead
    texto: Hi [name], this is [your name]...
  - tipo: pantalla         # una captura de la app dentro de un teléfono
    titulo: "Your whole pipeline,
*on one screen*"
    pantalla: cartera.png                           # de plantilla/pantallas/
    subir: 120                                      # píxeles que se sube la captura
  - tipo: cierre           # la última: logo, "14 days free" y enlace
    titulo: Know exactly *when to ask*
    texto: XupraEstate keeps every closing, date and note.
```

Para que el feed no se vea igual todos los días hay varios estilos:

| | |
|---|---|
| `tema: noche` | navy profundo (el de siempre). El único que admite `personaje` |
| `tema: claro` | fondo claro y texto navy, como el modo claro de la app |
| `tema: teal` | teal intenso con acentos dorados |
| `foto: puerta.jpg` | una foto real de `plantilla/fotos/`: a sangre en la portada, en franja arriba en un punto |
| `tipo: frase` | una lámina de solo tipografía, con una frase grande |

El tema se pone una vez en el post y, si hace falta, se cambia en una lámina.
En `cola.yaml` conviene alternar: un video cada tres posts y nunca dos posts
seguidos con el mismo estilo.

Una sola lámina es una foto; de 2 a 10, un carrusel. Antes de guardar, el
generador comprueba en el navegador que ningún texto se salga de su lámina y
que las fuentes de la marca cargaron: si algo no cabe, la corrida falla y no
se guarda ninguna imagen defectuosa.

El texto nunca lo dibuja un modelo de IA: sale tal cual está escrito. Los
videos no se generan aquí, porque llevan voz y pantallas grabadas.

Para probar en un computador con Edge: `NAVEGADOR=msedge python generar.py`.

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
| `POSTS_POR_DIA` | `1` (7:00 pm), `2` (3:00 pm y 7:00 pm) o `3` (11:00 am, 3:00 pm y 7:00 pm). Sin definir cuenta como 1 |

Mientras falten los secrets, la corrida diaria termina en verde con un aviso y
no publica nada.

## Los videos de listas también se hacen solos

Un video de lista ("5 cosas", con música y sin voz) es un archivo de texto en
`videos/`. Al subirlo, GitHub lo arma (`videos.py` + el proyecto de `video/`),
comprueba que el volumen esté en su sitio y lo pone al final de la cola.

```yaml
id: en-v03-ejemplo
idioma: en
tema: teal                 # noche | claro | teal
caption: |
  El texto que acompaña al post.
hashtags: [realtor, xupraestate]
chip: Save this
gancho: "5 things to do *after* an open house"   # *asi* sale en el color de acento
sub: The follow-up is the real work.
etiqueta: Step             # "Step 1 / 5"
burbuja: false             # true: cada punto se ve como un mensaje de chat
puntos:                    # de 3 a 6
  - cat: That same evening
    titulo: Write down who came          # opcional
    texto: "Name, phone and one detail *while you still remember it*."
cierre: "Every visitor, *followed up on time*"
```

Cada punto dura 3.4 segundos; un video de 5 puntos, unos 24. Los textos tienen
tope de largo para que nada se salga de su tarjeta, y un video cuyo sonido no
quede cerca de -19 dB no se guarda.

Los videos narrados, con voz y pantallas grabadas de la app, no se generan
aquí: se hacen aparte y se suben ya hechos a `reels/`.

## La serie "What if…?" se hace sola

Una tarea programada en la nube de Claude hace tres episodios al día, a las 3, 5 y
7 am de Miami (video Toy Planet con voz y música); cada corrida hace uno y sube solo un borrador `borradores/epNN_tema.yaml` con la dirección
del video. GitHub lo recibe (`recibir.py`): baja el video, comprueba tamaño,
duración y volumen, lo deja en `reels/`, guarda su texto en `serie/hechos/` y lo
coloca al frente de la cola, detrás de los episodios que ya esperan ahí.

Desde el 4 dic 2026 (pedido del dueño) los episodios salen **primero en cada franja,
todos los días**: 11:00 am, 3:00 pm y 7:00 pm. Si en una franja no hay episodio listo
(una corrida falló o se acabaron los créditos de Higgsfield), sale lo siguiente del
resto de la cola, así nunca queda un hueco. Los días están en `DIAS_DE_SERIE` y las
horas en `FRANJAS`, los dos en `publicar.py`.

La dirección creativa, los temas y lo que se puede decir de la app están en
`serie/GUIA.md`: para cambiar cómo salen los episodios, se edita ese archivo.
`serie/episodios.yaml` lleva la lista de los ya hechos.

Para quitar un episodio antes de que salga: borra su línea `- episodio: …` de
`cola.yaml`.

## Los posts de la semana se escriben solos

Una tarea programada en la nube de Claude ("XupraEstate - posts de la semana")
escribe cada domingo cuatro posts de imagen y un video de lista, siguiendo
`GUIA-POSTS.md`, y sube solo sus archivos de texto. GitHub hace lo demás. Para
cambiar de qué se habla o cómo, se edita `GUIA-POSTS.md`.

- Si hay 35 posts o más en espera, esa semana no escribe nada.
- `python generar.py --estado` dice cuántos posts faltan por salir y de qué tratan.
- Los textos tienen tope de largo por lámina (`CABE` en `generar.py`).
- Un post o video mal escrito **se salta sin detener a los demás**: queda
  anotado en `problemas/` y la corrida termina en rojo. La tarea lo corrige o lo
  borra la semana siguiente.

## Añadir posts

- **Imagen o carrusel:** crea `contenido/<id>.yaml` y súbelo. GitHub dibuja las
  imágenes y lo pone al final de la cola.
- **Video de lista:** crea `videos/<id>.yaml` y súbelo. GitHub lo arma y lo pone al final de la cola.
- **Video narrado:** copia el `.mp4` a `reels/` y añade su bloque a `cola.yaml`.
- **Cambiar el orden:** mueve las líneas de `cola.yaml`.

Comprueba con `python generar.py --revisar` y `python publicar.py --revisar`.

No hay revisión antes de publicar: lo que se encola sale tal cual.

## Probar sin publicar

Actions → Publicar en Instagram → Run workflow, marcando **dry_run**. Crea el
contenedor en Meta pero no lo publica; los contenedores caducan solos en 24 h.

## Pausar

Actions → Publicar en Instagram → menú "···" → Disable workflow.
