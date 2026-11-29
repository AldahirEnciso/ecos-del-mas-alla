"""Generador estático SEO + RSS + Atom + Sitemap + Blindaje de Seguridad para «Ecos del más allá».

100 % aislado, estático y sin credenciales:
- Lee el feed RSS público oficial de YouTube del canal (UCyze_rl40_42-ytUS8qc0KA).
- Valida estrictamente cada video_id (regex 11 chars) y URLs de miniaturas (solo i.ytimg.com).
- Escapa todo contenido HTML y añade CSP estricta, Referrer-Policy y youtube-nocookie.com.
- Cruza cada estreno público contra data/biblioteca_relatos.json (guiones literarios, categorías y capítulos).
- Genera portada, 6 páginas de categoría, 8 páginas de temas SEO, artículos individuales con JSON-LD
  (Article + VideoObject + BreadcrumbList + FAQPage), feed.xml (RSS 2.0 + WebSub hub), atom.xml,
  sitemap.xml, robots.txt y clave IndexNow.
- Envía pings gratuitos a IndexNow (Bing/DuckDuckGo/Yandex) y PubSubHubbub (Google) al publicar.
"""
import datetime
import email.utils
import html
import json
import os
import pathlib
import re
import unicodedata
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
DOCS_DIR = ROOT / "docs"
PUB_FILE = DATA_DIR / "publicados.json"
BIB_FILE = DATA_DIR / "biblioteca_relatos.json"

CHANNEL_ID = "UCyze_rl40_42-ytUS8qc0KA"
CHANNEL_HANDLE = "@ecosmasalla"
CHANNEL_URL = f"https://www.youtube.com/{CHANNEL_HANDLE}"
YT_RSS_URL = f"https://www.youtube.com/feeds/videos.xml?channel_id={CHANNEL_ID}"
SITE_URL = os.environ.get("SITE_URL", "https://aldahirenciso.github.io/ecos-del-mas-alla").rstrip("/")
SITE_NAME = "Ecos del más allá"
SITE_TAGLINE = "Relatos nocturnos de terror, folclore real de México, turnos de madrugada y leyendas urbanas."
INDEXNOW_KEY = "e7c05d31a4b84f929c11a8f0e2d6b347"
WEBSUB_HUB = "https://pubsubhubbub.appspot.com/"

VIDEO_ID_RE = re.compile(r"^[A-Za-z0-9_-]{11}$")

CSP_POLICY = (
    "default-src 'self'; "
    "script-src 'self' 'unsafe-inline'; "
    "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
    "font-src https://fonts.gstatic.com; "
    "img-src 'self' https://i.ytimg.com https://i1.ytimg.com https://i2.ytimg.com https://i3.ytimg.com https://i4.ytimg.com data:; "
    "frame-src https://www.youtube-nocookie.com https://www.youtube.com; "
    "connect-src 'self'; "
    "object-src 'none'; "
    "base-uri 'self'; "
    "form-action 'self'; "
    "upgrade-insecure-requests"
)

CATEGORIAS_META = {
    "turnos-nocturnos": {
        "nombre": "Turnos nocturnos",
        "titulo": "Relatos de Turnos Nocturnos y Oficios de Madrugada",
        "desc": "Historias reales de morgues, veladores de bodega, enfermeras de hospital, panteoneros, recepcionistas de hoteles antiguos y funerarias.",
        "faq": [
            ("¿Cuál es la regla número uno al trabajar de noche en una morgue?", "Según los relatos más compartidos por auxiliares nocturnos, si una gaveta metálica suda por fuera cuando debería estar vacía o sellada, jamás debes abrirla antes del amanecer."),
            ("¿Por qué son tan populares los relatos de veladores y guardias nocturnos?", "Porque quienes cuidan bodegas, hospitales, panteones o museos entre las 2:00 y las 4:00 AM viven en silencio absoluto donde cualquier sonido fuera de rutina se vuelve imposible de ignorar."),
        ],
    },
    "carreteras": {
        "nombre": "Carreteras y caminos",
        "titulo": "Terror en Carreteras, Traileros y Transporte Nocturno",
        "desc": "Encuentros en la carretera 57, taxistas de madrugada, desvíos del GPS, el último metro, neblina en la sierra y casetas fantasma.",
        "faq": [
            ("¿Qué advierten los traileros sobre manejar de noche en la carretera 57?", "Los operadores veteranos recomiendan nunca detenerse ante personas paradas solas en tramos sin poblados después de la medianoche y no fijar la vista en el retrovisor si percibes algo anómalo."),
            ("¿Qué hacer si el GPS te desvía por una brecha oscura de madrugada?", "Mantenerte siempre en la autopista principal iluminada aunque el mapa prometa ahorrar minutos."),
        ],
    },
    "folclore-mexico": {
        "nombre": "Folclore de México",
        "titulo": "Folclore Real de México: Duendes, Brujas y Leyendas",
        "desc": "Relatos de duendes en casa y ranchos, la Llorona, el Charro Negro, nahuales, chaneques del río y bolas de fuego en los cerros.",
        "faq": [
            ("¿Qué significa cuando el llanto de la Llorona se escucha lejos?", "En la tradición mexicana se advierte lo contrario a la intuición: si el lamento suena muy fuerte está lejos; cuando se oye débil y distante significa que ya está muy cerca."),
            ("¿Por qué dicen que los duendes trenzan las crines de los caballos?", "En comunidades rurales cuentan que montan los caballos de madrugada y tejen trenzas muy apretadas para sostenerse como estribos."),
        ],
    },
    "reglas-3am": {
        "nombre": "Reglas de las 3 AM",
        "titulo": "Reglas de la Madrugada y Terror Psicológico a las 3 AM",
        "desc": "Advertencias que jamás debes romper dentro de tu recámara entre las dos y las cuatro de la mañana.",
        "faq": [
            ("¿Por qué se recomienda no dormir con un espejo frente a la cama?", "Muchas tradiciones nocturnas sostienen que un espejo frente a la almohada genera inquietud durante la parálisis del sueño y se aconseja cubrirlo o moverlo de ángulo."),
            ("¿Qué hacer si escuchas tu nombre o golpes en la ventana a las 3 AM?", "No responder ni asomarse de inmediato y confirmar siempre antes quién está realmente en casa."),
        ],
    },
    "casas-y-objetos": {
        "nombre": "Casas y objetos malditos",
        "titulo": "Casas Antiguas, Objetos Malditos y Rituales Prohibidos",
        "desc": "Sótanos cerrados con candado, áticos prohibidos, espejos de tianguis, muñecas antiguas y reglas al salir de velorios y panteones.",
        "faq": [
            ("¿Por qué se dejan 3 monedas al salir de un cementerio viejo?", "La costumbre popular indica que dejar tres monedas junto al portón y decir gracias sirve para pedir permiso de salida y no llevarse energías pesadas a casa."),
            ("¿Qué reglas tradicionales se siguen al regresar de un velorio de noche?", "Dar una vuelta extra antes de llegar directo a casa, sacudir los zapatos afuera y evitar entrar con el mismo abrigo donde duermen niños."),
        ],
    },
    "terror-digital": {
        "nombre": "Terror digital",
        "titulo": "Terror Digital, Grabaciones y Mensajes a las 3 AM",
        "desc": "Audios grabados al dormir, cámaras de bebé, bocinas inteligentes, videollamadas congeladas, fotos misteriosas y llamadas imposibles.",
        "faq": [
            ("¿Qué es el terror digital o terror tecnológico?", "Son relatos contemporáneos donde dispositivos cotidianos —celulares, monitores de bebé, cámaras de seguridad o bocinas inteligentes— captan voces o presencias invisibles a simple vista."),
        ],
    },
}

TEMAS_SEO = {
    "duendes": ("Historias de Duendes Reales en México", "Relatos de duendes en casa, señales nocturnas, juguetes que se prenden solos y trenzas en caballos.", ["duende", "duendes", "trenzas", "juguetes"]),
    "morgue": ("Relatos de Terror en la Morgue y Hospitales", "Historias de guardias nocturnas en morgues, la gaveta 14, habitación 408 y enfermeras de madrugada.", ["morgue", "gaveta", "enfermera", "habitación 408", "habitacion 408", "cama 14"]),
    "carretera-57": ("Relatos de Traileros y Carretera 57", "Testimonios de terror en carreteras mexicanas de noche, neblina, casetas de cobro y caminos solitarios.", ["trailero", "traileros", "carretera", "57", "caseta", "peaje", "neblina"]),
    "3-am": ("Terror a las 3 de la Mañana", "Reglas de la madrugada, llamadas, susurros, golpes en la ventana y fenómenos entre las 2 y las 4 AM.", ["3 am", "3:00", "madrugada", "tres golpes", "armario", "cocina"]),
    "llorona": ("Leyenda Real de la Llorona y Aparecidos", "El error mortal con el llanto de la Llorona y relatos clásicos de apariciones en ríos y pueblos.", ["llorona", "llanto", "panteón", "panteon", "velorio"]),
    "nahuales": ("Relatos de Nahuales y Brujas en México", "Encuentros con nahuales en tejados, bolas de fuego en los cerros, lechuzas y chaneques.", ["nahual", "bruja", "bolas de fuego", "lechuza", "chaneque", "charro"]),
    "veladores": ("Relatos de Veladores y Guardias Nocturnos", "Turnos de noche en bodegas, panteones, fábricas, museos, hoteles y tiendas 24 horas.", ["velador", "guardia", "panteonero", "hotel", "funeraria", "tienda 24", "bodega"]),
    "espejos": ("Terror con Espejos, Sombras y Casas Viejas", "Por qué no dormir frente a un espejo, espejos del tianguis, sótanos y áticos cerrados.", ["espejo", "sombra", "sótano", "sotano", "ático", "atico", "muñeca"]),
}


def slugify(text: str) -> str:
    s = "".join(c for c in unicodedata.normalize("NFD", text.lower()) if unicodedata.category(c) != "Mn")
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return s[:72] or "relato"


def esc(s: str) -> str:
    return html.escape(str(s or ""), quote=True)


def safe_yt_thumb(url: str, vid: str, prefer_max: bool = False) -> str:
    default = f"https://i.ytimg.com/vi/{vid}/{'maxresdefault' if prefer_max else 'hqdefault'}.jpg"
    if not url:
        return default
    try:
        p = urllib.parse.urlparse(url)
        if p.scheme == "https" and p.netloc in {"i.ytimg.com", "i1.ytimg.com", "i2.ytimg.com", "i3.ytimg.com", "i4.ytimg.com"}:
            return url
    except Exception:
        pass
    return default


def parse_iso(dt_str: str) -> datetime.datetime:
    try:
        return datetime.datetime.fromisoformat(dt_str.replace("Z", "+00:00"))
    except Exception:
        return datetime.datetime.now(datetime.timezone.utc)


def fmt_fecha_es(dt_str: str) -> str:
    meses = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]
    dt = parse_iso(dt_str)
    return f"{dt.day:02d} {meses[dt.month - 1]} {dt.year}"


def inferir_categoria(titulo: str, desc: str) -> str:
    txt = f"{titulo} {desc}".lower()
    if any(k in txt for k in ["duende", "llorona", "charro", "bruja", "nahual", "chaneque", "lechuza", "maizal", "monte", "silbido", "cruce de caminos"]):
        return "folclore-mexico"
    if any(k in txt for k in ["morgue", "velador", "enfermera", "habitación 408", "habitacion 408", "panteonero", "hotel", "funeraria", "tienda 24", "bombero", "museo", "escuela", "fábrica", "fabrica", "panadero", "alberca", "paramédico", "911"]):
        return "turnos-nocturnos"
    if any(k in txt for k in ["carretera", "trailero", "taxista", "uber", "metro", "gps", "neblina", "puente", "túnel", "tunel", "tren", "camión", "camion", "caseta", "peaje", "repartidor", "elevador", "alumbrado", "radio apagado"]):
        return "carreteras"
    if any(k in txt for k in ["grabé", "audio", "cámara de mi bebé", "camara", "bocina", "alexa", "mensaje", "galería", "foto", "videollamada", "número privado", "propio número", "lavandería"]):
        return "terror-digital"
    if any(k in txt for k in ["sótano", "sotano", "ático", "atico", "cabaña", "cabana", "tianguis", "muñeca", "muneca", "velorio", "monedas", "panteón", "iglesia", "pozo", "reloj", "mudanza", "biblioteca", "abuela"]):
        return "casas-y-objetos"
    return "reglas-3am"


def fetch_youtube_rss() -> list:
    req = urllib.request.Request(YT_RSS_URL, headers={"User-Agent": "EcosDelMasAllaStaticSite/2.0"})
    with urllib.request.urlopen(req, timeout=20) as r:
        xml_text = r.read().decode("utf-8")
    root = ET.fromstring(xml_text)
    ns = {
        "a": "http://www.w3.org/2005/Atom",
        "yt": "http://www.youtube.com/xml/schemas/2015",
        "media": "http://search.yahoo.com/mrss/",
    }
    items = []
    for entry in root.findall("a:entry", ns):
        vid = (entry.findtext("yt:videoId", "", ns) or "").strip()
        if not VIDEO_ID_RE.fullmatch(vid):
            continue
        titulo = (entry.findtext("a:title", "", ns) or "").strip()
        pub = (entry.findtext("a:published", "", ns) or "").strip()
        mg = entry.find("media:group", ns)
        desc = ""
        thumb = f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg"
        if mg is not None:
            desc = (mg.findtext("media:description", "", ns) or "").strip()
            th_el = mg.find("media:thumbnail", ns)
            if th_el is not None and th_el.attrib.get("url"):
                thumb = safe_yt_thumb(th_el.attrib["url"], vid)
        items.append({
            "video_id": vid,
            "titulo": titulo,
            "descripcion": desc,
            "publicado": pub,
            "thumb": thumb,
        })
    return items


def sync_published(bib: dict) -> tuple[list, list]:
    existing = {}
    if PUB_FILE.is_file():
        for it in json.loads(PUB_FILE.read_text(encoding="utf-8")):
            if VIDEO_ID_RE.fullmatch(it.get("video_id", "")):
                existing[it["video_id"]] = it

    try:
        rss_items = fetch_youtube_rss()
    except Exception as e:
        print(f"WARN: No se pudo consultar RSS de YouTube ({e}); usando caché local.")
        rss_items = []

    nuevos_urls = []
    for it in rss_items:
        vid = it["video_id"]
        is_new = vid not in existing
        meta_bib = bib.get(vid) or {}
        cat = meta_bib.get("categoria") or inferir_categoria(it["titulo"], it["descripcion"])
        tipo = meta_bib.get("tipo") or ("largo" if ("7 " in it["titulo"] or "Relatos" in it["titulo"] or len(meta_bib.get("capitulos", [])) > 1) else "short")
        slug = existing.get(vid, {}).get("slug") or meta_bib.get("slug_web") or f"{slugify(it['titulo'])}-{vid[:5].lower()}"

        merged = {
            "video_id": vid,
            "slug": slug,
            "titulo": it["titulo"],
            "descripcion": it["descripcion"],
            "publicado": it["publicado"],
            "thumb": safe_yt_thumb("", vid, prefer_max=(tipo == "largo")),
            "thumb_fallback": safe_yt_thumb(it["thumb"], vid, prefer_max=False),
            "categoria": cat,
            "tipo": tipo,
            "duracion_str": meta_bib.get("duracion_str", ""),
            "texto_completo": meta_bib.get("texto_completo", ""),
            "capitulos": meta_bib.get("capitulos", []),
            "etiquetas": meta_bib.get("etiquetas", []),
        }
        existing[vid] = merged
        if is_new:
            nuevos_urls.append(f"{SITE_URL}/relato/{slug}/")

    lista = sorted(existing.values(), key=lambda x: x.get("publicado", ""), reverse=True)
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    PUB_FILE.write_text(json.dumps(lista, ensure_ascii=False, indent=2), encoding="utf-8")
    return lista, nuevos_urls


CSS_STYLES = """
:root {
  --bg: #05080f;
  --surface: #0c1220;
  --surface-2: #121b2e;
  --border: rgba(255,255,255,0.09);
  --text: #e6ecf5;
  --muted: #98a6bd;
  --accent: #e11d2e;
  --accent-soft: rgba(225,29,46,0.16);
}
* { box-sizing: border-box; margin: 0; padding: 0; }
body {
  background: radial-gradient(circle at 20% 0%, #10182b 0%, var(--bg) 52%);
  color: var(--text);
  font-family: 'Montserrat', system-ui, -apple-system, sans-serif;
  line-height: 1.72;
  min-height: 100vh;
}
a { color: inherit; text-decoration: none; }
.wrap { max-width: 1120px; margin: 0 auto; padding: 0 20px; }
header.top {
  position: sticky; top: 0; z-index: 40;
  background: rgba(5,8,15,0.94); backdrop-filter: blur(10px);
  border-bottom: 1px solid var(--border);
}
.top-inner { display: flex; align-items: center; justify-content: space-between; gap: 16px; padding: 14px 0; flex-wrap: wrap; }
.brand { display: flex; align-items: center; gap: 12px; }
.brand-dot { width: 10px; height: 10px; border-radius: 50%; background: var(--accent); box-shadow: 0 0 12px var(--accent); }
.brand-title { font-family: 'Oswald', sans-serif; letter-spacing: 0.16em; font-size: 1.2rem; font-weight: 700; text-transform: uppercase; }
.nav-links { display: flex; gap: 16px; align-items: center; font-size: 0.86rem; color: var(--muted); flex-wrap: wrap; }
.nav-links a:hover { color: #fff; }
.btn-yt {
  background: var(--accent); color: #fff !important; font-weight: 700;
  padding: 8px 16px; border-radius: 6px; font-size: 0.84rem; letter-spacing: 0.04em;
  display: inline-flex; align-items: center; gap: 6px; transition: opacity .2s;
}
.btn-yt:hover { opacity: 0.9; }
.hero { padding: 54px 0 36px; border-bottom: 1px solid var(--border); text-align: center; }
.kicker {
  display: inline-block; font-size: 0.78rem; font-weight: 700; letter-spacing: 0.18em;
  text-transform: uppercase; color: var(--accent); background: var(--accent-soft);
  padding: 5px 12px; border-radius: 4px; margin-bottom: 14px;
}
h1, h2, h3 { font-family: 'Oswald', sans-serif; line-height: 1.18; letter-spacing: 0.02em; }
.hero h1 { font-size: clamp(2rem, 4.4vw, 3.3rem); margin-bottom: 12px; text-transform: uppercase; }
.hero p { max-width: 700px; margin: 0 auto 24px; color: var(--muted); font-size: 1rem; }
.search-row { display: flex; gap: 10px; justify-content: center; flex-wrap: wrap; max-width: 640px; margin: 0 auto 22px; }
.search-input {
  flex: 1; min-width: 240px; background: var(--surface); border: 1px solid var(--border);
  color: #fff; padding: 12px 16px; border-radius: 8px; font-size: 0.95rem;
}
.search-input:focus { outline: none; border-color: var(--accent); }
.chips { display: flex; gap: 8px; justify-content: center; flex-wrap: wrap; }
.chip {
  background: var(--surface); border: 1px solid var(--border); color: var(--muted);
  padding: 7px 14px; border-radius: 999px; font-size: 0.82rem; font-weight: 600; cursor: pointer;
  transition: all .15s;
}
.chip:hover, .chip.active { background: var(--accent); border-color: var(--accent); color: #fff; }
.section-hd { display: flex; align-items: baseline; justify-content: space-between; margin: 38px 0 18px; border-left: 4px solid var(--accent); padding-left: 14px; }
.section-hd h2 { font-size: 1.55rem; text-transform: uppercase; }
.section-hd span { color: var(--muted); font-size: 0.85rem; }
.grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(305px, 1fr)); gap: 20px; }
.card {
  background: var(--surface); border: 1px solid var(--border); border-radius: 10px; overflow: hidden;
  display: flex; flex-direction: column; transition: transform .2s, border-color .2s;
}
.card:hover { transform: translateY(-3px); border-color: rgba(225,29,46,0.55); }
.card-thumb { position: relative; aspect-ratio: 16/9; background: #090d16; overflow: hidden; }
.card-thumb img { width: 100%; height: 100%; object-fit: cover; display: block; }
.badge-tipo {
  position: absolute; top: 10px; left: 10px; background: rgba(5,8,15,0.86);
  border: 1px solid var(--accent); color: #fff; font-size: 0.72rem; font-weight: 700;
  padding: 3px 8px; border-radius: 4px; text-transform: uppercase; letter-spacing: 0.08em;
}
.badge-dur {
  position: absolute; bottom: 10px; right: 10px; background: rgba(0,0,0,0.85);
  color: #fff; font-size: 0.74rem; font-weight: 700; padding: 2px 7px; border-radius: 4px;
}
.card-body { padding: 16px; display: flex; flex-direction: column; gap: 8px; flex: 1; }
.card-meta { font-size: 0.76rem; color: var(--accent); font-weight: 700; text-transform: uppercase; letter-spacing: 0.08em; display: flex; justify-content: space-between; }
.card-meta time { color: var(--muted); font-weight: 500; }
.card h3 { font-size: 1.18rem; color: #fff; }
.card p { font-size: 0.88rem; color: var(--muted); display: -webkit-box; -webkit-line-clamp: 3; -webkit-box-orient: vertical; overflow: hidden; }
.article-wrap { max-width: 820px; margin: 34px auto 60px; padding: 0 20px; }
.crumb { font-size: 0.82rem; color: var(--muted); margin-bottom: 14px; }
.crumb a:hover { color: #fff; }
.article-title { font-size: clamp(1.8rem, 3.6vw, 2.7rem); margin-bottom: 12px; text-transform: uppercase; }
.article-meta { display: flex; gap: 14px; flex-wrap: wrap; color: var(--muted); font-size: 0.86rem; margin-bottom: 22px; align-items: center; }
.video-box { position: relative; aspect-ratio: 16/9; border-radius: 10px; overflow: hidden; border: 1px solid var(--border); background: #000; margin-bottom: 24px; box-shadow: 0 20px 50px rgba(0,0,0,0.6); }
.video-box iframe { position: absolute; inset: 0; width: 100%; height: 100%; border: 0; }
.share-bar { display: flex; gap: 10px; flex-wrap: wrap; margin: 18px 0 28px; }
.share-btn { background: var(--surface-2); border: 1px solid var(--border); color: var(--text); padding: 8px 14px; border-radius: 6px; font-size: 0.82rem; font-weight: 600; cursor: pointer; }
.share-btn:hover { border-color: var(--accent); color: #fff; }
.toc-box, .faq-box { background: var(--surface); border: 1px solid var(--border); border-left: 4px solid var(--accent); border-radius: 8px; padding: 18px 20px; margin: 26px 0; }
.toc-box h3, .faq-box h3 { font-size: 1.1rem; margin-bottom: 12px; text-transform: uppercase; }
.toc-list { list-style: none; display: grid; gap: 6px; font-size: 0.92rem; }
.toc-list a { color: var(--text); display: flex; gap: 10px; }
.toc-list a:hover { color: var(--accent); }
.toc-ts { color: var(--accent); font-weight: 700; font-family: monospace; }
.faq-item { margin-bottom: 14px; }
.faq-item strong { display: block; color: #fff; margin-bottom: 4px; }
.faq-item p { color: var(--muted); font-size: 0.92rem; }
.prose { font-size: 1.02rem; color: #dbe3f0; }
.prose h2 { font-size: 1.55rem; color: #fff; margin: 34px 0 12px; padding-bottom: 6px; border-bottom: 1px solid var(--border); text-transform: uppercase; }
.prose p { margin-bottom: 16px; }
.tags { display: flex; gap: 8px; flex-wrap: wrap; margin-top: 24px; }
.tag { font-size: 0.78rem; color: var(--muted); background: var(--surface); border: 1px solid var(--border); padding: 5px 11px; border-radius: 999px; }
.tag:hover { border-color: var(--accent); color: #fff; }
footer { border-top: 1px solid var(--border); margin-top: 64px; padding: 34px 0; color: var(--muted); font-size: 0.84rem; }
.foot-inner { display: flex; justify-content: space-between; gap: 16px; flex-wrap: wrap; align-items: center; }
.foot-topics { display: flex; gap: 10px; flex-wrap: wrap; margin-top: 16px; padding-top: 16px; border-top: 1px solid var(--border); }
"""


def base_html(title: str, desc: str, canonical: str, body: str, og_image: str = "", json_ld: dict | None = None) -> str:
    ld_tag = f'<script type="application/ld+json">{json.dumps(json_ld, ensure_ascii=False)}</script>' if json_ld else ""
    og_img_tag = f'<meta property="og:image" content="{esc(og_image)}">\n  <meta name="twitter:image" content="{esc(og_image)}">' if og_image else ""
    temas_links = "".join(f'<a class="tag" href="{SITE_URL}/temas/{k}/">#{esc(k)}</a>' for k in TEMAS_SEO)
    return f"""<!DOCTYPE html>
<html lang="es-MX">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta http-equiv="Content-Security-Policy" content="{esc(CSP_POLICY)}">
  <meta name="referrer" content="strict-origin-when-cross-origin">
  <title>{esc(title)}</title>
  <meta name="description" content="{esc(desc[:160])}">
  <link rel="canonical" href="{esc(canonical)}">
  <link rel="alternate" type="application/rss+xml" title="{esc(SITE_NAME)} RSS" href="{SITE_URL}/feed.xml">
  <link rel="alternate" type="application/atom+xml" title="{esc(SITE_NAME)} Atom" href="{SITE_URL}/atom.xml">
  <meta property="og:type" content="article">
  <meta property="og:locale" content="es_MX">
  <meta property="og:site_name" content="{esc(SITE_NAME)}">
  <meta property="og:title" content="{esc(title)}">
  <meta property="og:description" content="{esc(desc[:200])}">
  <meta property="og:url" content="{esc(canonical)}">
  {og_img_tag}
  <meta name="twitter:card" content="summary_large_image">
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Montserrat:wght@400;600;700&family=Oswald:wght@600;700&display=swap" rel="stylesheet">
  <style>{CSS_STYLES}</style>
  {ld_tag}
</head>
<body>
  <header class="top">
    <div class="wrap top-inner">
      <a class="brand" href="{SITE_URL}/">
        <span class="brand-dot"></span>
        <span class="brand-title">Ecos del más allá</span>
      </a>
      <nav class="nav-links">
        <a href="{SITE_URL}/">Inicio</a>
        <a href="{SITE_URL}/categoria/turnos-nocturnos/">Turnos</a>
        <a href="{SITE_URL}/categoria/carreteras/">Carreteras</a>
        <a href="{SITE_URL}/categoria/folclore-mexico/">Folclore</a>
        <a href="{SITE_URL}/categoria/reglas-3am/">3 AM</a>
        <a href="{SITE_URL}/categoria/casas-y-objetos/">Casas</a>
        <a href="{SITE_URL}/categoria/terror-digital/">Digital</a>
        <a href="{SITE_URL}/feed.xml">RSS</a>
        <a class="btn-yt" href="{CHANNEL_URL}?sub_confirmation=1" target="_blank" rel="noopener noreferrer">Suscribirse</a>
      </nav>
    </div>
  </header>
  {body}
  <footer>
    <div class="wrap">
      <div class="foot-inner">
        <div><strong>{esc(SITE_NAME)}</strong> · Sitio estático oficial de relatos nocturnos de terror y leyendas de México.</div>
        <div>
          <a href="{CHANNEL_URL}" target="_blank" rel="noopener noreferrer">YouTube ({CHANNEL_HANDLE})</a> ·
          <a href="{SITE_URL}/feed.xml">RSS</a> ·
          <a href="{SITE_URL}/atom.xml">Atom</a> ·
          <a href="{SITE_URL}/sitemap.xml">Sitemap</a>
        </div>
      </div>
      <div class="foot-topics">{temas_links}</div>
    </div>
  </footer>
</body>
</html>
"""


def card_html(it: dict) -> str:
    cat_info = CATEGORIAS_META.get(it["categoria"], {"nombre": "Terror nocturno"})
    url = f"{SITE_URL}/relato/{it['slug']}/"
    tipo_lbl = "Compilación Larga" if it["tipo"] == "largo" else "Relato Corto"
    dur_badge = f'<span class="badge-dur">{esc(it["duracion_str"])}</span>' if it.get("duracion_str") else ""
    resumen = (it.get("descripcion") or "").splitlines()[0] if it.get("descripcion") else ""
    if not resumen and it.get("texto_completo"):
        resumen = it["texto_completo"][:180] + "..."
    return f"""
    <article class="card" data-cat="{esc(it['categoria'])}" data-search="{esc((it['titulo'] + ' ' + resumen).lower())}">
      <a href="{url}">
        <div class="card-thumb">
          <img src="{esc(it['thumb'])}" onerror="this.onerror=null;this.src='{esc(it['thumb_fallback'])}';" alt="{esc(it['titulo'])}" loading="lazy">
          <span class="badge-tipo">{tipo_lbl}</span>
          {dur_badge}
        </div>
        <div class="card-body">
          <div class="card-meta"><span>{esc(cat_info['nombre'])}</span><time datetime="{esc(it['publicado'])}">{fmt_fecha_es(it['publicado'])}</time></div>
          <h3>{esc(it['titulo'])}</h3>
          <p>{esc(resumen)}</p>
        </div>
      </a>
    </article>"""


def render_article_page(it: dict, all_items: list):
    cat_key = it["categoria"]
    cat_info = CATEGORIAS_META.get(cat_key, {"nombre": "Terror nocturno"})
    url = f"{SITE_URL}/relato/{it['slug']}/"
    yt_watch = f"https://www.youtube.com/watch?v={it['video_id']}"

    toc_html = ""
    if it.get("capitulos"):
        li = []
        for c in it["capitulos"]:
            sec = int(c.get("sec", 0))
            li.append(f'<li><a href="{yt_watch}&t={sec}s" target="_blank" rel="noopener noreferrer"><span class="toc-ts">{esc(c["ts"])}</span><span>{esc(c["titulo"])}</span></a></li>')
        toc_html = f'<div class="toc-box"><h3>Capítulos del episodio</h3><ul class="toc-list">{"".join(li)}</ul></div>'

    prose_blocks = []
    if it.get("texto_completo"):
        for block in it["texto_completo"].split("\n\n"):
            b = block.strip()
            if not b:
                continue
            if b.startswith("## "):
                prose_blocks.append(f"<h2>{esc(b[3:].strip())}</h2>")
            else:
                prose_blocks.append(f"<p>{esc(b)}</p>")
    elif it.get("descripcion"):
        for line in it["descripcion"].split("\n"):
            ln = line.strip()
            if ln and not ln.startswith("#"):
                prose_blocks.append(f"<p>{esc(ln)}</p>")

    tags_html = ""
    if it.get("etiquetas"):
        tags_html = '<div class="tags">' + "".join(f'<span class="tag">#{esc(t)}</span>' for t in it["etiquetas"][:12]) + "</div>"

    rel = [x for x in all_items if x["video_id"] != it["video_id"] and x["categoria"] == cat_key][:3]
    if len(rel) < 3:
        rel += [x for x in all_items if x["video_id"] != it["video_id"] and x not in rel][:3 - len(rel)]
    rel_html = f'<section class="wrap" style="margin-top:46px;"><div class="section-hd"><h2>Más relatos para escuchar esta noche</h2></div><div class="grid">{"".join(card_html(r) for r in rel)}</div></section>' if rel else ""

    q_url = urllib.parse.quote(url, safe="")
    q_txt = urllib.parse.quote(f"{it['titulo']} — Ecos del más allá", safe="")
    share_wa = urllib.parse.quote(f"{it['titulo']} — Ecos del más allá {url}", safe="")
    body = f"""
  <main class="article-wrap">
    <div class="crumb"><a href="{SITE_URL}/">Inicio</a> / <a href="{SITE_URL}/categoria/{cat_key}/">{esc(cat_info['nombre'])}</a></div>
    <h1 class="article-title">{esc(it['titulo'])}</h1>
    <div class="article-meta">
      <span class="kicker" style="margin:0;">{esc(cat_info['nombre'])}</span>
      <span>Publicado el {fmt_fecha_es(it['publicado'])}</span>
      <a href="{yt_watch}" target="_blank" rel="noopener noreferrer" style="color:var(--accent);font-weight:700;">Ver en YouTube →</a>
    </div>
    <div class="video-box">
      <iframe src="https://www.youtube-nocookie.com/embed/{esc(it['video_id'])}?rel=0" title="{esc(it['titulo'])}" allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture" allowfullscreen loading="lazy" referrerpolicy="strict-origin-when-cross-origin"></iframe>
    </div>
    <div class="share-bar">
      <a class="share-btn" href="https://api.whatsapp.com/send?text={share_wa}" target="_blank" rel="noopener noreferrer">WhatsApp</a>
      <a class="share-btn" href="https://www.facebook.com/sharer/sharer.php?u={q_url}" target="_blank" rel="noopener noreferrer">Facebook</a>
      <a class="share-btn" href="https://twitter.com/intent/tweet?text={q_txt}&url={q_url}" target="_blank" rel="noopener noreferrer">X / Twitter</a>
      <a class="share-btn" href="https://t.me/share/url?url={q_url}&text={q_txt}" target="_blank" rel="noopener noreferrer">Telegram</a>
      <a class="share-btn" href="https://www.reddit.com/submit?url={q_url}&title={q_txt}" target="_blank" rel="noopener noreferrer">Reddit</a>
      <button class="share-btn" type="button" onclick="navigator.clipboard&&navigator.clipboard.writeText(location.href);this.textContent='Enlace copiado';">Copiar enlace</button>
    </div>
    {toc_html}
    <div class="prose">{"".join(prose_blocks)}</div>
    {tags_html}
  </main>
  {rel_html}
"""
    desc_seo = (it.get("descripcion") or it.get("texto_completo") or SITE_TAGLINE).replace("\n", " ").strip()[:158]
    json_ld = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "BreadcrumbList",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "Inicio", "item": f"{SITE_URL}/"},
                    {"@type": "ListItem", "position": 2, "name": cat_info["nombre"], "item": f"{SITE_URL}/categoria/{cat_key}/"},
                    {"@type": "ListItem", "position": 3, "name": it["titulo"], "item": url},
                ],
            },
            {
                "@type": "Article",
                "headline": it["titulo"],
                "description": desc_seo,
                "datePublished": it["publicado"],
                "author": {"@type": "Organization", "name": SITE_NAME, "url": CHANNEL_URL},
                "publisher": {"@type": "Organization", "name": SITE_NAME},
                "image": it["thumb"],
                "mainEntityOfPage": url,
            },
            {
                "@type": "VideoObject",
                "name": it["titulo"],
                "description": desc_seo,
                "thumbnailUrl": [it["thumb"], it["thumb_fallback"]],
                "uploadDate": it["publicado"],
                "embedUrl": f"https://www.youtube-nocookie.com/embed/{it['video_id']}",
                "contentUrl": yt_watch,
            },
        ],
    }
    out_dir = DOCS_DIR / "relato" / it["slug"]
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "index.html").write_text(base_html(f"{it['titulo']} | {SITE_NAME}", desc_seo, url, body, it["thumb"], json_ld), encoding="utf-8")


def render_category_pages(items: list):
    for cat_key, meta in CATEGORIAS_META.items():
        subset = [x for x in items if x["categoria"] == cat_key]
        url = f"{SITE_URL}/categoria/{cat_key}/"
        cards = "".join(card_html(x) for x in subset) if subset else '<p style="color:var(--muted);">Los nuevos estrenos de esta categoría aparecen aquí automáticamente conforme se liberan en YouTube.</p>'
        faq_items = meta.get("faq", [])
        faq_html = ""
        faq_ld = []
        if faq_items:
            blocks = "".join(f'<div class="faq-item"><strong>{esc(q)}</strong><p>{esc(a)}</p></div>' for q, a in faq_items)
            faq_html = f'<section class="faq-box"><h3>Preguntas frecuentes · {esc(meta["nombre"])}</h3>{blocks}</section>'
            faq_ld = [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in faq_items]
        json_ld = {
            "@context": "https://schema.org",
            "@graph": [
                {"@type": "CollectionPage", "name": meta["titulo"], "description": meta["desc"], "url": url},
                *([{"@type": "FAQPage", "mainEntity": faq_ld}] if faq_ld else []),
            ],
        }
        body = f"""
  <section class="hero">
    <div class="wrap">
      <span class="kicker">Categoría oficial</span>
      <h1>{esc(meta['titulo'])}</h1>
      <p>{esc(meta['desc'])}</p>
      <a class="btn-yt" href="{CHANNEL_URL}?sub_confirmation=1" target="_blank" rel="noopener noreferrer">Escuchar más en YouTube</a>
    </div>
  </section>
  <main class="wrap">
    <div class="section-hd"><h2>{esc(meta['nombre'])}</h2><span>{len(subset)} publicaciones</span></div>
    <div class="grid">{cards}</div>
    {faq_html}
  </main>
"""
        out_dir = DOCS_DIR / "categoria" / cat_key
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "index.html").write_text(base_html(f"{meta['titulo']} | {SITE_NAME}", meta["desc"], url, body, json_ld=json_ld), encoding="utf-8")


def render_topic_pages(items: list):
    for t_slug, (titulo, desc, kws) in TEMAS_SEO.items():
        subset = [
            x for x in items
            if any(kw in f"{x['titulo']} {x.get('descripcion','')} {x.get('texto_completo','')}".lower() for kw in kws)
        ]
        url = f"{SITE_URL}/temas/{t_slug}/"
        cards = "".join(card_html(x) for x in subset) if subset else '<p style="color:var(--muted);">Pronto aparecerán aquí más relatos de este tema conforme se estrenen en YouTube.</p>'
        body = f"""
  <section class="hero">
    <div class="wrap">
      <span class="kicker">Colección temática</span>
      <h1>{esc(titulo)}</h1>
      <p>{esc(desc)}</p>
      <a class="btn-yt" href="{CHANNEL_URL}?sub_confirmation=1" target="_blank" rel="noopener noreferrer">Ver canal completo</a>
    </div>
  </section>
  <main class="wrap">
    <div class="section-hd"><h2>Relatos relacionados</h2><span>{len(subset)} publicaciones</span></div>
    <div class="grid">{cards}</div>
  </main>
"""
        out_dir = DOCS_DIR / "temas" / t_slug
        out_dir.mkdir(parents=True, exist_ok=True)
        (out_dir / "index.html").write_text(base_html(f"{titulo} | {SITE_NAME}", desc, url, body), encoding="utf-8")


def render_index(items: list):
    largos = [x for x in items if x["tipo"] == "largo"]
    cortos = [x for x in items if x["tipo"] != "largo"]
    chips = ['<button class="chip active" data-filter="all">Todos</button>'] + [
        f'<button class="chip" data-filter="{k}">{esc(v["nombre"])}</button>' for k, v in CATEGORIAS_META.items()
    ]
    sec_largos = ""
    if largos:
        sec_largos = f"""
    <div class="section-hd"><h2>Compilaciones y episodios largos</h2><span>{len(largos)} episodios</span></div>
    <div class="grid" id="grid-largos">{"".join(card_html(x) for x in largos)}</div>"""

    body = f"""
  <section class="hero">
    <div class="wrap">
      <span class="kicker">Archivo Oficial · Narración Nocturna</span>
      <h1>Relatos de Terror y Leyendas Reales de México</h1>
      <p>{esc(SITE_TAGLINE)} Cada estreno de nuestro canal de YouTube se publica aquí en automático con su crónica completa y capítulos.</p>
      <div class="search-row">
        <input id="q" class="search-input" type="search" placeholder="Buscar relatos (ej. morgue, duendes, carretera 57, 3 AM)...">
      </div>
      <div class="chips">{"".join(chips)}</div>
    </div>
  </section>
  <main class="wrap">
    {sec_largos}
    <div class="section-hd"><h2>Relatos cortos y estrenos recientes</h2><span>{len(cortos)} relatos</span></div>
    <div class="grid" id="grid-cortos">{"".join(card_html(x) for x in cortos)}</div>
  </main>
  <script>
    const q = document.getElementById('q');
    const chips = document.querySelectorAll('.chip');
    const cards = document.querySelectorAll('.card');
    let activeCat = 'all';
    function applyFilter() {{
      const term = (q.value || '').toLowerCase().trim();
      cards.forEach(c => {{
        const okCat = activeCat === 'all' || c.dataset.cat === activeCat;
        const okTxt = !term || (c.dataset.search || '').includes(term);
        c.style.display = (okCat && okTxt) ? '' : 'none';
      }});
    }}
    q.addEventListener('input', applyFilter);
    chips.forEach(ch => ch.addEventListener('click', () => {{
      chips.forEach(x => x.classList.remove('active'));
      ch.classList.add('active');
      activeCat = ch.dataset.filter;
      applyFilter();
    }}));
  </script>
"""
    thumb_home = items[0]["thumb"] if items else ""
    json_ld = {
        "@context": "https://schema.org",
        "@graph": [
            {"@type": "Organization", "name": SITE_NAME, "url": f"{SITE_URL}/", "sameAs": [CHANNEL_URL]},
            {"@type": "WebSite", "name": SITE_NAME, "url": f"{SITE_URL}/", "inLanguage": "es-MX"},
        ],
    }
    (DOCS_DIR / "index.html").write_text(base_html(f"{SITE_NAME} — Relatos de Terror y Leyendas de México", SITE_TAGLINE, f"{SITE_URL}/", body, thumb_home, json_ld), encoding="utf-8")


def write_feeds_and_sitemap(items: list):
    now_dt = datetime.datetime.now(datetime.timezone.utc)
    now_rfc = email.utils.format_datetime(now_dt)
    now_iso = now_dt.strftime("%Y-%m-%dT%H:%M:%SZ")

    # 1) RSS 2.0 + WebSub Hub (Google / Pinterest / Flipboard / Feedly / IFTTT / Make)
    rss_items = []
    atom_entries = []
    for it in items[:50]:
        url = f"{SITE_URL}/relato/{it['slug']}/"
        dt = parse_iso(it["publicado"])
        pub_rfc = email.utils.format_datetime(dt)
        pub_iso = dt.astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        resumen = (it.get("descripcion") or it.get("texto_completo") or "").strip()[:480]
        cat_name = CATEGORIAS_META.get(it["categoria"], {}).get("nombre", "Terror")
        rss_items.append(f"""    <item>
      <title>{esc(it['titulo'])}</title>
      <link>{esc(url)}</link>
      <guid isPermaLink="true">{esc(url)}</guid>
      <pubDate>{pub_rfc}</pubDate>
      <category>{esc(cat_name)}</category>
      <description>{esc(resumen)}</description>
      <enclosure url="{esc(it['thumb'])}" type="image/jpeg" />
    </item>""")
        atom_entries.append(f"""  <entry>
    <title>{esc(it['titulo'])}</title>
    <link href="{esc(url)}" rel="alternate" type="text/html"/>
    <id>{esc(url)}</id>
    <updated>{pub_iso}</updated>
    <summary>{esc(resumen)}</summary>
  </entry>""")

    rss_xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">
  <channel>
    <title>{esc(SITE_NAME)}</title>
    <link>{SITE_URL}/</link>
    <description>{esc(SITE_TAGLINE)}</description>
    <language>es-mx</language>
    <lastBuildDate>{now_rfc}</lastBuildDate>
    <atom:link href="{SITE_URL}/feed.xml" rel="self" type="application/rss+xml" />
    <atom:link href="{WEBSUB_HUB}" rel="hub" />
{chr(10).join(rss_items)}
  </channel>
</rss>
"""
    (DOCS_DIR / "feed.xml").write_text(rss_xml, encoding="utf-8")

    atom_xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom">
  <title>{esc(SITE_NAME)}</title>
  <subtitle>{esc(SITE_TAGLINE)}</subtitle>
  <link href="{SITE_URL}/atom.xml" rel="self"/>
  <link href="{SITE_URL}/"/>
  <link href="{WEBSUB_HUB}" rel="hub"/>
  <updated>{now_iso}</updated>
  <id>{SITE_URL}/</id>
{chr(10).join(atom_entries)}
</feed>
"""
    (DOCS_DIR / "atom.xml").write_text(atom_xml, encoding="utf-8")

    today = datetime.date.today().isoformat()
    urls = [f"  <url><loc>{SITE_URL}/</loc><lastmod>{today}</lastmod><priority>1.0</priority></url>"]
    for k in CATEGORIAS_META:
        urls.append(f"  <url><loc>{SITE_URL}/categoria/{k}/</loc><lastmod>{today}</lastmod><priority>0.85</priority></url>")
    for k in TEMAS_SEO:
        urls.append(f"  <url><loc>{SITE_URL}/temas/{k}/</loc><lastmod>{today}</lastmod><priority>0.80</priority></url>")
    for it in items:
        d = it["publicado"][:10] if it.get("publicado") else today
        prio = "0.9" if it["tipo"] == "largo" else "0.7"
        urls.append(f"  <url><loc>{SITE_URL}/relato/{it['slug']}/</loc><lastmod>{d}</lastmod><priority>{prio}</priority></url>")

    sm_xml = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "\n".join(urls) + "\n</urlset>\n"
    (DOCS_DIR / "sitemap.xml").write_text(sm_xml, encoding="utf-8")

    (DOCS_DIR / "robots.txt").write_text(f"User-agent: *\nAllow: /\nSitemap: {SITE_URL}/sitemap.xml\n", encoding="utf-8")
    (DOCS_DIR / f"{INDEXNOW_KEY}.txt").write_text(INDEXNOW_KEY, encoding="utf-8")
    (DOCS_DIR / ".nojekyll").write_text("", encoding="utf-8")


def ping_indexnow(urls: list):
    if not urls or not os.environ.get("PING_INDEXNOW"):
        return
    try:
        host = SITE_URL.replace("https://", "").replace("http://", "").split("/")[0]
        payload = json.dumps({
            "host": host,
            "key": INDEXNOW_KEY,
            "keyLocation": f"{SITE_URL}/{INDEXNOW_KEY}.txt",
            "urlList": urls[:50],
        }).encode("utf-8")
        req = urllib.request.Request(
            "https://api.indexnow.org/indexnow",
            data=payload,
            headers={"Content-Type": "application/json; charset=utf-8"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=15) as r:
            print(f"IndexNow ping OK ({r.status}) para {len(urls)} URLs")
    except Exception as e:
        print(f"WARN IndexNow: {e}")


def ping_websub():
    if not os.environ.get("PING_WEBSUB"):
        return
    for feed_url in (f"{SITE_URL}/feed.xml", f"{SITE_URL}/atom.xml"):
        try:
            data = urllib.parse.urlencode({"hub.mode": "publish", "hub.url": feed_url}).encode("utf-8")
            req = urllib.request.Request(WEBSUB_HUB, data=data, method="POST")
            with urllib.request.urlopen(req, timeout=15) as r:
                print(f"WebSub ping OK ({r.status}) -> {feed_url}")
        except Exception as e:
            print(f"WARN WebSub ({feed_url}): {e}")


def main():
    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    bib = json.loads(BIB_FILE.read_text(encoding="utf-8")) if BIB_FILE.is_file() else {}
    items, nuevos_urls = sync_published(bib)
    render_index(items)
    render_category_pages(items)
    render_topic_pages(items)
    for it in items:
        render_article_page(it, items)
    write_feeds_and_sitemap(items)
    ping_urls = nuevos_urls if nuevos_urls else ([f"{SITE_URL}/", f"{SITE_URL}/sitemap.xml"] if os.environ.get("FORCE_PING_ALL") else [])
    ping_indexnow(ping_urls)
    if nuevos_urls or os.environ.get("FORCE_PING_ALL"):
        ping_websub()
    print(f"SITIO_OK: {len(items)} publicaciones + 6 categorías + {len(TEMAS_SEO)} temas SEO ({len(nuevos_urls)} nuevas) -> {DOCS_DIR}")


if __name__ == "__main__":
    main()
