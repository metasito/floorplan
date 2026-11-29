"""The alternative schemes for the scheme comparison site, built as configurator layouts.

Usage: python schemes.py [layouts_dir]      (default ../configurator/layouts)

Each scheme starts from the warm scheme's layout (catalog.DEFAULT_CONFIG) and changes finishes,
furniture variants and colours, and in two of them the kitchen and dining arrangement: an island
parallel to the kitchen run, the dining table moved toward the balcony. The layouts are written
where the configurator lists saved layouts, so any scheme can be opened, changed and re-rendered.

A scheme may carry "cams": per-view camera positions that override shoot.py's, for views whose
usual spot is taken by furniture (the dining panorama stands where an island goes).
"""
import copy
import json
import sys
from pathlib import Path

from catalog import DEFAULT_CONFIG


def base(name):
    c = copy.deepcopy(DEFAULT_CONFIG)
    c["name"] = name
    return c


def items(c, **match):
    return [it for it in c["items"] if all(it.get(k) == v for k, v in match.items())]


def one(c, **match):
    found = items(c, **match)
    assert len(found) == 1, (match, len(found))
    return found[0]


def recolor(c, slots, **match):
    for it in items(c, **match):
        it.setdefault("slots", {}).update(slots)


def add(c, kind, variant, x, y, rot=0, z=0, room="living", slots=None, size=None):
    it = {"id": f"s{len(c['items']) + 1}", "kind": kind, "variant": variant, "x": x, "y": y, "rot": rot, "z": z,
          "room": room}
    if slots:
        it["slots"] = slots
    if size:
        it["size"] = list(size)
    c["items"].append(it)
    return it


def drop(c, pred):
    c["items"] = [it for it in c["items"] if not pred(it)]


def dining_items(it):
    """The dining table, its chairs, what stands on it and the pendants above it."""
    if it["room"] != "living":
        return False
    if it["kind"] in ("dining_table", "dining_chair", "pendant"):
        return True
    return it["kind"] == "decor" and it.get("z", 0) > 70 and it["x"] < 330


# with an island the dining panorama moves out of its way, and the kitchen is seen from the hall end,
# the island in front and the sea beyond
ISLAND_CAMS = {"pano_dining": [330, 300], "living_day": [95, 305],
               "kitchen_day": {"cam": [285, 590, 125], "look": [60, 130, 110], "lens": 17, "shift": -0.04, "ev": 0.3}}


def island(c, variant, panel, stool, stool_slots, center_y=430):
    """An island 95 cm off the kitchen worktop, cabinets toward the run, stools on the far side."""
    w, d, over = {"120x65": (120, 65, 0), "160x90 with seating": (160, 90, 28),
                  "200x95 with seating": (200, 95, 30)}[variant]
    x0 = 62 + 95 + d / 2
    add(c, "kitchen_island", variant, x0, center_y, -90, slots={"panel": panel})
    add(c, "decor", "fruit bowl", x0 - 12, center_y + w / 2 - 38, 0, 92, size=(0, 30))
    add(c, "decor", "vase tall", x0 - 8, center_y - w / 2 + 30, 0, 92, size=(0, 32))
    if over:
        n = 2 if w < 180 else 3
        for i in range(n):
            y = center_y - w / 2 + w * (i + 0.5) / n
            add(c, "bar_stool", stool, x0 + d / 2 - 6, y, -90, slots=stool_slots)


# ------------------------------------------------------------------ scheme 2: Nordic light
def nordic():
    c = base("Nordico chiaro")
    f = c["finishes"]
    f["floor"] = "oak herringbone"
    f["walls"] = {"living": "#f3f0ea", "hall": "#9fb0b5", "storage": "#f3f0ea", "bed1": "#f3f0ea",
                  "bed2": "#f3f0ea", "bath1": "#f2f0ea", "bath2": "#f2f0ea"}
    f["accents"] = {"living_tv": {"on": True, "color": "#9fb0b5"}, "bed1_head": {"on": True, "color": "#7b8fa1"},
                    "bed2_band": {"on": True, "color": "#c9c3b8"}}
    f["ceiling"], f["skirting"], f["doors"] = "#f4f2ee", "#f1eee8", "#f1eee8"
    f["door_handles"] = "brushed steel"
    f["kitchen"] = {"fronts": "#7b8fa1", "uppers": "open shelves", "upper_color": "#f1eee8",
                    "worktop": "white quartz", "splash": "#f2f0ea", "handles": "black bars"}
    f["bath1"] = {"tiles": "#f2f0ea", "floor": "light tile", "fittings": "chrome"}
    f["bath2"] = {"tiles": "#9fb3bd", "floor": "light tile", "fittings": "chrome"}
    f["balconies"] = "wood decking"
    for w in ("W1", "W2", "W3", "W5"):
        f["curtains"][w] = {"on": True, "style": "sheer", "color": "#f1eee8"}
    # living
    recolor(c, {"fabric": "#c9c3b8", "legs": "white"}, kind="sofa")
    for it, col in zip(items(c, kind="cushion", room="living"), ("#3f4a5c", "#efeae1", "#7b8fa1", "#efeae1", "#3f4a5c")):
        it["slots"] = {"fabric": col}
    recolor(c, {"fabric": "#7b8fa1"}, kind="throw")
    for it in items(c, kind="rug", room="living"):
        it["variant"], it["slots"] = "plain wool", {"fabric": "#e9e4da"}
    one(c, kind="coffee_table")["variant"] = "round 90"
    recolor(c, {"wood": "white"}, kind="coffee_table")
    recolor(c, {"wood": "white"}, kind="side_table")
    media = one(c, kind="media_unit")
    media["variant"], media["slots"] = "plain 240", {"wood": "white"}
    for it in items(c, kind="pendant", room="living"):
        it["variant"] = "white opal"
    # dining: same place, white painted chairs round a pale table
    recolor(c, {"wood": "light oak", "runner": "#c9c3b8"}, kind="dining_table")
    for it in items(c, kind="dining_chair", room="living"):
        it["variant"] = "painted white"
    # hall: blue-grey walls, white wardrobes, oak bench with a navy cushion
    recolor(c, {"fronts": "#f1eee8", "pulls": "light oak"}, kind="wardrobe", room="hall")
    recolor(c, {"wood": "light oak", "cushion": "#3f4a5c"}, kind="hall_bench")
    for it in items(c, kind="rug", room="hall"):
        it["variant"], it["slots"] = "plain wool", {"fabric": "#e9e4da"}
    one(c, kind="mirror", room="hall")["slots"] = {"frame": "matt black"}
    # main bedroom: a 160 bed with a blue headboard, white furniture
    bed1 = one(c, kind="bed", room="bed1")
    bed1["variant"] = "double 160"
    bed1["slots"] = {"headboard": "#7b8fa1", "duvet": "#f3f0ea", "throw": "#c9c3b8", "pillows": "#9fb0b5"}
    for it in items(c, room="bed1"):        # the bedside pieces follow the narrower bed in
        if it["kind"] in ("nightstand", "table_lamp") or (it["kind"] == "decor" and it.get("z") == 52):
            it["x"] += 10 if it["x"] < 523 else -10
    for it in items(c, kind="nightstand", room="bed1"):
        it["slots"] = {"wood": "white"}
    for it in items(c, kind="table_lamp", room="bed1"):
        it["variant"] = "ball"
    recolor(c, {"fronts": "#f1eee8"}, kind="wardrobe", room="bed1")
    recolor(c, {"wood": "white"}, kind="dresser")
    one(c, kind="rug", room="bed1").update(variant="plain wool", slots={"fabric": "#dfe3e2"})
    one(c, kind="pendant", room="bed1")["variant"] = "paper globe"
    # bedroom two
    one(c, kind="bed", room="bed2")["slots"] = {"headboard": "#c9c3b8", "duvet": "#f3f0ea", "throw": "#7b8fa1",
                                               "pillows": "#3f4a5c"}
    recolor(c, {"wood": "white"}, kind="desk")
    recolor(c, {"fronts": "#f1eee8"}, kind="wardrobe", room="bed2")
    for it in items(c, kind="dining_chair", room="bed2"):
        it["variant"] = "painted white"
    # baths
    recolor(c, {"wood": "white", "tap": "chrome"}, kind="vanity")
    recolor(c, {"metal": "chrome", "towel": "#f3f0ea"}, kind="towel_rail")
    for it in items(c, kind="mirror"):
        if it["room"].startswith("bath"):
            it["slots"] = {"frame": "chrome"}
    recolor(c, {"wood": "white"}, kind="tall_cupboard")
    # balconies
    for it in items(c, kind="cushion", room="bal_a"):
        it["slots"] = {"fabric": "#7b8fa1"}
    recolor(c, {"cushion": "#efeae1"}, kind="outdoor_bench")
    recolor(c, {"cushion": "#9fb0b5"}, kind="lounger")
    return c


# ------------------------------------------------------------------ scheme 3: terracotta and walnut, with an island
def terracotta():
    c = base("Terracotta e noce")
    f = c["finishes"]
    f["floor"] = "natural oak"
    f["walls"] = {"living": "#e6dccb", "hall": "#b9774f", "storage": "#e6dccb", "bed1": "#e6dccb",
                  "bed2": "#e6dccb", "bath1": "#ece5da", "bath2": "#ece5da"}
    f["accents"] = {"living_tv": {"on": True, "color": "#cfa88c"}, "bed1_head": {"on": True, "color": "#b9774f"},
                    "bed2_band": {"on": True, "color": "#c99540"}}
    f["ceiling"], f["skirting"], f["doors"] = "#f1ece3", "#e6dccb", "#ece6dc"
    f["door_handles"] = "brushed brass"
    f["kitchen"] = {"fronts": "#b9774f", "uppers": "none", "upper_color": "#e6dccb",
                    "worktop": "terrazzo", "splash": "#d6c3a3", "handles": "oak knobs"}
    f["bath1"] = {"tiles": "#c98a6c", "floor": "stone", "fittings": "brushed brass"}
    f["bath2"] = {"tiles": "#d6c3a3", "floor": "stone", "fittings": "brushed brass"}
    f["balconies"] = "terracotta"
    for w in ("W1", "W2"):
        f["curtains"][w] = {"on": True, "style": "linen", "color": "#d9c8b0"}
    for w in ("W3", "W5"):
        f["curtains"][w] = {"on": True, "style": "linen", "color": "#c9b8a0"}
    # living: cognac sofas, berber rug, walnut
    recolor(c, {"fabric": "#9b6440", "legs": "walnut"}, kind="sofa")
    for it, col in zip(items(c, kind="cushion", room="living"), ("#efeae1", "#c99540", "#d9ccb6", "#a85f3d", "#c99540")):
        it["slots"] = {"fabric": col}
    recolor(c, {"fabric": "#efeae1"}, kind="throw")
    one(c, kind="rug", room="living")["variant"] = "berber"
    one(c, kind="coffee_table")["variant"] = "rectangle 110"
    recolor(c, {"wood": "walnut"}, kind="coffee_table")
    recolor(c, {"wood": "walnut"}, kind="side_table")
    recolor(c, {"wood": "walnut"}, kind="media_unit")
    recolor(c, {"frame": "walnut"}, kind="art")
    # dining moves toward the balcony to make room for the island
    for it in items(c, room="living"):
        if dining_items(it):
            it["y"] -= 45
    recolor(c, {"wood": "walnut", "runner": "#c99540"}, kind="dining_table")
    recolor(c, {"wood": "walnut", "seat": "#c99540"}, kind="dining_chair", room="living")
    for it in items(c, kind="pendant", room="living"):
        it["variant"] = "rattan globe"
    island(c, "160x90 with seating", "walnut", "upholstered", {"wood": "walnut", "seat": "#9b6440"})
    # hall: terracotta walls, walnut bench
    recolor(c, {"fronts": "#e6dccb", "pulls": "walnut"}, kind="wardrobe", room="hall")
    recolor(c, {"wood": "walnut", "cushion": "#c99540"}, kind="hall_bench")
    recolor(c, {"wood": "walnut"}, kind="hook_rail")
    one(c, kind="rug", room="hall")["variant"] = "stripes"
    # main bedroom
    one(c, kind="bed", room="bed1")["slots"] = {"headboard": "#a85f3d", "duvet": "#efeae1", "throw": "#c99540",
                                               "pillows": "#d9ccb6"}
    recolor(c, {"wood": "walnut"}, kind="nightstand", room="bed1")
    recolor(c, {"wood": "walnut"}, kind="dresser")
    recolor(c, {"fronts": "#e6dccb", "pulls": "walnut"}, kind="wardrobe", room="bed1")
    for it in items(c, kind="table_lamp", room="bed1"):
        it["slots"] = {"base": "#b9774f"}
    one(c, kind="pendant", room="bed1")["variant"] = "rattan globe"
    # bedroom two
    one(c, kind="bed", room="bed2")["slots"] = {"headboard": "#8a6f5a", "duvet": "#efe8dc", "throw": "#c99540",
                                               "pillows": "#a85f3d"}
    recolor(c, {"wood": "walnut"}, kind="desk")
    recolor(c, {"wood": "walnut"}, kind="nightstand", room="bed2")
    recolor(c, {"fronts": "#e6dccb", "pulls": "walnut"}, kind="wardrobe", room="bed2")
    recolor(c, {"wood": "walnut", "seat": "#c99540"}, kind="dining_chair", room="bed2")
    # baths
    recolor(c, {"wood": "walnut"}, kind="vanity")
    recolor(c, {"wood": "walnut"}, kind="tall_cupboard")
    recolor(c, {"towel": "#c88e70"}, kind="towel_rail")
    # balconies
    for it in items(c, kind="cushion", room="bal_a"):
        it["slots"] = {"fabric": "#c99540"}
    recolor(c, {"cushion": "#a85f3d", "wood": "natural oak"}, kind="outdoor_bench")
    c["cams"] = ISLAND_CAMS
    return c


# ------------------------------------------------------------------ scheme 4: lime white and graphite, with a long island
def graphite():
    c = base("Calce e grafite")
    f = c["finishes"]
    f["floor"] = "light terrazzo"
    f["walls"] = {"living": "#f3f0ea", "hall": "#5c5a56", "storage": "#f3f0ea", "bed1": "#f3f0ea",
                  "bed2": "#f3f0ea", "bath1": "#f2f0ea", "bath2": "#f2f0ea"}
    f["accents"] = {"living_tv": {"on": True, "color": "#5c5a56"}, "bed1_head": {"on": True, "color": "#3f4a5c"},
                    "bed2_band": {"on": True, "color": "#9fb0b5"}}
    f["ceiling"], f["skirting"], f["doors"] = "#f4f2ee", "#f1eee8", "#f1eee8"
    f["door_handles"] = "matt black"
    f["frames"] = "#262422"
    f["kitchen"] = {"fronts": "#3a3836", "uppers": "cupboards", "upper_color": "#f1eee8",
                    "worktop": "white quartz", "splash": "#f2f0ea", "handles": "handleless"}
    f["bath1"] = {"tiles": "#5f6a72", "floor": "light tile", "fittings": "matt black"}
    f["bath2"] = {"tiles": "#f2f0ea", "floor": "terrazzo", "fittings": "matt black"}
    f["balconies"] = "grey stone"
    for w in ("W1", "W2", "W3", "W5"):
        f["curtains"][w] = {"on": True, "style": "linen", "color": "#c9c3b8"}
    # living: pale grey sofas, navy and ochre cushions, smoked oak
    recolor(c, {"fabric": "#c9c3b8", "legs": "black"}, kind="sofa")
    for it, col in zip(items(c, kind="cushion", room="living"), ("#3f4a5c", "#efeae1", "#c99540", "#3f4a5c", "#efeae1")):
        it["slots"] = {"fabric": col}
    recolor(c, {"fabric": "#3f4a5c"}, kind="throw")
    for it in items(c, kind="rug", room="living"):
        it["variant"], it["slots"] = "plain wool", {"fabric": "#c9c3b8"}
    one(c, kind="coffee_table")["variant"] = "round 90"
    recolor(c, {"wood": "smoked oak"}, kind="coffee_table")
    recolor(c, {"wood": "black"}, kind="side_table")
    media = one(c, kind="media_unit")
    media["variant"], media["slots"] = "plain 240", {"wood": "smoked oak"}
    recolor(c, {"frame": "black"}, kind="art")
    # dining: a round table toward the balcony, four black spindle chairs, an opal globe
    drop(c, dining_items)
    tx, ty = 240, 175
    add(c, "dining_table", "round 120", tx, ty, 0, slots={"wood": "smoked oak"})
    for dx, dy, rot in ((0, -74, 0), (0, 74, 180), (-74, 0, 90), (74, 0, -90)):
        add(c, "dining_chair", "oak spindle", tx + dx, ty + dy, rot, slots={"wood": "black", "seat": "#c9c3b8"})
    add(c, "pendant", "white opal", tx, ty, 0, 150)
    add(c, "decor", "vase round", tx - 10, ty + 6, 0, 75.3, size=(0, 26))
    add(c, "decor", "candlestick", tx + 18, ty - 8, 0, 75.3, size=(0, 22))
    island(c, "200x95 with seating", "smoked oak", "oak", {"wood": "smoked oak"}, center_y=440)
    # hall: graphite walls, white wardrobes, black accents
    recolor(c, {"fronts": "#f1eee8", "pulls": "black"}, kind="wardrobe", room="hall")
    recolor(c, {"wood": "smoked oak", "cushion": "#c99540"}, kind="hall_bench")
    recolor(c, {"wood": "black"}, kind="hook_rail")
    one(c, kind="mirror", room="hall")["slots"] = {"frame": "matt black"}
    for it in items(c, kind="rug", room="hall"):
        it["variant"], it["slots"] = "plain wool", {"fabric": "#e9e4da"}
    # main bedroom: navy headboard wall, smoked oak
    one(c, kind="bed", room="bed1")["slots"] = {"headboard": "#3f4a5c", "duvet": "#f3f0ea", "throw": "#c9c3b8",
                                               "pillows": "#c99540"}
    recolor(c, {"wood": "smoked oak"}, kind="nightstand", room="bed1")
    recolor(c, {"wood": "smoked oak"}, kind="dresser")
    recolor(c, {"fronts": "#f1eee8", "pulls": "black"}, kind="wardrobe", room="bed1")
    for it in items(c, kind="table_lamp", room="bed1"):
        it["slots"] = {"base": "#262422"}
    one(c, kind="rug", room="bed1").update(variant="plain wool", slots={"fabric": "#c9c3b8"})
    p = one(c, kind="pendant", room="bed1")
    p["variant"], p["z"] = "white opal", 190
    # bedroom two
    one(c, kind="bed", room="bed2")["slots"] = {"headboard": "#9fb0b5", "duvet": "#f3f0ea", "throw": "#3f4a5c",
                                               "pillows": "#c99540"}
    recolor(c, {"wood": "smoked oak"}, kind="desk")
    recolor(c, {"wood": "smoked oak"}, kind="nightstand", room="bed2")
    recolor(c, {"fronts": "#f1eee8", "pulls": "black"}, kind="wardrobe", room="bed2")
    for it in items(c, kind="dining_chair", room="bed2"):
        it["slots"] = {"wood": "black", "seat": "#c9c3b8"}
    # baths
    recolor(c, {"wood": "smoked oak", "tap": "matt black"}, kind="vanity")
    recolor(c, {"metal": "matt black", "towel": "#c9c3b8"}, kind="towel_rail")
    for it in items(c, kind="mirror"):
        if it["room"].startswith("bath"):
            it["slots"] = {"frame": "matt black"}
    recolor(c, {"wood": "smoked oak"}, kind="tall_cupboard")
    # balconies
    for it in items(c, kind="cushion", room="bal_a"):
        it["slots"] = {"fabric": "#3f4a5c"}
    recolor(c, {"cushion": "#c9c3b8", "wood": "smoked oak"}, kind="outdoor_bench")
    recolor(c, {"cushion": "#c9c3b8", "wood": "smoked oak"}, kind="lounger")
    c["cams"] = ISLAND_CAMS
    return c


SCHEMES = {"nordic": nordic, "terracotta": terracotta, "graphite": graphite}

LARGE_FORMAT = "porcelain 60x120"


def large_tiles(fn, name):
    """The same scheme with large-format porcelain on the bathroom walls, in the same colours."""
    def build():
        c = fn()
        c["name"] = name
        for b in ("bath1", "bath2"):
            c["finishes"][b]["format"] = LARGE_FORMAT
        return c
    return build


# key: builder; the warm scheme is the catalog's default layout
LARGE = {f"{k}_large": large_tiles(fn, f"{nm} - gres grande") for k, fn, nm in (
    ("warm", lambda: base("Caldo mediterraneo"), "Caldo mediterraneo"), ("nordic", nordic, "Nordico chiaro"),
    ("terracotta", terracotta, "Terracotta e noce"), ("graphite", graphite, "Calce e grafite"))}


if __name__ == "__main__":
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent / "configurator" / "layouts"
    out.mkdir(parents=True, exist_ok=True)
    for key, fn in {**SCHEMES, **LARGE}.items():
        c = fn()
        (out / f"{c['name']}.json").write_text(json.dumps(c, indent=1))
        print("wrote", key, c["name"], len(c["items"]), "items")
