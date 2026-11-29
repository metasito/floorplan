#!/usr/bin/env python3
"""Build the scheme comparison page: the same rooms in four schemes, chosen room by room.

Usage: python make_schemes_site.py        (needs Pillow; run from anywhere)

Reads the finished renders of the warm scheme (out_warm/*.jpg) and of the alternative schemes
(out_schemes/<scheme>/*.jpg, from render_schemes.sh), and writes out_schemes/site/index.html with
img/<scheme>/ and pano/<scheme>/ beside it. Views not rendered yet show as "in rendering", so the
page can be rebuilt while the renders run. What each room lists (floor, colours, furniture) is read
from the schemes' layouts, so the text always matches the pictures.

The page body has no <html>/<head> wrapper: it can be published as an Artifact, which adds one.
"""
import html
import json
import math
import re
from pathlib import Path

from PIL import Image

import schemes as S
from catalog import DEFAULT_CONFIG

HERE = Path(__file__).resolve().parent
OUT = HERE / "out_schemes"
SITE = OUT / "site"

SCHEMES = [   # key, layout, source folder, short description
    ("warm", DEFAULT_CONFIG, HERE / "out_warm",
     "Lo schema originale: rovere chiaro, pareti color calce calda, cucina salvia, rattan e lino."),
    ("nordic", S.nordic(), OUT / "nordic",
     "Rovere a spina di pesce, pareti bianche, corridoio blu-grigio, cucina blu polvere con mensole a giorno."),
    ("terracotta", S.terracotta(), OUT / "terracotta",
     "Rovere naturale e noce, corridoio e cucina color terracotta, isola con sgabelli, tavolo verso il mare."),
    ("graphite", S.graphite(), OUT / "graphite",
     "Graniglia chiara, corridoio grafite, cucina scura senza maniglie con isola da 2 m, tavolo rotondo."),
]
NAMES = {"warm": "Caldo mediterraneo", "nordic": "Nordico chiaro", "terracotta": "Terracotta e noce",
         "graphite": "Calce e grafite"}
# the bathrooms of every scheme again with large-format porcelain walls (render_schemes.sh *_large)
LARGE = [(f"{k}_large", S.LARGE[f"{k}_large"](), OUT / f"{k}_large", "") for k, _, _, _ in SCHEMES]
LARGE_BY = {k: cfg for k, cfg, _, _ in LARGE}
NAMES.update({f"{k}_large": NAMES[k] for k, _, _, _ in SCHEMES})
TILE_SETS = [("small", "Mosaico 10×10", ""), ("large", "Gres 60×120", "_large")]
FORMAT = {"zellige 10x10": "mosaico 10×10 lucido", "porcelain 60x120": "gres 60×120 rettificato",
          "porcelain 30x60": "gres 30×60 rettificato", "porcelain 60x60": "gres 60×60 rettificato"}

ROOMS = [   # key, title, views, panorama
    ("living", "Soggiorno", ["living_day", "living_dusk"], "pano_living"),
    ("kitchen", "Cucina e pranzo", ["kitchen_day"], "pano_dining"),
    ("hall", "Ingresso e corridoio", ["hall"], "pano_hall"),
    ("bed1", "Camera padronale", ["bedroom1"], "pano_bedroom1"),
    ("bed2", "Seconda camera", ["bedroom2"], "pano_bedroom2"),
    ("baths", "Bagni", ["bath1", "bath2"], "pano_bath1"),
    ("balconies", "Balconi", ["balcony_a", "balcony_b"], "pano_balcony"),
]
CAPTIONS = {
    "living_day": "Soggiorno verso il mare, mattina", "living_dusk": "Soggiorno al tramonto",
    "kitchen_day": "Cucina e pranzo", "hall": "Dalla porta d'ingresso: il corridoio corre fino al mare",
    "bedroom1": "Camera padronale", "bedroom2": "Seconda camera e balcone B", "bath1": "Bagno in camera",
    "bath2": "Secondo bagno", "balcony_a": "Balcone A, sera", "balcony_b": "Balcone B",
    "cutaway": "Tutto l'appartamento, tagliato a 1,5 m", "topplan": "Pianta 3D",
}
PANOS = [("pano_living", "Soggiorno"), ("pano_dining", "Cucina e pranzo"), ("pano_hall", "Ingresso"),
         ("pano_bedroom1", "Camera padronale"), ("pano_bath1", "Bagno in camera"),
         ("pano_bedroom2", "Seconda camera"), ("pano_bath2", "Secondo bagno"), ("pano_balcony", "Balcone, sera")]

# tour hotspots, as make_tour.py: pano id: (camera x, y), initial yaw, [(target, label, (x, y, z))]
EYE = 150
SPOTS = {
    "pano_living": ((372, 250), -25, [("pano_balcony", "Balcone", (294, -10, 110)),
                                       ("pano_dining", "Cucina e pranzo", (205, 440, 95)),
                                       ("pano_hall", "Ingresso", (250, 820, 115))]),
    "pano_dining": ((205, 440), 25, [("pano_living", "Soggiorno", (372, 250, 95)),
                                      ("pano_balcony", "Balcone", (250, -10, 110)),
                                      ("pano_hall", "Ingresso", (250, 800, 115)),
                                      ("pano_bedroom1", "Camera padronale", (317, 645, 110))]),
    "pano_hall": ((250, 1215), 0, [("pano_dining", "Cucina e pranzo", (250, 700, 115)),
                                    ("pano_bedroom2", "Seconda camera", (317, 1235, 110)),
                                    ("pano_bath2", "Secondo bagno", (183, 923, 110))]),
    "pano_bedroom1": ((520, 660), 0, [("pano_dining", "Zona giorno", (317, 645, 110)),
                                       ("pano_bath1", "Bagno in camera", (378, 784, 110))]),
    "pano_bath1": ((468, 875), 95, [("pano_bedroom1", "Camera padronale", (378, 784, 110))]),
    "pano_bedroom2": ((460, 1185), 90, [("pano_hall", "Ingresso", (317, 1235, 110))]),
    "pano_bath2": ((95, 960), -178, [("pano_hall", "Ingresso", (183, 923, 110))]),
    "pano_balcony": ((390, -86), 40, [("pano_living", "Soggiorno", (294, 0, 110))]),
}
OLD_DINING = (205, 440, 95)

FLOOR = {"light oak": "Rovere chiaro", "natural oak": "Rovere naturale", "oak herringbone": "Rovere a spina di pesce",
         "light terrazzo": "Graniglia chiara", "polished concrete": "Cemento lucido"}
WOOD = {"light oak": "rovere chiaro", "natural oak": "rovere naturale", "smoked oak": "rovere fumé",
        "walnut": "noce", "white": "laccato bianco", "black": "laccato nero"}
WOOD_HEX = {"light oak": "#c9a57d", "natural oak": "#b08356", "smoked oak": "#6f5440", "walnut": "#5b3d2b",
            "white": "#ece7de", "black": "#262422"}
FLOOR_HEX = {"light oak": "#d2b48f", "natural oak": "#b08356", "oak herringbone": "#b98c5f",
             "light terrazzo": "#ddd6cb", "polished concrete": "#b9b6b0"}
WORKTOP = {"oak": "rovere", "white quartz": "quarzo bianco", "terrazzo": "graniglia", "concrete": "cemento"}
UPPERS = {"cupboards and shelves": "pensili e mensole", "cupboards": "pensili fino al soffitto",
          "open shelves": "mensole a giorno", "none": "nessun pensile, cappa in acciaio"}
HANDLES = {"brass knobs": "pomelli in ottone", "black bars": "maniglie nere a barra", "oak knobs": "pomelli in rovere",
           "handleless": "senza maniglie"}
METAL = {"brushed brass": "ottone spazzolato", "matt black": "nero opaco", "chrome": "cromo",
         "brushed steel": "acciaio spazzolato"}
BATH_FLOOR = {"terrazzo": "graniglia", "stone": "pietra", "light tile": "piastrella chiara"}
BALCONY = {"terracotta": "cotto", "grey stone": "pietra grigia", "wood decking": "decking in legno"}
RUG = {"jute": "juta", "berber": "berbero a rombi", "stripes": "a righe", "plain wool": "lana tinta unita"}
PENDANT = {"rattan dome": "cupola in rattan", "rattan dome large": "cupola grande in rattan",
           "rattan globe": "sfera in rattan", "paper globe": "sfera di carta", "white opal": "sfera in vetro opale"}
CHAIR = {"oak spindle": "a stecche", "upholstered": "imbottite", "painted white": "in legno laccato bianco"}
TABLE = {"rectangle 180x85": "rettangolare 180×85", "rectangle 160x80": "rettangolare 160×80",
         "round 120": "rotondo Ø120", "round 100": "rotondo Ø100"}
COFFEE = {"oval 104": "ovale", "round 90": "rotondo", "rectangle 110": "rettangolare"}
BED = {"double 180": "matrimoniale 180", "double 160": "matrimoniale 160", "single 90": "singolo 90"}
ISLAND = {"120x65": "120×65", "160x90 with seating": "160×90 con sgabelli", "200x95 with seating": "200×95 con sgabelli"}


def esc(s):
    return html.escape(str(s), quote=True)


# ------------------------------------------------------------------ images
def export(src, dst, size, quality=86):
    """Resize src into dst unless dst is already newer."""
    if not src.exists():
        return False
    if dst.exists() and dst.stat().st_mtime >= src.stat().st_mtime:
        return True
    dst.parent.mkdir(parents=True, exist_ok=True)
    im = Image.open(src)
    im.thumbnail((size, size))
    im.save(dst, quality=quality, optimize=True, progressive=True)
    return True


stills, panos = {}, {}       # (scheme, view): (thumb, full) / (scheme, pano): path
for key, _, src, _ in SCHEMES + LARGE:
    for nm in CAPTIONS:
        full = SITE / "img" / key / f"{nm}.jpg"
        if export(src / f"{nm}.jpg", full, 2400):
            export(full, SITE / "img" / key / f"{nm}_s.jpg", 1100, 82)
            stills[key, nm] = (f"img/{key}/{nm}_s.jpg", f"img/{key}/{nm}.jpg")
    for nm, _ in PANOS:
        if export(src / f"{nm}.jpg", SITE / "pano" / key / f"{nm}.jpg", 4096):
            panos[key, nm] = f"pano/{key}/{nm}.jpg"


# ------------------------------------------------------------------ tour
def yaw_pitch(cam, target):
    dx, dy = target[0] - cam[0], target[1] - cam[1]
    return (round(math.degrees(math.atan2(dx, -dy)), 1),
            round(math.degrees(math.atan2(target[2] - EYE, math.hypot(dx, dy))), 1))


def tour(key, cfg):
    moved = {nm: tuple(v) for nm, v in cfg.get("cams", {}).items() if nm.startswith("pano_") and isinstance(v, list)}
    scenes = {}
    for nm, label in PANOS:
        if (key, nm) not in panos:
            continue
        cam, yaw0, links = SPOTS[nm]
        if nm in moved:                        # the panorama moved: face back toward the kitchen
            cam = moved[nm]
            yaw0 = yaw_pitch(cam, (100, 470, EYE))[0]
        hs = []
        for target, text, pt in links:
            if (key, target) not in panos:
                continue
            if pt == OLD_DINING and target in moved:
                pt = (*moved[target], 95)
            y, p = yaw_pitch(cam, pt)
            hs.append({"pitch": p, "yaw": y, "type": "scene", "text": text, "sceneId": target})
        scenes[nm] = {"title": label, "panorama": panos[key, nm], "yaw": yaw0, "pitch": -4, "hfov": 105,
                      "hotSpots": hs}
    return scenes


TOURS = {key: tour(key, cfg) for key, cfg, _, _ in SCHEMES + LARGE}


# ------------------------------------------------------------------ what each room has, from the layouts
def chip(hexc):
    return f'<span class="dot" style="background:{esc(hexc)}"></span>'


def its(cfg, **match):
    return [it for it in cfg["items"] if all(it.get(k) == v for k, v in match.items())]


def slot(it, name, default):
    return (it.get("slots") or {}).get(name, default)


def wood(it, name="wood"):
    w = slot(it, name, "light oak")
    return chip(WOOD_HEX.get(w, "#c9a57d")) + esc(WOOD.get(w, w))


def specs(cfg, room, large=None):
    f = cfg["finishes"]
    acc = f["accents"]
    rows = []

    def row(label, value):
        rows.append(f"<div><dt>{esc(label)}</dt><dd>{value}</dd></div>")

    if room in ("living", "kitchen", "hall", "bed1", "bed2"):
        row("Pavimento", chip(FLOOR_HEX[f["floor"]]) + esc(FLOOR[f["floor"]]))
    if room == "living":
        row("Pareti", chip(f["walls"]["living"]) + esc(f["walls"]["living"].upper()))
        if acc["living_tv"]["on"]:
            row("Parete TV", chip(acc["living_tv"]["color"]) + esc(acc["living_tv"]["color"].upper()))
        sofa = its(cfg, kind="sofa")[0]
        row("Divani", chip(slot(sofa, "fabric", "#ddd3c2")) + "lino, gambe " + wood(sofa, "legs"))
        cush = [slot(it, "fabric", "#a85f3d") for it in its(cfg, kind="cushion", room="living")]
        row("Cuscini", "".join(chip(c) for c in dict.fromkeys(cush)))
        ct = its(cfg, kind="coffee_table")[0]
        row("Tavolino", esc(COFFEE.get(ct["variant"], ct["variant"])) + ", " + wood(ct))
        rug = its(cfg, kind="rug", room="living")[0]
        row("Tappeto", (chip(slot(rug, "fabric", "#efeae1")) if rug["variant"] == "plain wool" else "")
            + esc(RUG[rug["variant"]]))
    elif room == "kitchen":
        k = f["kitchen"]
        row("Frontali", chip(k["fronts"]) + esc(k["fronts"].upper()))
        row("Piano", esc(WORKTOP[k["worktop"]]))
        row("Pensili", esc(UPPERS[k["uppers"]]))
        row("Maniglie", esc(HANDLES[k["handles"]]))
        row("Rivestimento", chip(k["splash"]) + "piastrelle effetto zellige")
        isl = its(cfg, kind="kitchen_island")
        if isl:
            row("Isola", esc(ISLAND[isl[0]["variant"]]) + ", retro in " + wood(isl[0], "panel"))
            st = its(cfg, kind="bar_stool")
            if st:
                row("Sgabelli", f"{len(st)} × " + ("imbottiti, " if st[0]["variant"] == "upholstered" else "")
                    + wood(st[0]))
        else:
            row("Isola", "nessuna")
        t = its(cfg, kind="dining_table", room="living")[0]
        ch = its(cfg, kind="dining_chair", room="living")
        row("Tavolo", esc(TABLE[t["variant"]]) + ", " + wood(t))
        row("Sedie", f"{len(ch)} × " + esc(CHAIR[ch[0]["variant"]])
            + (", " + wood(ch[0]) if ch[0]["variant"] == "oak spindle" else ""))
        pend = its(cfg, kind="pendant", room="living")
        row("Lampade a sospensione", f"{len(pend)} × " + esc(PENDANT[pend[0]["variant"]]))
    elif room == "hall":
        row("Pareti", chip(f["walls"]["hall"]) + esc(f["walls"]["hall"].upper()))
        wr = its(cfg, kind="wardrobe", room="hall")[0]
        row("Armadi", chip(slot(wr, "fronts", "#ebe5da")) + "ante, maniglie " + wood(wr, "pulls"))
        b = its(cfg, kind="hall_bench")[0]
        row("Panca", wood(b) + ", cuscino " + chip(slot(b, "cushion", "#a85f3d")))
        rug = its(cfg, kind="rug", room="hall")[0]
        row("Passatoia", esc(RUG[rug["variant"]]))
        row("Porte", chip(f["doors"]) + "maniglie " + esc(METAL[f["door_handles"]]))
    elif room == "bed1":
        row("Pareti", chip(f["walls"]["bed1"]) + esc(f["walls"]["bed1"].upper()))
        if acc["bed1_head"]["on"]:
            row("Parete letto", chip(acc["bed1_head"]["color"]) + esc(acc["bed1_head"]["color"].upper()))
        bed = its(cfg, kind="bed", room="bed1")[0]
        row("Letto", esc(BED[bed["variant"]]) + ", testiera " + chip(slot(bed, "headboard", "#d9ccb6")))
        row("Biancheria", "".join(chip(slot(bed, s, d)) for s, d in
                                  (("duvet", "#efeae1"), ("throw", "#c27850"), ("pillows", "#a85f3d"))))
        row("Comodini e cassettiera", wood(its(cfg, kind="nightstand", room="bed1")[0]))
        wr = its(cfg, kind="wardrobe", room="bed1")[0]
        row("Armadio", chip(slot(wr, "fronts", "#ebe5da")) + "ante")
        p = its(cfg, kind="pendant", room="bed1")[0]
        row("Lampada", esc(PENDANT[p["variant"]]))
    elif room == "bed2":
        if acc["bed2_band"]["on"]:
            row("Fascia a parete", chip(acc["bed2_band"]["color"]) + esc(acc["bed2_band"]["color"].upper()))
        bed = its(cfg, kind="bed", room="bed2")[0]
        row("Letto", esc(BED[bed["variant"]]) + ", testiera " + chip(slot(bed, "headboard", "#d9ccb6")))
        row("Biancheria", "".join(chip(slot(bed, s, d)) for s, d in
                                  (("duvet", "#efeae1"), ("throw", "#c27850"), ("pillows", "#a85f3d"))))
        row("Scrivania", wood(its(cfg, kind="desk")[0]))
        wr = its(cfg, kind="wardrobe", room="bed2")[0]
        row("Armadio", chip(slot(wr, "fronts", "#ebe5da")) + "ante")
    elif room == "baths":
        for b, label in (("bath1", "Bagno in camera"), ("bath2", "Secondo bagno")):
            row(label, chip(f[b]["tiles"]) + "piastrelle, pavimento " + esc(BATH_FLOOR[f[b]["floor"]]))
        if large:
            row("Formato", "".join(
                f'<span data-tiles="{t}"{"" if t == "small" else " hidden"}>'
                f'{esc(FORMAT[c["finishes"]["bath1"].get("format", "zellige 10x10")])}</span>'
                for t, c in (("small", cfg), ("large", large))))
        row("Rubinetteria", esc(METAL[f["bath1"]["fittings"]]))
        row("Mobili lavabo", wood(its(cfg, kind="vanity")[0]))
    elif room == "balconies":
        row("Pavimento", esc(BALCONY[f["balconies"]]))
        cush = [slot(it, "fabric", "#a85f3d") for it in its(cfg, kind="cushion", room="bal_a")]
        ob = its(cfg, kind="outdoor_bench")[0]
        row("Cuscini", "".join(chip(c) for c in dict.fromkeys(cush + [slot(ob, "cushion", "#d9ccb6")])))
        row("Panca", wood(ob))
    return f'<dl class="specs">{"".join(rows)}</dl>'


def swatches(cfg):
    f = cfg["finishes"]
    cols = [FLOOR_HEX[f["floor"]], f["walls"]["living"], f["walls"]["hall"], f["kitchen"]["fronts"],
            f["accents"]["bed1_head"]["color"]]
    return '<span class="swatches" aria-hidden="true">' + "".join(chip(c) for c in cols) + "</span>"


# ------------------------------------------------------------------ page parts
def shot(key, nm, cls=""):
    cap = esc(CAPTIONS[nm])
    if (key, nm) not in stills:
        return (f'<figure class="shot pending {cls}" data-scheme="{key}"><div class="wait">'
                f'<span>In rendering</span><small>{esc(NAMES[key])}</small></div>'
                f'<figcaption>{cap}</figcaption></figure>')
    s, b = stills[key, nm]
    return (f'<figure class="shot {cls}" data-scheme="{key}"><button class="zoom" type="button" data-full="{b}" '
            f'data-cap="{cap} · {esc(NAMES[key])}" aria-label="Ingrandisci: {cap}">'
            f'<img src="{s}" alt="{cap}, schema {esc(NAMES[key])}" loading="lazy" width="1100" height="733"></button>'
            f'<figcaption>{cap}</figcaption></figure>')


def tabs(room):
    return ('<div class="tabs" role="radiogroup" aria-label="Schema per questa stanza">' + "".join(
        f'<button type="button" role="radio" class="tab" data-room="{room}" data-scheme="{key}" aria-checked="false">'
        f'{swatches(cfg)}<span>{esc(NAMES[key])}</span></button>' for key, cfg, _, _ in SCHEMES) + "</div>")


rooms_html = []
for room, title, views, pano in ROOMS:
    panes = []
    for key, cfg, _, _ in SCHEMES:
        def tour_btn(k, extra=""):
            return (f'<button class="to-tour" type="button" data-scene="{pano}" data-scheme="{k}"{extra}>'
                    f'Guarda in 360°</button>' if (k, pano) in panos else "")
        if room == "baths":                    # two tile formats, switched by the toggle in the heading
            figs = btn = ""
            for t, _, suf in TILE_SETS:
                hide = "" if t == "small" else " hidden"
                figs += (f'<div class="tileset" data-tiles="{t}"{hide}>'
                         f'{"".join(shot(key + suf, v) for v in views)}</div>')
                btn += tour_btn(key + suf, f' data-tiles="{t}"{hide}')
            large = LARGE_BY[f"{key}_large"]
        else:
            figs, btn, large = "".join(shot(key, v) for v in views), tour_btn(key), None
        panes.append(f'<div class="pane" data-room="{room}" data-scheme="{key}" hidden>'
                     f'<div class="room-media">{figs}</div>'
                     f'<div class="room-text">{specs(cfg, room, large)}{btn}</div></div>')
    compare = (f'<button class="compare" type="button" data-view="{views[0]}" data-title="{esc(title)}">'
               f'Confronta i 4 schemi</button>')
    seg = ("" if room != "baths" else
           '<div class="seg" role="radiogroup" aria-label="Formato delle piastrelle">' + "".join(
               f'<button type="button" role="radio" data-set-tiles="{t}" aria-checked="{str(t == "small").lower()}">'
               f'{esc(label)}</button>' for t, label, _ in TILE_SETS) + "</div>")
    rooms_html.append(f'''
<article class="room" id="{room}">
  <div class="room-head"><h3>{esc(title)}</h3>{seg}{compare}</div>
  {tabs(room)}
  {"".join(panes)}
</article>''')


def card_img(key):
    if (key, "living_day") in stills:
        return f'<img src="{stills[key, "living_day"][0]}" alt="" loading="lazy" width="1100" height="733">'
    return '<span class="wait"><span>In rendering</span></span>'


cards = "".join(f'''
<li class="card" data-scheme="{key}">
  <button type="button" class="apply" data-scheme="{key}" aria-pressed="false">
    <span class="card-img">{card_img(key)}</span>
    <span class="card-body">{swatches(cfg)}<b>{esc(NAMES[key])}</b><small>{esc(desc)}</small>
    <span class="card-cta">Usa in tutte le stanze</span></span>
  </button>
</li>''' for key, cfg, _, desc in SCHEMES)

plan_panes = "".join(
    f'<div class="pane" data-room="plan" data-scheme="{key}" hidden><div class="plans">'
    f'{shot(key, "topplan", "square")}{shot(key, "cutaway")}</div></div>' for key, _, _, _ in SCHEMES)

tour_buttons = "".join(
    f'<button type="button" class="tour-scheme" data-scheme="{key}" aria-pressed="false"'
    f'{"" if TOURS[key] else " disabled"}>{swatches(cfg)}<span>{esc(NAMES[key])}'
    f'{"" if TOURS[key] else " · in rendering"}</span></button>' for key, cfg, _, _ in SCHEMES)
mix_rows = "".join(f'<li><a href="#{room}">{esc(title)}</a><b data-mix="{room}"></b></li>'
                   for room, title, _, _ in ROOMS)

compare_data = {f"{key}|{nm}": stills[key, nm][1] for (key, nm) in stills}
tours_json = json.dumps({key: {"default": {"firstScene": "pano_living" if "pano_living" in sc else next(iter(sc), None),
                                           "sceneFadeDuration": 700, "autoLoad": True, "compass": False,
                                           "showZoomCtrl": True, "mouseZoom": False, "hfov": 105, "minHfov": 50,
                                           "maxHfov": 120},
                               "scenes": sc} for key, sc in TOURS.items()})
n_done = sum(1 for k, _ in stills if k != "warm") + sum(1 for k, _ in panos if k != "warm")
n_total = 3 * (len(CAPTIONS) + len(PANOS)) + 4 * len(LARGE)
progress = "" if n_done >= n_total else (
    f'<p class="progress">Render in corso: {n_done} di {n_total} immagini dei nuovi schemi sono pronte. '
    f'Le altre compaiono quando la pagina viene rigenerata.</p>')

warm_page = (HERE / "out_warm" / "site" / "index.html").read_text()
PANNELLUM_CSS = re.search(r"<style>\n(/\* Pannellum.*?)\n/\* Layout", warm_page, re.S).group(1)

page = f'''<title>Unit 13 Schemi</title>
<meta name="claude:viewport-fit-sides" content="cover">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Newsreader:ital,opsz,wght@0,6..72,400;0,6..72,500;1,6..72,400&family=Manrope:wght@400;500;600;700&family=IBM+Plex+Mono:wght@400;500&display=swap">
<style>
{PANNELLUM_CSS}
/* Layout: the warm scheme's printed brief, with a scheme switch on every room. */
:root {{
  --bg: #f1efeb; --surface: #e7e3dc; --ink: #24211e; --muted: #6e675f; --rule: #d3cdc4;
  --accent: #5d6b54; --accent-ink: #f4f2ee; --warm: #a4593a; --lb-ink: #e9e4dc; --lb-rule: #6d665e;
  --display: "Newsreader", Georgia, "Times New Roman", serif;
  --body: "Manrope", "Avenir Next", "Segoe UI", system-ui, sans-serif;
  --mono: "IBM Plex Mono", ui-monospace, "SF Mono", Menlo, monospace;
  --wrap: 1240px;
}}
@media (prefers-color-scheme: dark) {{ :root:not([data-theme="light"]) {{
  --bg: #1b1a18; --surface: #262421; --ink: #ece7df; --muted: #a79f94; --rule: #3a3632;
  --accent: #a9b89c; --accent-ink: #1b1a18; --warm: #d38a67; color-scheme: dark }} }}
:root[data-theme="dark"] {{
  --bg: #1b1a18; --surface: #262421; --ink: #ece7df; --muted: #a79f94; --rule: #3a3632;
  --accent: #a9b89c; --accent-ink: #1b1a18; --warm: #d38a67; color-scheme: dark }}
* {{ box-sizing: border-box }}
body {{ background: var(--bg); color: var(--ink); font: 400 16px/1.6 var(--body); margin: 0 }}
.wrap {{ max-width: var(--wrap); margin: 0 auto; padding-left: max(16px, env(safe-area-inset-left, 0px));
  padding-right: max(16px, env(safe-area-inset-right, 0px)); }}
h1, h2, h3 {{ font-family: var(--display); font-weight: 400; text-wrap: balance; margin: 0; letter-spacing: -0.01em }}
h2 {{ font-size: clamp(30px, 4vw, 44px); line-height: 1.1 }}
h3 {{ font-size: clamp(26px, 3vw, 34px); line-height: 1.15 }}
p {{ margin: 0 }}
a {{ color: inherit }}
button {{ font: inherit; color: inherit }}
:focus-visible {{ outline: 2px solid var(--accent); outline-offset: 3px }}

header.top {{ border-bottom: 1px solid var(--rule); position: sticky; top: 0; z-index: 5; background: var(--bg) }}
header.top .wrap {{ display: flex; flex-wrap: wrap; gap: 8px 24px; justify-content: space-between; align-items: baseline; padding-block: 12px }}
header.top nav {{ display: flex; flex-wrap: wrap; gap: 4px 18px }}
header.top nav a {{ text-decoration: none; font-size: 14px; color: var(--muted) }}
header.top nav a:hover {{ color: var(--ink) }}
.brand {{ font: 500 13px/1.4 var(--mono); letter-spacing: 0.06em }}

.intro {{ display: grid; grid-template-columns: minmax(0, 1.3fr) minmax(0, 1fr); gap: 24px 48px; padding-block: 40px 0; align-items: end }}
.intro h1 {{ font-size: clamp(40px, 6.5vw, 80px); line-height: 0.98 }}
.intro h1 em {{ font-style: italic; color: var(--warm) }}
.intro p {{ color: var(--muted); max-width: 52ch }}
.progress {{ margin-top: 20px; padding: 12px 16px; border: 1px dashed var(--rule); border-radius: 4px; font: 400 13px/1.5 var(--mono); color: var(--muted) }}

section {{ padding-block: 64px 0; scroll-margin-top: 56px }}
.room {{ scroll-margin-top: 56px }}
.section-head {{ display: flex; flex-wrap: wrap; gap: 8px 24px; align-items: baseline; justify-content: space-between;
  border-top: 1px solid var(--ink); padding-top: 14px; margin-bottom: 28px }}
.section-head p {{ max-width: 60ch; color: var(--muted) }}

.dot {{ display: inline-block; width: 14px; height: 14px; border-radius: 50%; vertical-align: -2px; margin-right: 6px;
  box-shadow: inset 0 0 0 1px rgb(0 0 0 / 0.12) }}
.swatches {{ display: inline-flex }}
.swatches .dot {{ margin-right: -4px; width: 16px; height: 16px; box-shadow: 0 0 0 2px var(--bg), inset 0 0 0 1px rgb(0 0 0 / .12) }}

.cards {{ list-style: none; margin: 0; padding: 0; display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 16px }}
.apply {{ display: grid; width: 100%; height: 100%; text-align: left; padding: 0; border: 1px solid var(--rule); border-radius: 6px;
  background: transparent; cursor: pointer; overflow: hidden; align-content: start }}
.apply[aria-pressed="true"] {{ border-color: var(--accent); box-shadow: 0 0 0 2px var(--accent) }}
.card-img {{ display: block; aspect-ratio: 3 / 2; background: var(--surface) }}
.card-img img {{ display: block; width: 100%; height: 100%; object-fit: cover }}
.card-body {{ display: grid; gap: 6px; padding: 14px 14px 16px }}
.card-body b {{ font: 400 22px/1.15 var(--display) }}
.card-body small {{ color: var(--muted); font-size: 13px; line-height: 1.5 }}
.card-cta {{ font: 600 13px/1 var(--body); color: var(--accent); margin-top: 6px }}
.apply[aria-pressed="true"] .card-cta::before {{ content: "✓ " }}

.room {{ padding-block: 36px; border-top: 1px solid var(--rule) }}
.room:first-of-type {{ border-top: 0; padding-top: 0 }}
.room-head {{ display: flex; flex-wrap: wrap; justify-content: space-between; align-items: baseline; gap: 8px 16px }}
.tabs {{ display: flex; flex-wrap: wrap; gap: 8px; margin: 16px 0 20px }}
.tab {{ display: inline-flex; align-items: center; gap: 10px; border: 1px solid var(--rule); border-radius: 999px; padding: 8px 14px 8px 10px;
  background: transparent; cursor: pointer; font-size: 14px; font-weight: 600 }}
.tab:hover {{ border-color: var(--muted) }}
.tab[aria-checked="true"] {{ background: var(--ink); color: var(--bg); border-color: var(--ink) }}
.tab[aria-checked="true"] .swatches .dot {{ box-shadow: 0 0 0 2px var(--ink), inset 0 0 0 1px rgb(0 0 0 / .12) }}
.pane {{ display: grid; grid-template-columns: minmax(0, 1.7fr) minmax(0, 1fr); gap: 24px 48px }}
.pane[hidden] {{ display: none }}
.pane.fade {{ animation: fade .35s ease }}
@keyframes fade {{ from {{ opacity: .35 }} to {{ opacity: 1 }} }}
.room-media {{ display: grid; gap: 16px; align-content: start; min-width: 0 }}
.shot {{ margin: 0; min-width: 0 }}
.shot .zoom {{ display: block; width: 100%; padding: 0; border: 0; background: var(--surface); cursor: zoom-in; border-radius: 4px; overflow: hidden }}
.shot img {{ display: block; width: 100%; max-width: 100%; height: auto; aspect-ratio: 3 / 2; object-fit: cover }}
.shot figcaption {{ font: 400 12px/1.5 var(--mono); color: var(--muted); margin-top: 8px }}
.card-img .wait {{ height: 100% }}
.wait {{ display: grid; place-content: center; gap: 4px; text-align: center; aspect-ratio: 3 / 2; width: 100%;
  background: repeating-linear-gradient(135deg, var(--surface) 0 14px, transparent 14px 28px);
  border-radius: 4px; color: var(--muted); font: 500 13px/1.4 var(--mono); letter-spacing: .06em; text-transform: uppercase }}
.wait small {{ text-transform: none; letter-spacing: 0 }}
.room-text {{ display: grid; gap: 20px; align-content: start; min-width: 0 }}
.specs {{ margin: 0; display: grid; border-top: 1px solid var(--rule) }}
.specs div {{ display: grid; grid-template-columns: 120px minmax(0, 1fr); gap: 12px; padding-block: 9px; border-bottom: 1px solid var(--rule) }}
.specs dt {{ font: 500 11px/1.7 var(--mono); letter-spacing: .07em; text-transform: uppercase; color: var(--muted) }}
.specs dd {{ margin: 0; font-size: 14px }}
.specs dd .dot {{ margin-right: 4px }}
.to-tour, .compare, .scene-chip, .tour-scheme {{ font: 600 14px/1 var(--body); border-radius: 999px; padding: 11px 16px; cursor: pointer; border: 1px solid var(--accent) }}
.to-tour {{ justify-self: start; background: var(--accent); color: var(--accent-ink) }}
.compare {{ background: transparent; color: var(--accent) }}
.room-head .seg {{ margin-left: auto }}
.seg {{ display: inline-flex; border: 1px solid var(--rule); border-radius: 999px; padding: 3px; gap: 2px }}
.seg button {{ font: 600 13px/1 var(--body); border: 0; border-radius: 999px; padding: 8px 14px; background: transparent; color: var(--muted); cursor: pointer }}
.seg button:hover {{ color: var(--ink) }}
.seg button[aria-checked="true"] {{ background: var(--ink); color: var(--bg) }}
.tileset {{ display: grid; gap: 16px; min-width: 0 }}
.tileset[hidden], .room-text [data-tiles][hidden] {{ display: none }}

#viewer {{ width: 100%; max-width: 100%; aspect-ratio: 16 / 9; max-height: 80vh; border-radius: 4px; overflow: hidden; background: var(--surface) }}
.tour-bar {{ display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 12px }}
.scenes {{ display: flex; flex-wrap: wrap; gap: 8px; margin-top: 14px }}
.scene-chip, .tour-scheme {{ background: transparent; color: var(--ink); border-color: var(--rule) }}
.scene-chip[aria-pressed="true"], .tour-scheme[aria-pressed="true"] {{ background: var(--accent); color: var(--accent-ink); border-color: var(--accent) }}
.tour-scheme {{ display: inline-flex; align-items: center; gap: 10px; padding: 8px 14px 8px 10px }}
.tour-scheme[disabled] {{ opacity: .45; cursor: not-allowed }}
.tour-note {{ margin-top: 12px; color: var(--muted); font-size: 14px; max-width: 70ch }}
.pnlm-hotspot-base.pnlm-scene {{ filter: drop-shadow(0 1px 3px rgb(0 0 0 / .45)) }}
.pnlm-tooltip span {{ font-family: var(--body) }}

#plan .pane {{ display: block }}
#plan .pane[hidden] {{ display: none }}
.plans {{ display: grid; grid-template-columns: minmax(0, 1fr) minmax(0, 1.5fr); gap: 24px; align-items: start }}
.plans .square img, .plans .square .wait {{ aspect-ratio: 1 / 1 }}

.mix {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(220px, 1fr)); gap: 0 32px; margin: 0; padding: 0; list-style: none }}
.mix li {{ display: flex; justify-content: space-between; gap: 12px; padding-block: 10px; border-bottom: 1px solid var(--rule); font-size: 14px }}
.mix a {{ text-decoration: none; color: var(--muted) }}
.mix b {{ font-weight: 600; text-align: right }}
.note {{ color: var(--muted); font-size: 13px; margin-top: 16px; max-width: 75ch }}
footer .wrap {{ padding-block: 64px 48px; color: var(--muted); font-size: 13px }}

dialog {{ border: 0; padding: 0; background: transparent; max-width: 96vw; max-height: 94vh }}
dialog::backdrop {{ background: rgb(12 11 10 / 0.9) }}
dialog .bar {{ color: var(--lb-ink); font: 400 13px/1.5 var(--mono); margin-top: 8px; display: flex; justify-content: space-between; align-items: center; gap: 16px }}
dialog .close {{ background: none; border: 1px solid var(--lb-rule); color: var(--lb-ink); border-radius: 999px; padding: 4px 12px; cursor: pointer }}
#lightbox img {{ display: block; max-width: 96vw; max-height: 86vh; width: auto; height: auto; border-radius: 3px }}
.grid4 {{ display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 8px; width: min(96vw, 128vh) }}
.grid4 figure {{ margin: 0; position: relative }}
.grid4 img, .grid4 .wait {{ display: block; width: 100%; aspect-ratio: 3 / 2; object-fit: cover; border-radius: 3px }}
.grid4 .wait {{ background: #2a2724; color: var(--lb-ink) }}
dialog {{ overflow: auto }}
.grid4 figcaption {{ position: absolute; left: 8px; bottom: 8px; background: rgb(12 11 10 / .72); color: var(--lb-ink); font: 500 12px/1.3 var(--mono); padding: 5px 9px; border-radius: 999px }}

@media (max-width: 960px) {{ .cards {{ grid-template-columns: repeat(2, minmax(0, 1fr)) }} }}
@media (max-width: 860px) {{
  .intro, .pane, .plans {{ grid-template-columns: minmax(0, 1fr) }}
  #viewer {{ aspect-ratio: 4 / 3 }}
  .grid4 {{ grid-template-columns: minmax(0, 1fr); width: 96vw }}
}}
@media (max-width: 520px) {{ .cards {{ grid-template-columns: minmax(0, 1fr) }} }}
@media (prefers-reduced-motion: reduce) {{ .pane.fade {{ animation: none }} }}
</style>

<header class="top"><div class="wrap">
  <span class="brand">UNIT 13 · SCHEMI A CONFRONTO</span>
  <nav aria-label="Sezioni"><a href="#schemes">Schemi</a><a href="#rooms">Stanze</a><a href="#tour">Tour 360°</a><a href="#plan">Pianta</a><a href="#mix">Il tuo mix</a></nav>
</div></header>

<main class="wrap">
  <div class="intro">
    <h1>Unit 13, <em>quattro modi</em> di arredarlo</h1>
    <p>Stesso appartamento, quattro schemi: cambiano pavimenti, colori delle pareti, cucina, mobili e disposizione.
    Scegli uno schema per tutta la casa, oppure stanza per stanza per comporre il tuo mix.</p>
  </div>
  {progress}

  <section id="schemes">
    <div class="section-head"><h2>Gli schemi</h2><p>I pallini mostrano pavimento, pareti, corridoio, cucina e parete del letto.</p></div>
    <ul class="cards">{cards}</ul>
  </section>

  <section id="rooms">
    <div class="section-head"><h2>Stanza per stanza</h2><p>Cambia schema in ogni stanza, oppure confronta i quattro affiancati. Clicca un'immagine per vederla a tutto schermo.</p></div>
    {"".join(rooms_html)}
  </section>

  <section id="tour">
    <div class="section-head"><h2>Camminaci dentro</h2><p>Trascina per guardarti intorno. Le frecce nelle porte portano alla stanza successiva.</p></div>
    <div class="tour-bar" role="group" aria-label="Schema del tour">{tour_buttons}</div>
    <div id="viewer" role="region" aria-label="Tour a 360 gradi"></div>
    <div class="scenes" role="group" aria-label="Scegli una stanza"></div>
    <p class="tour-note">La vista dalle finestre è illustrativa: la pianta non indica l'orientamento, quindi il sole entra dalle vetrate lato mare.</p>
  </section>

  <section id="plan">
    <div class="section-head"><h2>Tutto l'appartamento</h2><p>Tagliato a 1,5 m e visto dall'alto: qui si vede dove vanno isola e tavolo.</p></div>
    {tabs("plan")}
    {plan_panes}
  </section>

  <section id="mix">
    <div class="section-head"><h2>Il tuo mix</h2><p>Lo schema che hai scelto per ogni stanza. Resta salvato in questo browser.</p></div>
    <ul class="mix">{mix_rows}</ul>
    <p class="note">Ogni schema è anche un layout del configuratore (Nordico chiaro, Terracotta e noce, Calce e grafite):
    aprilo lì per cambiare colori, mobili o posizioni e fare un nuovo render.</p>
  </section>
</main>
<footer><div class="wrap">Render in Blender Cycles dalla pianta rivista (rev D), con materiali e modelli CC0 di Poly Haven. Quadri e tappeti sono originali. Verificare tutte le misure in cantiere.</div></footer>

<dialog id="lightbox"><img id="lb-img" alt=""><p class="bar"><span id="lb-cap"></span><button type="button" class="close">Chiudi</button></p></dialog>
<dialog id="comparebox"><div class="grid4" id="cmp-grid"></div><p class="bar"><span id="cmp-cap"></span><button type="button" class="close">Chiudi</button></p></dialog>

<script src="https://cdnjs.cloudflare.com/ajax/libs/pannellum/2.5.6/pannellum.js"></script>
<script>
(function () {{
  var KEYS = {json.dumps([k for k, _, _, _ in SCHEMES])};
  var NAMES = {json.dumps(NAMES)};
  var ROOMS = {json.dumps([r for r, _, _, _ in ROOMS] + ["plan"])};
  var TOURS = {tours_json};
  var LABELS = {json.dumps(dict(PANOS))};
  var FULL = {json.dumps(compare_data)};
  var STORE = "unit13-schemes-mix";
  var mix = {{}};
  try {{ mix = JSON.parse(localStorage.getItem(STORE) || "{{}}") || {{}}; }} catch (e) {{ mix = {{}}; }}
  function save() {{ try {{ localStorage.setItem(STORE, JSON.stringify(mix)); }} catch (e) {{}} }}
  function $$(s) {{ return Array.prototype.slice.call(document.querySelectorAll(s)); }}

  function setRoom(room, key, animate) {{
    mix[room] = key;
    $$('.tab[data-room="' + room + '"]').forEach(function (t) {{ t.setAttribute("aria-checked", t.dataset.scheme === key ? "true" : "false"); }});
    $$('.pane[data-room="' + room + '"]').forEach(function (p) {{
      var on = p.dataset.scheme === key;
      p.hidden = !on;
      if (on && animate) {{ p.classList.remove("fade"); void p.offsetWidth; p.classList.add("fade"); }}
    }});
    var m = document.querySelector('[data-mix="' + room + '"]');
    if (m) m.textContent = NAMES[key];
    var keys = ROOMS.map(function (r) {{ return mix[r]; }});
    $$(".apply").forEach(function (b) {{
      b.setAttribute("aria-pressed", keys.every(function (k) {{ return k === b.dataset.scheme; }}) ? "true" : "false");
    }});
  }}
  ROOMS.forEach(function (r) {{ setRoom(r, KEYS.indexOf(mix[r]) >= 0 ? mix[r] : KEYS[0], false); }});
  $$(".tab").forEach(function (t) {{
    t.addEventListener("click", function () {{ setRoom(t.dataset.room, t.dataset.scheme, true); save(); }});
    t.addEventListener("keydown", function (e) {{
      if (e.key !== "ArrowRight" && e.key !== "ArrowLeft") return;
      var sib = $$('.tab[data-room="' + t.dataset.room + '"]'), i = sib.indexOf(t);
      var n = sib[(i + (e.key === "ArrowRight" ? 1 : sib.length - 1)) % sib.length];
      n.focus(); n.click(); e.preventDefault();
    }});
  }});
  // bathroom tile format: small zellige or large porcelain, for every scheme at once
  var baths = document.getElementById("baths");
  function setTiles(t) {{
    mix._tiles = t;
    baths.dataset.tiles = t;
    baths.querySelectorAll("[data-tiles]").forEach(function (el) {{ el.hidden = el.dataset.tiles !== t; }});
    baths.querySelectorAll("[data-set-tiles]").forEach(function (b) {{ b.setAttribute("aria-checked", b.dataset.setTiles === t ? "true" : "false"); }});
  }}
  if (baths) {{
    setTiles(mix._tiles === "large" ? "large" : "small");
    baths.querySelectorAll("[data-set-tiles]").forEach(function (b) {{
      b.addEventListener("click", function () {{ setTiles(b.dataset.setTiles); save(); }});
    }});
  }}
  $$(".apply").forEach(function (b) {{
    b.addEventListener("click", function () {{
      ROOMS.forEach(function (r) {{ setRoom(r, b.dataset.scheme, true); }});
      save(); showTour(b.dataset.scheme);
    }});
  }});

  // 360 tour, one configuration per scheme
  var viewer = null, tourKey = null;
  var chipsBox = document.querySelector(".scenes");
  function markScene(id) {{ $$(".scene-chip").forEach(function (c) {{ c.setAttribute("aria-pressed", c.dataset.scene === id ? "true" : "false"); }}); }}
  function showTour(key, scene) {{
    var cfg = TOURS[key];
    if (!window.pannellum || !cfg || !cfg.default.firstScene) return;
    var keepYaw = null;
    if (viewer) {{
      var cur = viewer.getScene();
      scene = scene || cur;
      if (scene === cur) keepYaw = viewer.getYaw();
      viewer.destroy();
    }}
    var c = JSON.parse(JSON.stringify(cfg));
    if (scene && c.scenes[scene]) {{
      c.default.firstScene = scene;
      if (keepYaw !== null) c.scenes[scene].yaw = keepYaw;
    }}
    viewer = pannellum.viewer("viewer", c);
    tourKey = key;
    viewer.on("scenechange", markScene);
    $$(".tour-scheme").forEach(function (b) {{ b.setAttribute("aria-pressed", b.dataset.scheme === key ? "true" : "false"); }});
    chipsBox.innerHTML = "";
    Object.keys(c.scenes).forEach(function (id) {{
      var b = document.createElement("button");
      b.type = "button"; b.className = "scene-chip"; b.dataset.scene = id; b.textContent = LABELS[id];
      b.addEventListener("click", function () {{ viewer.loadScene(id); }});
      chipsBox.appendChild(b);
    }});
    markScene(c.default.firstScene);
  }}
  $$(".tour-scheme").forEach(function (b) {{ b.addEventListener("click", function () {{ showTour(b.dataset.scheme); }}); }});
  $$(".to-tour").forEach(function (b) {{
    b.addEventListener("click", function () {{
      if (tourKey === b.dataset.scheme && viewer) viewer.loadScene(b.dataset.scene);
      else showTour(b.dataset.scheme, b.dataset.scene);
      document.getElementById("tour").scrollIntoView({{ behavior: "smooth", block: "start" }});
    }});
  }});
  showTour(TOURS[mix.living] && TOURS[mix.living].default.firstScene ? mix.living : KEYS[0]);

  // lightbox and side-by-side comparison
  var lb = document.getElementById("lightbox"), img = document.getElementById("lb-img"), cap = document.getElementById("lb-cap");
  $$(".zoom").forEach(function (b) {{
    b.addEventListener("click", function () {{
      img.src = b.dataset.full; img.alt = b.dataset.cap; cap.textContent = b.dataset.cap;
      if (lb.showModal) lb.showModal();
    }});
  }});
  var cb = document.getElementById("comparebox"), grid = document.getElementById("cmp-grid");
  $$(".compare").forEach(function (b) {{
    b.addEventListener("click", function () {{
      grid.innerHTML = "";
      var suf = b.closest(".room").dataset.tiles === "large" ? "_large" : "";
      KEYS.forEach(function (k) {{
        var f = document.createElement("figure"), src = FULL[k + suf + "|" + b.dataset.view];
        if (src) {{ var i = document.createElement("img"); i.src = src; i.alt = b.dataset.title + ", " + NAMES[k]; f.appendChild(i); }}
        else {{ var w = document.createElement("div"); w.className = "wait"; w.textContent = "In rendering"; f.appendChild(w); }}
        var fc = document.createElement("figcaption"); fc.textContent = NAMES[k]; f.appendChild(fc);
        grid.appendChild(f);
      }});
      document.getElementById("cmp-cap").textContent = b.dataset.title;
      if (cb.showModal) cb.showModal();
    }});
  }});
  [lb, cb].forEach(function (d) {{
    d.querySelector(".close").addEventListener("click", function () {{ d.close(); }});
    d.addEventListener("click", function (e) {{ if (e.target === d) d.close(); }});
  }});
}})();
</script>
'''
SITE.mkdir(parents=True, exist_ok=True)
(SITE / "body.html").write_text(page)          # for publishing as an Artifact, which adds the skeleton
(SITE / "index.html").write_text('<!doctype html>\n<html lang="it">\n<meta charset="utf-8">\n'
                                 '<meta name="viewport" content="width=device-width, initial-scale=1">\n' + page)
print("wrote", SITE / "index.html", "stills", len(stills), "panos", len(panos), f"new-scheme images {n_done}/{n_total}")
