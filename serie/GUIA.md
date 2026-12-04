# "What if…?" series for XupraEstate — production guide

This file is read by the scheduled cloud task that makes each episode. It is the
place to change the creative direction: edit it here and the next run follows it.

## What XupraEstate is

A CRM app for independent real-estate agents in the United States (many of them
Hispanic). It replaces leads scattered across WhatsApp, Excel and phone notes.
Account: @xupraestate. Site: xupraestate.com. 14-day free trial, no credit card.

## The series

45–55 second vertical shorts (1080×1920), in ENGLISH, in Higgsfield Content
Factory's what-if format, Toy Planet style. Each one shows, with humour, an
everyday mistake of an agent who works from memory and how XupraEstate fixes it,
asks the viewer to create a free account, and LOOPS back to its own start.

## Formats: change them every episode (owner, 2026-12-04)

The owner does not want every video built the same way ("como Xupra Gamers: varios
temas"). Three episodes go out each day, side by side in the feed. Read the
`formato` of the last three entries in `serie/episodios.yaml` (an entry without
one was WHAT IF) and pick a format NOT used in any of them that suits the topic:

- WHAT IF: the classic. "What if you…?", the disaster from memory, then the same
  day again with XupraEstate.
- THREE MISTAKES: three mistakes about one topic, escalating from small to absurd,
  each one fixed in a beat by a real feature.
- ONE DAY: one agent's day from 7 am to 9 pm told by the clock, the chaos piling
  up hour by hour, then the same clock with XupraEstate.
- POV: "POV: …" in the first second, a tiny sketch seen through the agent's eyes
  (a client's text, a showing, a call) that goes wrong and is saved.
- BEFORE / AFTER: the screen split down the middle, the same Monday played on both
  sides at once, memory on the left, XupraEstate on the right.
- QUIZ: a question to the viewer in the first second ("Which of these clients are
  you about to lose?"), three toy options, the answer and why at the end.

The title on screen and the first line follow the format (only WHAT IF starts with
"What if"). Write the format in the episode's entry as `formato:` (one of the names
above, in capitals), in the "in production" entry too.

## The look is shared; the scenes are not

The owner runs this same format for another business (an insurance agency). The
first XupraEstate episode reused that business's flood sets and he rejected it:
"the same template, not the same video".

Keep (this is the template):
- toy / tilt-shift 3D drawn by GLSL shaders, glossy rounded forms, soft sky;
- pill-shaped chips that pop with a bounce, big numbers with racing counters;
- word-by-word captions in heavy caps around y=1425, the spoken word highlighted;
- a hook in the first 2 seconds, about 12–14 shots, motion in every shot;
- a clear "from memory / with XupraEstate" turn, the closing card and the loop.

Never use (they belong to the other business): rising water or floods, a
hurricane or storm spiral, a bathtub with oars, a rubber duck, a floating couch or
TV, a life ring around a house, an umbrella blown away, a car crash, a giant
insurance policy with a red X.

Draw real estate instead. Ideas, to mix and extend: an open house with visitors
and a sign-in sheet; an agent's desk with a phone that will not stop buzzing and
an avalanche of sticky notes; a street of toy houses with FOR SALE signs turning
SOLD; a filing cabinet that bursts; leads as paper planes or balloons drifting
away; a snail carrying a late reply; a giant calendar or clock; a moving truck;
a closing table; keys the size of a person; a rival agent's car arriving first; a
phone as tall as a building; tumbleweeds through an empty inbox.

Every episode must look different from the earlier ones. `serie/episodios.yaml`
lists each episode's `escenas`: do not repeat a main set or a main gag from the
last three episodes.

Characters: the agent is a small toy figure with a big round head, a TEAL blazer
(#0EA5A0) and navy trousers (#0D1F3C) — not the yellow coat and red scarf of the
other series. Clients are other toy figures in different colours. Three facial
expressions at least (happy, worried, surprised).

Palette accents: teal #0EA5A0, navy #0D1F3C, gold #F59E0B, plus the toy world's
warm roofs and greens. Caption highlight: #FFD21F. Fonts: Archivo Black for chips
and numbers, DM Sans 700 for small text.

## The ending: call to action, then a perfect loop (owner, 2026-12-04)

- The call to action, said in full: "Create your free account at Supra Estate dot
  com. Fourteen days free. No credit card." (Written "Supra Estate" so the voice
  says it right. On screen and in captions it is always XUPRAESTATE.)
- End card while it is said, about 4–5 s: a cream rounded panel with the logo
  (https://raw.githubusercontent.com/xupratechnologies/xupraestate-media/main/plantilla/logo.png),
  the wordmark "XupraEstate", one line that fits the episode, a teal button
  "Create your free account" with XUPRAESTATE.COM in big type, and under it
  "14 days free · no credit card".
- Then the LOOP, the series' signature, never skipped: the narration's very last
  line trails off and leads straight into the first line (for example the last
  line "…and on Monday the phone rings again, and—" before a first line "What if
  you answered every new lead a day late?"), and over the last 1.5–2 s the picture
  moves back to the exact opening frame, so the end and the start join without a
  cut. Plant an open loop early (a question or a "hold that thought") and pay it
  off just before the call to action.
- The opening frame is also the cover: keep the hook text inside the centre
  square, because the profile grid crops it.

## What may be said about the app (only this)

True today: a client turns red after 3 days without contact (hot clients are
flagged after 2); a daily coach lists who to contact first; buyer-agreement
countdown with a warning 7 days before it expires; a calendar with appointments,
overdue follow-ups and expiring agreements; showing checklists with a side-by-side
comparison and a PDF for the client; notes by voice dictation; the AI suggests
profile updates from a note and the agent accepts or rejects each one; a kanban
pipeline; projected commission; contact import from a spreadsheet, the phone or a
vCard; a closing checklist per client; weekly email summary; English and Spanish.
Message templates and the metrics dashboard are in the Pro plan.

Do not claim anything else, and do not promise results ("you will close more").
Say "can", "helps". No statistics unless verified on an official or primary
source and shown with its source on screen. Money examples are fine when shown as
an example ("Example: 3% of a $300,000 sale").

## Topics

Take the first one not already in `serie/episodios.yaml`:

1. What if you never followed up after an open house?
2. What if your buyer agreement expired and you did not notice?
3. What if you answered every new lead a day late?
4. What if you lost your phone with all your client notes in it?
5. What if you showed ten houses and forgot which one they loved?
6. What if you never asked a happy client for a referral?
7. What if you double-booked two showings at the same time?
8. What if your seller heard nothing from you for two weeks?
9. What if you missed one deadline between contract and closing?
10. What if you kept your whole pipeline on sticky notes?
11. What if a hot lead went cold while you were on vacation?
12. What if you forgot what a client told you three months ago?
13. What if you treated every lead the same, hot or cold?
14. What if you had 50 leads and no idea who to call first today?
15. What if your spreadsheet got deleted?
16. What if you never wrote down the next step after a call?
17. What if you forgot a client the day after closing?
18. What if you counted your commissions from memory?
19. What if you had no idea where your closings come from?
20. What if you only worked the leads you remembered?

When the list is done, invent one in the same pattern: an everyday mistake of an
agent who works from memory, that XupraEstate really helps with.

## Music

Every episode carries the series theme under the voice (original music, no rights
to clear): https://raw.githubusercontent.com/xupratechnologies/xupraestate-media/main/serie/musica.mp3
(62 s, about -17.0 LUFS). Music gain in dB = (V - 9) - (-17.0), where V is the
voice take's integrated loudness: clearly audible under the words. The owner
could not hear a quieter mix on a phone speaker. After mixing, raise the whole
mix with plain gain until the true peak is about -1.3 dBFS; never clip.

## Delivery

Write `borradores/epNN_<slug>.yaml` (two-digit number; slug in lowercase ASCII
with underscores) with: `titulo`, `video_url` (the https address of the final
video on Higgsfield's servers, ending in .mp4), `caption` (3–4 short paragraphs in
English ending with "Create your free account: link in bio. 14 days free, no
credit card."), `hashtags` (a list, without #, 6–9 items, always including
realestateagent, realtor and xupraestate), `narracion` (the full narration) and
`escenas` (one line: the sets and gags used).

Append the episode to `serie/episodios.yaml` with `n`, `tema`, `formato` and
`escenas`.

GitHub then downloads the video, checks it (1080×1920, 30–75 s, sound between
-25 and -15 dB mean, no clipping), puts it at the front of the queue. Episodes go
out three a day, at 11:00 am, 3:00 pm and 7:00 pm Miami time. Nobody reviews it first.
