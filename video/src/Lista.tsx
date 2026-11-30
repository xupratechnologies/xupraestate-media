import {
  AbsoluteFill, Audio, Img, Sequence, staticFile,
  useCurrentFrame, useVideoConfig, interpolate, spring, Easing,
} from "remotion";
import { loadFont as loadSora } from "@remotion/google-fonts/Sora";
import { loadFont as loadDM } from "@remotion/google-fonts/DMSans";

// Video de lista ("5 cosas"): un gancho, una tarjeta por punto y el cierre con
// la llamada a la accion. Solo musica, sin voz. Todo se anima con el cuadro
// actual (useCurrentFrame): en Remotion las animaciones CSS no sirven.

const { fontFamily: SORA } = loadSora("normal", { weights: ["700", "800"], subsets: ["latin"] });
const { fontFamily: DM } = loadDM("normal", { weights: ["500", "600", "700"], subsets: ["latin"] });

const T_GANCHO = 90;
const T_PUNTO = 102;
const T_CIERRE = 108;
// Sin voz, la musica lleva el video. Con este nivel el archivo final queda en
// unos -19 dB de media, igual que los videos narrados (aprobado por el dueno).
const NIVEL_MUSICA = 0.9;

const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;

export type Idioma = "en" | "es";
export type Tema = "noche" | "claro" | "teal";
export type Punto = { cat: string; titulo?: string; texto: string };
export type ListaProps = {
  idioma: Idioma;
  tema: Tema;
  chip: string;
  gancho: string;          // *asi* sale en el color de acento
  sub: string;
  etiqueta: string;        // "Signal", "Mistake", "Message"
  burbuja: boolean;        // el texto de cada punto como mensaje de chat
  puntos: Punto[];
  cierre: string;
};

export const duracion = (p: ListaProps) => T_GANCHO + p.puntos.length * T_PUNTO + T_CIERRE;

const FIJOS: Record<Idioma, { lema: string; boton: string; enlace: string }> = {
  en: { lema: "XupraEstate: the CRM for real estate agents.", boton: "14 days free · no credit card", enlace: "→ xupraestate.com · Link in bio" },
  es: { lema: "XupraEstate: el CRM para agentes de bienes raíces.", boton: "14 días gratis · sin tarjeta", enlace: "→ xupraestate.com · Link en la bio" },
};

// Los mismos tres temas que las imagenes (plantilla/estilo.css).
type Paleta = {
  fondo: string; base: string; texto: string; suave: string; acento: string; marca: string;
  chipFondo: string; chipBorde: string; chipTexto: string; etiqueta: string;
  numFondo: string; tarjeta: string; tarjetaTexto: string; tarjetaAcento: string; sombra: string;
  boton: string; enlace: string; burbuja: string; burbujaBorde: string; logoFondo: string;
};
const PALETAS: Record<Tema, Paleta> = {
  noche: {
    fondo: "radial-gradient(130% 60% at 15% 0%, #1d3e72 0%, rgba(29,62,114,0) 55%), radial-gradient(120% 60% at 100% 100%, #15827e 0%, rgba(21,130,126,0) 45%), linear-gradient(165deg,#0f2547 0%,#0a1830 100%)",
    base: "#0a1830", texto: "#fff", suave: "#c4d2ef", acento: "#0EA5A0", marca: "#0EA5A0",
    chipFondo: "rgba(245,158,11,.16)", chipBorde: "rgba(245,158,11,.5)", chipTexto: "#f7c46c", etiqueta: "#F59E0B",
    numFondo: "linear-gradient(150deg,#0EA5A0,#0b837f)", tarjeta: "#fff", tarjetaTexto: "#0D1F3C", tarjetaAcento: "#0b837f", sombra: "0 34px 80px rgba(0,0,0,.45)",
    boton: "linear-gradient(150deg,#0EA5A0,#0b837f)", enlace: "#9fb0c9",
    burbuja: "radial-gradient(circle at 35% 30%, rgba(255,255,255,.10), rgba(14,165,160,.05))", burbujaBorde: "rgba(255,255,255,.06)", logoFondo: "transparent",
  },
  claro: {
    fondo: "radial-gradient(120% 55% at 0% 0%, #dff3f2 0%, rgba(223,243,242,0) 55%), radial-gradient(110% 60% at 100% 100%, #dbe6ff 0%, rgba(219,230,255,0) 50%), linear-gradient(165deg,#f7f9ff 0%,#eef2fc 100%)",
    base: "#f3f6fd", texto: "#0D1F3C", suave: "#47597a", acento: "#0c8f8a", marca: "#0EA5A0",
    chipFondo: "rgba(14,165,160,.12)", chipBorde: "rgba(14,165,160,.45)", chipTexto: "#0b7f7b", etiqueta: "#c97a06",
    numFondo: "linear-gradient(150deg,#0EA5A0,#0b837f)", tarjeta: "#fff", tarjetaTexto: "#0D1F3C", tarjetaAcento: "#0b837f", sombra: "0 30px 70px rgba(13,31,60,.16)",
    boton: "linear-gradient(150deg,#0EA5A0,#0b837f)", enlace: "#6b7c9c",
    burbuja: "radial-gradient(circle at 35% 30%, rgba(14,165,160,.16), rgba(37,99,235,.06))", burbujaBorde: "rgba(14,165,160,.14)", logoFondo: "transparent",
  },
  teal: {
    fondo: "radial-gradient(120% 55% at 10% 0%, #2cc4bd 0%, rgba(44,196,189,0) 55%), radial-gradient(110% 60% at 100% 100%, #0a5d68 0%, rgba(10,93,104,0) 55%), linear-gradient(165deg,#12a8a2 0%,#0b7d80 100%)",
    base: "#0e9b98", texto: "#fff", suave: "#dff7f5", acento: "#FCD34D", marca: "#0D1F3C",
    chipFondo: "rgba(13,31,60,.22)", chipBorde: "rgba(255,255,255,.4)", chipTexto: "#fff", etiqueta: "#FCD34D",
    numFondo: "#0D1F3C", tarjeta: "#fff", tarjetaTexto: "#0D1F3C", tarjetaAcento: "#0b837f", sombra: "0 34px 80px rgba(4,50,52,.42)",
    boton: "#0D1F3C", enlace: "rgba(255,255,255,.82)",
    burbuja: "radial-gradient(circle at 35% 30%, rgba(255,255,255,.20), rgba(255,255,255,.04))", burbujaBorde: "rgba(255,255,255,.14)", logoFondo: "#fff",
  },
};

// "Texto con *acento* en medio": lo que va entre asteriscos toma el color de acento.
const Acento: React.FC<{ texto: string; color: string }> = ({ texto, color }) => (
  <>{texto.split("*").map((parte, i) => (i % 2 === 1 ? <span key={i} style={{ color }}>{parte}</span> : <span key={i}>{parte}</span>))}</>
);

const Fondo: React.FC<{ c: Paleta }> = ({ c }) => (
  <AbsoluteFill style={{ background: c.fondo }}>
    <div style={{ position: "absolute", width: 520, height: 520, borderRadius: "50%", top: -160, right: -140, background: c.burbuja, border: `1px solid ${c.burbujaBorde}` }} />
    <div style={{ position: "absolute", width: 260, height: 260, borderRadius: "50%", bottom: 260, left: -110, background: c.burbuja, border: `1px solid ${c.burbujaBorde}` }} />
  </AbsoluteFill>
);

const Marca: React.FC<{ c: Paleta }> = ({ c }) => (
  <div style={{ position: "absolute", top: 96, left: 90, right: 90, display: "flex", alignItems: "center", gap: 18, zIndex: 5 }}>
    <Img src={staticFile("logo.png")} style={{ width: 64, height: 64, objectFit: "contain" }} />
    <span style={{ fontFamily: DM, fontWeight: 700, fontSize: 34, color: c.texto }}>Xupra<span style={{ color: c.marca }}>Estate</span></span>
  </div>
);

const Gancho: React.FC<{ p: ListaProps; c: Paleta }> = ({ p, c }) => {
  const f = useCurrentFrame();
  const op = interpolate(f, [0, 14], [0, 1], clamp);
  const y = interpolate(f, [0, 22], [50, 0], { ...clamp, easing: Easing.out(Easing.cubic) });
  const subOp = interpolate(f, [24, 40], [0, 1], clamp);
  // El titular se achica solo si es largo, para que nunca se salga.
  const largo = p.gancho.replace(/\*/g, "").length;
  const tam = largo <= 34 ? 112 : largo <= 46 ? 100 : largo <= 58 ? 88 : 78;
  return (
    <AbsoluteFill style={{ justifyContent: "center", padding: "0 90px" }}>
      <div style={{ opacity: op, transform: `translateY(${y}px)` }}>
        <div style={{ display: "inline-flex", alignItems: "center", gap: 14, background: c.chipFondo, border: `1.5px solid ${c.chipBorde}`, color: c.chipTexto, fontFamily: DM, fontWeight: 700, fontSize: 30, letterSpacing: 2, padding: "14px 30px", borderRadius: 100, textTransform: "uppercase", marginBottom: 44 }}>● {p.chip}</div>
        <div style={{ fontFamily: SORA, fontWeight: 800, fontSize: tam, lineHeight: 1.04, letterSpacing: -2, color: c.texto }}>
          <Acento texto={p.gancho} color={c.acento} />
        </div>
      </div>
      <div style={{ opacity: subOp, fontFamily: DM, fontSize: 44, color: c.suave, marginTop: 40, fontWeight: 500 }}>{p.sub}</div>
    </AbsoluteFill>
  );
};

const PuntoVista: React.FC<{ n: number; p: ListaProps; punto: Punto; c: Paleta }> = ({ n, p, punto, c }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const cabOp = interpolate(f, [0, 12], [0, 1], clamp);
  const cabY = interpolate(f, [0, 16], [30, 0], { ...clamp, easing: Easing.out(Easing.cubic) });
  const titOp = interpolate(f, [6, 18], [0, 1], clamp);
  const s = spring({ frame: f - 12, fps, config: { damping: 14, mass: 0.7 } });
  const escala = interpolate(s, [0, 1], [0.86, 1]);
  const tarOp = interpolate(f, [12, 26], [0, 1], clamp);
  const largo = punto.texto.replace(/\*/g, "").length;
  const tam = (p.burbuja ? 52 : 48) - (largo > 150 ? 6 : largo > 115 ? 3 : 0);
  return (
    <AbsoluteFill style={{ justifyContent: "center", padding: "0 90px" }}>
      <div style={{ opacity: cabOp, transform: `translateY(${cabY}px)`, display: "flex", alignItems: "center", gap: 28, marginBottom: 34 }}>
        <div style={{ width: 118, height: 118, borderRadius: "50%", background: c.numFondo, display: "flex", alignItems: "center", justifyContent: "center", fontFamily: SORA, fontWeight: 800, fontSize: 60, color: "#fff", boxShadow: "0 16px 34px rgba(13,31,60,.28)" }}>{n}</div>
        <div>
          <div style={{ fontFamily: DM, fontWeight: 700, fontSize: 34, letterSpacing: 2, color: c.etiqueta, textTransform: "uppercase" }}>{p.etiqueta} {n} / {p.puntos.length}</div>
          <div style={{ fontFamily: DM, fontWeight: 600, fontSize: 34, color: c.suave, marginTop: 6 }}>{punto.cat}</div>
        </div>
      </div>
      {punto.titulo && (
        <div style={{ opacity: titOp, fontFamily: SORA, fontWeight: 800, fontSize: 74, lineHeight: 1.06, letterSpacing: -1.5, color: c.texto, marginBottom: 38 }}>{punto.titulo}</div>
      )}
      <div style={{ transform: `scale(${escala})`, opacity: tarOp, transformOrigin: "left center" }}>
        <div style={{ background: p.burbuja ? "#dcf8c6" : c.tarjeta, color: c.tarjetaTexto, borderRadius: 44, borderTopLeftRadius: 12, padding: "54px 58px", fontFamily: DM, fontSize: tam, lineHeight: 1.42, fontWeight: 500, boxShadow: c.sombra }}>
          <Acento texto={punto.texto} color={c.tarjetaAcento} />
          {p.burbuja && (
            <div style={{ display: "flex", justifyContent: "flex-end", gap: 10, marginTop: 24, fontSize: 30, color: "#64748B", fontWeight: 600 }}>9:24 <span style={{ color: "#34b7f1" }}>✓✓</span></div>
          )}
        </div>
      </div>
    </AbsoluteFill>
  );
};

const Cierre: React.FC<{ p: ListaProps; c: Paleta }> = ({ p, c }) => {
  const f = useCurrentFrame();
  const { fps } = useVideoConfig();
  const s = spring({ frame: f, fps, config: { damping: 13, mass: 0.6 } });
  const logo = interpolate(s, [0, 1], [0.6, 1]);
  const op = interpolate(f, [0, 14], [0, 1], clamp);
  const b = spring({ frame: f - 18, fps, config: { damping: 12 } });
  const boton = interpolate(b, [0, 1], [0.8, 1]);
  const t = FIJOS[p.idioma];
  return (
    <AbsoluteFill style={{ justifyContent: "center", alignItems: "center", textAlign: "center", padding: "0 90px" }}>
      <Img src={staticFile("logo.png")} style={{ width: 200, height: 200, objectFit: "contain", transform: `scale(${logo})`, background: c.logoFondo, borderRadius: 48, padding: c.logoFondo === "transparent" ? 0 : 26, filter: "drop-shadow(0 18px 40px rgba(13,31,60,.3))" }} />
      <div style={{ opacity: op, fontFamily: SORA, fontWeight: 800, fontSize: 80, lineHeight: 1.07, letterSpacing: -1.5, color: c.texto, marginTop: 44, maxWidth: 920 }}>
        <Acento texto={p.cierre} color={c.acento} />
      </div>
      <div style={{ opacity: op, fontFamily: DM, fontSize: 42, color: c.suave, marginTop: 30, maxWidth: 840, fontWeight: 500 }}>{t.lema}</div>
      <div style={{ transform: `scale(${boton})`, marginTop: 52, background: c.boton, color: "#fff", fontFamily: DM, fontWeight: 700, fontSize: 50, padding: "36px 64px", borderRadius: 24, boxShadow: "0 20px 44px rgba(13,31,60,.3)" }}>{t.boton}</div>
      <div style={{ opacity: op, fontFamily: DM, fontSize: 36, color: c.enlace, marginTop: 30, fontWeight: 700 }}>{t.enlace}</div>
    </AbsoluteFill>
  );
};

const Musica: React.FC = () => {
  const { durationInFrames } = useVideoConfig();
  return (
    <Audio
      src={staticFile("musica/fondo.mp3")}
      volume={f => NIVEL_MUSICA * interpolate(f, [0, 12, durationInFrames - 40, durationInFrames - 1], [0, 1, 1, 0], clamp)}
    />
  );
};

export const Lista: React.FC<ListaProps> = (p) => {
  const c = PALETAS[p.tema] ?? PALETAS.noche;
  return (
    <AbsoluteFill style={{ backgroundColor: c.base }}>
      <Fondo c={c} />
      <Marca c={c} />
      <Sequence durationInFrames={T_GANCHO}><Gancho p={p} c={c} /></Sequence>
      {p.puntos.map((punto, i) => (
        <Sequence key={i} from={T_GANCHO + i * T_PUNTO} durationInFrames={T_PUNTO} layout="none">
          <PuntoVista n={i + 1} p={p} punto={punto} c={c} />
        </Sequence>
      ))}
      <Sequence from={T_GANCHO + p.puntos.length * T_PUNTO} durationInFrames={T_CIERRE} layout="none">
        <Cierre p={p} c={c} />
      </Sequence>
      <Musica />
    </AbsoluteFill>
  );
};

// Solo para abrir el proyecto en el estudio de Remotion; los videos reales llegan por --props.
export const EJEMPLO: ListaProps = {
  idioma: "en", tema: "noche", chip: "Save this", gancho: "3 things to do *before* a showing", sub: "Takes five minutes.",
  etiqueta: "Step", burbuja: false,
  puntos: [
    { cat: "The day before", titulo: "Confirm the time", texto: "A short message the day before saves you a *wasted trip*." },
    { cat: "One hour before", titulo: "Check the listing", texto: "Price changes and new offers happen *the same day*." },
    { cat: "At the door", titulo: "Arrive first", texto: "Lights on, doors open. The first minute *sets the tone*." },
  ],
  cierre: "Every showing, *on your calendar*",
};
