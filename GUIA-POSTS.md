# Weekly image posts and list videos — writing guide

This file is read by the scheduled cloud task that writes each week's posts for
@xupraestate. It is the place to change the direction: edit it here and the next
run follows it. The "What if…?" series has its own guide in `serie/GUIA.md`.

## What XupraEstate is, and who reads the posts

A CRM app for independent real-estate agents in the United States (many of them
Hispanic). It replaces leads scattered across WhatsApp, Excel and phone notes.
Site: xupraestate.com. 14-day free trial, no credit card. Starter $19/month, Pro
$39/month.

The reader is a working agent with 10–50 active clients, on a phone, between
showings. Write agent to agent: warm, direct, practical, never corporate. Plain
English, short sentences. No hype words ("game-changer", "unlock", "skyrocket").
Industry terms are fine: lead, follow-up, listing, closing, buyer agreement.

Language: ENGLISH only (`idioma: en`), owner's decision for this account.

## What to write each week

Four image posts and one list video:

- 2 carousels that teach something an agent can use today (tips, scripts,
  checklists, mistakes). The app appears only on the closing slide, or in one
  slide near the end.
- 1 carousel or single image about the product in action (a `pantalla` slide with
  a real screenshot of the app).
- 1 mindset or "own your business" post (may be a short carousel with a `frase`).
- 1 list video ("5 things…", music, no voice) in `videos/`.

Run `python generar.py --estado` first. It prints how many posts are waiting and
every post and video already written.

- If 35 or more posts are waiting, write nothing this week and say so.
- Never repeat a topic or an angle that already exists. A new post must teach
  something the list does not already cover.
- Vary the look: among the four posts use at least two different `tema` values,
  at most two posts with the same slide pattern, and do not start two posts with
  the same photo or character. Look at what the last posts in the list used and
  pick something else.

Topic sources (choose what is not covered yet): first contact with a new lead;
following up without being annoying; open houses; showings and how to compare
homes; buyer agreements (what they are, tracking the end date); listing
appointments; talking to sellers; referrals and past clients; organising a
pipeline; planning the day and the week; rentals; working with first-time
buyers; working with Spanish-speaking clients; what to write down after a call;
time-wasters; solo-agent habits; using notes and voice dictation; knowing where
closings come from.

## Rules about facts (nobody reviews this before it is published)

GitHub draws the images, queues the posts and publishes one a day at 7:00 pm
Miami time. You are the last check.

- No statistics, percentages, study results or "X% of agents…" claims. None.
- No legal, tax or licensing advice. Buyer agreements may be described in
  general terms ("many states and brokerages now require a written agreement
  before touring; check your own rules"). Never state what a law requires.
- No promises of income or results. Say "can", "helps".
- No named competitors, no real people, no real client stories. Example names in
  scripts are placeholders: `[name]`, `[your name]`, `[address]`.
- Money only as a clearly labelled example ("Example: 3% of a $300,000 sale is
  $9,000").
- About the app, say ONLY what is in this list. True today: a client turns red
  after 3 days without contact (hot clients are flagged after 2); a daily coach
  lists who to contact first; buyer-agreement countdown with a warning 7 days
  before it expires; a calendar with appointments, overdue follow-ups and
  expiring agreements; showing checklists with a side-by-side comparison and a
  PDF for the client; notes by voice dictation (the phone turns speech into
  text; no audio is stored); the AI suggests profile updates from a note and the
  agent accepts or rejects each one; an AI summary of each client; a kanban
  pipeline with drag and drop; projected commission; contact import from a
  spreadsheet, the phone's contacts or a vCard; a closing checklist per client
  (buyer, renter, seller); documents per client; weekly email summary; English
  and Spanish; works on the phone from the browser. Message templates and the
  metrics dashboard are in the Pro plan.
- NOT in the app (never mention): team or multi-agent features, integrations
  (Zillow, Facebook leads, Google Calendar, Zapier), open-house sign-in mode,
  offer or net-sheet calculators, automatic sending of messages or emails to
  clients, an App Store or Play Store app, MLS access.
- Captions end with: `14 days free, no credit card. Link in bio.` Instagram does
  not allow links in captions.

If you are not sure a sentence is true, cut it.

## Image posts: `contenido/<id>.yaml`

`id` and file name: `en-cNN-short-topic` for teaching and mindset carousels,
`en-fNN-short-topic` for product posts; lowercase, digits and hyphens; NN is the
next free number of that kind. Read two or three existing files in `contenido/`
before writing: they are the model for tone, length and YAML shape.

```yaml
id: en-c12-example
idioma: en
tema: claro                # noche | claro | teal (default noche)
caption: |
  First line is the hook, with one emoji.

  One or two short paragraphs. A question that invites a comment.

  —
  14 days free, no credit card. Link in bio.
hashtags: [realestateagent, realtor, realtorlife, realtortips, <2-4 about the topic>, xupraestate]
laminas:
- tipo: portada            # always first
  etiqueta: Tips           # small label, 10 letters max
  kick: copy and paste     # small line above the title, 25 max
  titulo: "5 ways to ask\nfor a *referral*"    # \n breaks the line; *this* is the accent colour
  texto: Copy, paste and adapt.
  foto: saludo.jpg         # optional: full-bleed photo
- tipo: punto              # numbered card
  chip: Timing             # 20 letters max
  titulo: "When do you\nneed to move?"
  texto: A date tells you *how serious they are*.
- tipo: mensaje            # numbered chat bubble: a script to copy
  chip: New lead
  texto: Hi [name], this is [your name]…
- tipo: frase              # one big sentence, typography only
  titulo: "Give them a reason to answer,\n*not pressure.*"
  texto: A new listing, a price change, news about the area.
- tipo: pantalla           # a real screenshot of the app inside a phone
  titulo: "Your whole pipeline,\n*on one screen*"
  texto: Drag a client to the next stage.
  pantalla: cartera.png
  subir: 120               # pixels the screenshot is shifted up (0–300)
- tipo: cierre             # always last in a carousel: logo, free trial, link
  titulo: Know exactly *when to ask*
  texto: XupraEstate keeps every closing, date and note.
```

A carousel has 5 to 8 slides: `portada`, the middle slides, `cierre`. A single
image is one `pantalla` slide with `etiqueta` and `kick` (see `en-f01-commission`).
A `punto` may carry `cita: true` (shown as a quote) or, instead of `texto`, a
`lista` of up to 3 rows: `- color: verde|amarillo|rojo|azul|teal` + `texto`.

Sizes — letters that are seen, asterisks do not count. `python generar.py
--revisar` enforces them:

| slide | title: lines × letters per line | text |
|---|---|---|
| portada | 3 × 18 | 90 |
| portada with `personaje` | 3 × 14 | 57 |
| punto | 2 × 18 | 170 |
| punto with `personaje` | 2 × 14 | 122 |
| punto with `foto` | 2 × 14 | 116 |
| mensaje | no title | 175 |
| pantalla | 2 × 21 | 74 |
| frase | 2 × 29 | 64 |
| cierre | 1 × 51 | 117 |

Break title lines yourself with `\n`. Stay a little under the limits: a wide
word ("WWW") takes more room than a narrow one, and GitHub checks the real
drawing in a browser — a post whose text does not fit is skipped.

Pictures (use only these file names):

- `foto` (real photos; any theme; on a portada or on at most two `punto` slides
  per post): acuerdo.jpg (signing papers), casas.jpg (row of houses), familia.jpg
  (family at home), llamada.jpg (agent on the phone), llaves.jpg (handing over
  keys), planear.jpg (planning at a desk), puerta.jpg (front door), reunion.jpg
  (meeting with clients), sala.jpg (living room), saludo.jpg (handshake),
  vendido.jpg (sold sign).
- `personaje` (3D characters; ONLY with `tema: noche`; never together with
  `foto` on the same slide): mujer-1.jpg, mujer-2.jpg, hombre-1.jpg,
  hombre-2.jpg (agents), casita.jpg (little house), llave.jpg (key), letrero.jpg
  (yard sign), telefono.jpg (phone), contrato.jpg (contract).
- `pantalla` (app screenshots, in English): dashboard.png (home panel with
  follow-ups and commission), coach.png (daily coach task list), clientes.png
  (client list), cartera.png (kanban pipeline), calendario.png (month calendar),
  calendario-lista.png (agenda list), nota-escrita.png (a dictated note),
  nota-sugerencias.png (AI suggestions with a checkbox each),
  visita-registrar.png (logging a showing), visita-comparar.png (comparing
  showings side by side), metricas.png (metrics dashboard, Pro plan). Open the
  image with the Read tool before writing about it, and describe only what it
  shows.

## List videos: `videos/<id>.yaml`

`id`: `en-vNN-short-topic`. About 24 seconds, music, no voice. Read an existing
file in `videos/` first.

```yaml
id: en-v04-example
idioma: en
tema: teal                 # noche | claro | teal — not the theme of the previous video
caption: |
  (same shape as an image post)
hashtags: [realestateagent, realtor, …, xupraestate]
chip: Save this
gancho: "5 things to do *after* an open house"   # 70 letters max
sub: The follow-up is the real work.             # 60 max
etiqueta: Step             # shown as "Step 1 / 5"
burbuja: false             # true: each point looks like a chat message (scripts)
puntos:                    # 3 to 6, usually 5
- cat: That same evening
  titulo: Write down who came                    # optional, 44 max
  texto: "Name, phone and one detail *while you still remember it*."   # 170 max (210 with burbuja)
cierre: "Every visitor, *followed up on time*"   # 60 max
```

Each point is on screen for 3.4 seconds: keep `texto` to what can be read in
that time (about 15 words).

## Before you push

1. `python generar.py --revisar`, `python videos.py --revisar` and
   `python test_generar.py` must pass (install `pyyaml` with pip if missing).
2. Read `problemas/imagenes.txt` and `problemas/videos.txt`. If they name a post
   or video (GitHub could not draw it last time), fix that file — usually a text
   that is too long — or delete it.
3. Re-read every sentence against the rules about facts.
4. Commit only new files in `contenido/` and `videos/` (plus fixes from step 2).
   Do not edit `cola.yaml`, `posts/`, `reels/`, the programs, the template or
   posts that already exist: GitHub draws the images, builds the video and puts
   them in the queue by itself (images at the end, the video between two of
   them).
5. Push to `main`. If the push is rejected because the remote moved,
   `git pull --rebase origin main` and push again.
