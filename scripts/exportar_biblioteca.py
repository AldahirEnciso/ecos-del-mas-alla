"""Exporta los guiones literarios completos de los 91 Shorts y los Videos Largos de Ecos del más allá
hacia data/biblioteca_relatos.json indexados por video_id de YouTube.

Se ejecuta localmente cada vez que se programan lotes nuevos; luego el sitio y GitHub Actions
publican automáticamente cada artículo completo en cuanto YouTube libera el video al público.
"""
import json
import pathlib
import re
import unicodedata

WEB_ROOT = pathlib.Path(__file__).resolve().parent.parent
BIB_FILE = WEB_ROOT / "data" / "biblioteca_relatos.json"

ECOS_BASE = pathlib.Path(r"E:\YouTube\ECOS DEL MAS ALLA")
SHORTS_SUBIDOS = ECOS_BASE / "FINAL" / "SUBIDOS"
SHORTS_GUIONES = ECOS_BASE / "SHORTS" / "GUIONES"
LARGOS_FINAL = ECOS_BASE / "VIDEOS LARGOS" / "FINAL"
LARGOS_SUBIDOS = LARGOS_FINAL / "SUBIDOS"
LARGOS_MAT = ECOS_BASE / "VIDEOS LARGOS" / "MATERIALES"
LARGOS_SPECS = LARGOS_MAT / "_motor" / "specs"

CAT_POR_LARGO = {
    "01_turnos_nocturnos_vol1": "turnos-nocturnos",
    "02_carreteras_y_caminos_vol1": "carreteras",
    "03_folclore_mexicano_vol1": "folclore-mexico",
    "04_reglas_de_las_3am_vol1": "reglas-3am",
    "05_casas_y_objetos_malditos_vol1": "casas-y-objetos",
    "06_terror_digital_y_grabaciones_vol1": "terror-digital",
    "07_hospitales_y_clinicas_vol1": "turnos-nocturnos",
    "08_hoteles_y_cuartos_prohibidos_vol1": "casas-y-objetos",
    "09_bosques_y_campamentos_vol1": "folclore-mexico",
    "10_metro_y_transporte_nocturno_vol1": "carreteras",
    "11_llamadas_y_frecuencias_vol1": "terror-digital",
    "12_3_grabaciones_reales_sin_explicacion": "terror-digital",
}

CAT_SHORTS = {}
for cat, nums in {
    "turnos-nocturnos": [5, 7, 12, 23, 28, 30, 35, 42, 44, 47, 53, 59, 64, 66, 78, 84, 86, 93, 106, 111, 119],
    "carreteras": [6, 11, 17, 19, 21, 31, 36, 38, 39, 50, 57, 62, 68, 74, 76, 80, 87, 95, 100, 105, 110, 115, 120],
    "folclore-mexico": [8, 9, 10, 13, 18, 20, 27, 29, 34, 41, 45, 48, 52, 69, 72, 75, 94, 97, 99, 103, 107, 112, 117],
    "reglas-3am": [1, 2, 3, 4, 15, 26, 43, 46, 56, 60, 61, 65, 77, 82, 89, 92, 96, 98, 104, 108, 113, 116],
    "casas-y-objetos": [24, 40, 49, 54, 55, 58, 63, 71, 73, 79, 81, 83, 85, 88, 91, 102, 114, 121],
    "terror-digital": [14, 16, 22, 25, 32, 33, 37, 51, 67, 70, 90, 101, 109, 118],
}.items():
    for n in nums:
        CAT_SHORTS[n] = cat


def slugify(text: str) -> str:
    s = "".join(c for c in unicodedata.normalize("NFD", text.lower()) if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")[:72] or "relato"


def fmt_ts(sec: float) -> str:
    m, s = divmod(max(0, int(round(sec))), 60)
    return f"{m:02d}:{s:02d}"


def extract_short_body(md_path: pathlib.Path) -> str:
    if not md_path.is_file():
        return ""
    txt = md_path.read_text(encoding="utf-8", errors="replace")
    txt = txt.split("## Escenas")[0]
    m = re.search(r"## (?:Texto completo|Locución|Guion de narración)[^\n]*\n+([\s\S]+)", txt)
    body = m.group(1).strip() if m else ""
    paras = [p.strip() for p in re.split(r"\n\s*\n", body) if p.strip()]
    return "\n\n".join(paras)


def main():
    bib = json.loads(BIB_FILE.read_text(encoding="utf-8")) if BIB_FILE.is_file() else {}
    n_shorts, n_largos = 0, 0

    # 1) Exportar los 91 Shorts archivados (ya contienen "id" de YouTube)
    if SHORTS_SUBIDOS.is_dir():
        for jp in sorted(SHORTS_SUBIDOS.glob("*.json")):
            meta = json.loads(jp.read_text(encoding="utf-8"))
            vid = meta.get("id")
            if not vid:
                continue
            stem = jp.stem
            num = int(stem.split("_")[0]) if stem.split("_")[0].isdigit() else 0
            texto = extract_short_body(SHORTS_GUIONES / f"{stem}.md")
            bib[vid] = {
                "tipo": "short",
                "slug_web": slugify(meta.get("titulo", stem)),
                "categoria": CAT_SHORTS.get(num, "reglas-3am"),
                "duracion_str": "0:55",
                "texto_completo": texto,
                "capitulos": [],
                "etiquetas": meta.get("etiquetas", []),
            }
            n_shorts += 1

    # 2) Exportar Videos Largos (busca tanto en FINAL como en FINAL\SUBIDOS)
    for folder in (LARGOS_FINAL, LARGOS_SUBIDOS):
        if not folder.is_dir():
            continue
        for jp in sorted(folder.glob("*.json")):
            meta = json.loads(jp.read_text(encoding="utf-8"))
            vid = meta.get("id")
            if not vid:
                continue
            slug = jp.stem
            spec_p = LARGOS_SPECS / f"{slug}.json"
            tl_p = LARGOS_MAT / slug / "audio" / "timeline.json"
            if not spec_p.is_file():
                continue
            spec = json.loads(spec_p.read_text(encoding="utf-8"))
            tl = json.loads(tl_p.read_text(encoding="utf-8")) if tl_p.is_file() else {}

            bloques = [spec.get("intro_texto", "").strip()]
            for ci, ch in enumerate(spec.get("capitulos", []), 1):
                bloques.append(f"## {ci}. {ch['titulo']}")
                bloques.append(ch["texto"].strip())
            if spec.get("outro_texto"):
                bloques.append("## Reflexión final")
                bloques.append(spec["outro_texto"].strip())

            bib[vid] = {
                "tipo": "largo",
                "slug_web": slugify(meta.get("titulo", slug)),
                "categoria": CAT_POR_LARGO.get(slug, "turnos-nocturnos"),
                "duracion_str": fmt_ts(tl.get("total_dur", 1140)),
                "texto_completo": "\n\n".join(b for b in bloques if b),
                "capitulos": tl.get("chapters", []),
                "etiquetas": meta.get("etiquetas", []),
            }
            n_largos += 1

    BIB_FILE.parent.mkdir(parents=True, exist_ok=True)
    BIB_FILE.write_text(json.dumps(bib, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"BIBLIOTECA_OK: {n_shorts} shorts + {n_largos} videos largos -> {len(bib)} entradas totales en {BIB_FILE}")


if __name__ == "__main__":
    main()
