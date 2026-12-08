from math import cos, sin, pi, floor
import colorsys
import re
import time
import imgui

def inbounds(place):
    if not place.parent: return True
    return 0 <= place.x < place.parent.width and 0 <= place.y < place.parent.height
def useful_change(_self, tag, state):
    if state:
        _self.usefulTags.append(tag)
    else:
        _self.usefulTags.remove(tag)

def to_bool(val):
    try:
        return bool(int(val))
    except:
        return val == "True"

def draw_mouth(order,draw_list,x,y,width,height,color=0x7f000000):
    size = min(width,height)
    if order <= 0 or size < 15:
        return
    elif order == 1:
        draw_list.add_polyline([[x+a*width,y+b*height] for a,b in [
            [.411,.699],
            [.470,.616],
            [.514,.596],
            [.555,.651]]], color, False, size/15)
    elif order == 2:
        draw_list.add_rect_filled(x+(.363)*width,y+(.644)*height,x+(.630)*width,y+(.699)*height, color)
    elif order == 3:
        draw_list.add_polyline([[x+a*width,y+b*height] for a,b in [
            [.4,.6],
            [.5,.7],
            [.6,.6]]], color, False, size/15)
    elif order == 4:
        draw_list.add_polyline([[x+a*width,y+b*height] for a,b in [
            [.4,.640],
            [.6,.707]]], color, False, size/15)
    elif order == 5:
        draw_list.add_circle_filled(x+(.541)*width,y+(.685)*height, size/15, color, num_segments=size//4)
    else:
        draw_list.add_rect_filled(x+(.4)*width,y+(.59)*height,x+(.6)*width,y+(.72)*height, color)

def draw_eyes(draw_list, x, y, width, height, solid, color=0x7f000000, blink_offset=0, order=-1):
    size = min(width,height)
    if size < 15:
        return
    draw_mouth(order,draw_list,x,y,width,height,color)
    if solid:
        if floor(((time.time())*7.12)+blink_offset)%26 == 0:
            draw_list.add_polyline([(x + (1*width)/8, y + (7*height/16)), (x + (3*width)/8, y + (7*height/16))], color, thickness=size/15)
            draw_list.add_polyline([(x + (5*width)/8, y + (7*height/16)), (x + (7*width)/8, y + (7*height/16))], color, thickness=size/15)
        else:
            draw_list.add_circle_filled(x + width/4, y + (7*height/16), size/10, color, num_segments=size//4)
            draw_list.add_circle_filled(x + width*3/4, y + (7*height/16), size/10, color, num_segments=size//4)
    else:
        draw_list.add_circle(x + width/4, y + (7*height/16), size/10, color, num_segments=size//4, thickness=size/20)
        draw_list.add_circle(x + width*3/4, y + (7*height/16), size/10, color, num_segments=size//4, thickness=size/20)

infinity_polyline = [
    (0.65, 0.65), (0.8, 0.65), (0.85, 0.5), (0.8, 0.35), (0.65, 0.35),
    (0.35, 0.65), (0.2, 0.65), (0.15, 0.5), (0.2, 0.35), (0.35, 0.35)
]
def draw_infinity(draw_list, x, y, width, height):
    draw_list.add_polyline([(x + u*width, y + v*height) for u, v in infinity_polyline], 0xffffffff, True, min(width,height)/10)

epsilon_polyline = [
    (0.7, 0.3), (0.4, 0.25), (0.3, 0.35), (0.4, 0.5), (0.6, 0.5)
]
def draw_epsilon(draw_list, x, y, width, height):
    draw_list.add_polyline([(x + u*width, y + v*height) for u, v in epsilon_polyline], 0x6fffffff, False, min(width,height)/10)
    draw_list.add_polyline([(x + u*width, y + (1-v)*height) for u, v in epsilon_polyline], 0x6fffffff, False, min(width,height)/10)

def half_cos(t):
    t = t % (2*pi)
    if t < pi:
        return (1 + cos(t))/2
    elif t < 1.5*pi:
        return 0
    else:
        return 1

def draw_shine(draw_list, x, y, width, height, rtl):
    t = time.perf_counter() * 2.5
    if (t + 0.5) % (2*pi) < pi + 0.5:
        if rtl:
            draw_list.add_rect_filled(x + half_cos(t)*width, y, x + half_cos(t + 0.5)*width, y + height, 0x7fffffff)
        else:
            draw_list.add_rect_filled(x + (1 - half_cos(t))*width, y, x + (1 - half_cos(t + 0.5))*width, y + height, 0x7fffffff)

def draw_weight(draw_list, x, y, width, height):
    pl=0.499
    fpl=[(pl,0.5), (0.5,pl), (1-pl,0.5), (0.5,1-pl)]
    draw_list.add_polyline([(x + u*width, y + v*height) for u, v in fpl], 0x1f000000, True, thickness=min(width,height)/2.5)

def draw_pin(draw_list, x, y, width, height):
    pts = [(x + u*width, y + v*height) for u, v in [(0.25,0.25),(0.5,0.5),(0.75,0.25)]]
    if hasattr(draw_list, "add_poly_filled"):
        draw_list.add_poly_filled(pts, 0x8fffffff)
    elif hasattr(draw_list, "add_triangle_filled"):
        (p1x, p1y), (p2x, p2y), (p3x, p3y) = pts
        draw_list.add_triangle_filled(p1x, p1y, p2x, p2y, p3x, p3y, 0x8fffffff)
special_effects = {
    0: '0:  None',
    1: '1:  Focus on this block (Challenge 38)',
    2: '2:  Right flip effect',
    3: '3:  Left flip effect',
    4: '4:  Unused',
    5: '5:  Unused',
    6: '6:  Mark Hub Intro block',
    7: '7:  Unused',
    8: '8:  Draw symbol for Inner Push / Extrude / Priority being different than the default',
    9: '9:  Leave sides open to void when floating in space',
    10: '10: Mark Hub Intro ref',
    11: '11: Don\'t show box in ASCII/grid display mode',
    12: '12: Focus camera on this block when multiple players are in the level',
    13: '13: Disable glyph drawing (Performance hack in Multi Inf. 11)'
}

floor_types = ['None','Button','PlayerButton','FastTravel','Info','DemoEnd','Break','Portal','Gallery','Show','Smile',
               'BoxOnly','PlayerOnly']

def imgui_label_left(lbl):
    imgui.begin_group();
    imgui.core.push_style_var(imgui.STYLE_ITEM_SPACING,(0,0))
    imgui.core.dummy(0,3); imgui.text(lbl);
    imgui.core.pop_style_var()
    imgui.end_group(); imgui.same_line()


GLUE_UP = 1
GLUE_DOWN = 2
GLUE_LEFT = 4
GLUE_RIGHT = 8
GLUE_FLOOR = 16

def imgui_glue_editor(obj):
    if not hasattr(obj, 'glue'):
        obj.glue = 0
    imgui.text("Glue:")
    imgui.same_line()

    if type(obj).__name__ == "Floor":
        imgui.push_id("glueF")
        c, v = imgui.checkbox("Sticky", obj.glue & GLUE_FLOOR)
        if c: obj.glue = (obj.glue | GLUE_FLOOR) if v else (obj.glue & ~GLUE_FLOOR)
        imgui.pop_id()
    else:
        imgui.push_id("glueU")
        c, v = imgui.checkbox("U", obj.glue & GLUE_UP)
        if c: obj.glue = (obj.glue | GLUE_UP) if v else (obj.glue & ~GLUE_UP)
        imgui.pop_id()
        imgui.same_line()

        imgui.push_id("glueD")
        c, v = imgui.checkbox("D", obj.glue & GLUE_DOWN)
        if c: obj.glue = (obj.glue | GLUE_DOWN) if v else (obj.glue & ~GLUE_DOWN)
        imgui.pop_id()
        imgui.same_line()

        imgui.push_id("glueL")
        c, v = imgui.checkbox("L", obj.glue & GLUE_LEFT)
        if c: obj.glue = (obj.glue | GLUE_LEFT) if v else (obj.glue & ~GLUE_LEFT)
        imgui.pop_id()
        imgui.same_line()

        imgui.push_id("glueR")
        c, v = imgui.checkbox("R", obj.glue & GLUE_RIGHT)
        if c: obj.glue = (obj.glue | GLUE_RIGHT) if v else (obj.glue & ~GLUE_RIGHT)
        imgui.pop_id()

def glue_string_inline(glue_val):
    """For blocks/walls/refs: returns ' !GUD' or ''"""
    if not glue_val or glue_val == 0: return ""
    s = " !G"
    if glue_val & GLUE_UP: s += "U"
    if glue_val & GLUE_DOWN: s += "D"
    if glue_val & GLUE_LEFT: s += "L"
    if glue_val & GLUE_RIGHT: s += "R"
    return s

def glue_string_floor(glue_val, x, y, indent):
    """For floors: returns '\n\t\t!G X Y' or ''"""
    if not glue_val or glue_val == 0: return ""
    return "\n" + "\t"*indent + f"!G {x} {y}"

def parse_glue_tag(tag):
    """Parse a !G tag string and return a glue bitmask."""
    if not tag: return 0
    if tag.startswith("!G"):
        tag = tag[2:]
    flags = 0
    if not tag:
        flags |= GLUE_FLOOR
    else:
        for char in tag:
            if char == 'U': flags |= GLUE_UP
            elif char == 'D': flags |= GLUE_DOWN
            elif char == 'L': flags |= GLUE_LEFT
            elif char == 'R': flags |= GLUE_RIGHT
    return flags


ONEWAY_MARKERS = ('BoxOnly', 'PlayerOnly')

def parse_oneway_tag(tag):
    """Parse a !O tag string ('!OP', '!OB') and return 'P', 'B' or ''."""
    if not tag: return ""
    clean = tag[2:] if tag.startswith("!O") else tag
    for char in clean.upper():
        if char in ('P', 'B'):
            return char
    return ""

def oneway_letter(obj):
    letter = getattr(obj, 'oneway', '')
    return letter if letter in ('P', 'B') else ""

def oneway_string_inline(obj):
    """For blocks/walls/refs/real floors: returns ' !OP' / ' !OB' or ''."""
    letter = oneway_letter(obj)
    return f" !O{letter}" if letter else ""

def imgui_oneway_editor(obj):
    if not hasattr(obj, 'oneway'):
        obj.oneway = ''
    imgui.text("OneWay:")
    imgui.same_line()
    imgui.push_id("owP")
    c, v = imgui.checkbox("Players", obj.oneway == 'P')
    if c: obj.oneway = 'P' if v else ''
    imgui.pop_id()
    imgui.same_line()
    imgui.push_id("owB")
    c, v = imgui.checkbox("Boxes", obj.oneway == 'B')
    if c: obj.oneway = 'B' if v else ''
    imgui.pop_id()


CONVEYOR_DIRS = ('U', 'D', 'L', 'R')

def parse_conveyor_tag(tag):
    """Parse a !C tag ('!CU', '!CD', ...) and return 'U'/'D'/'L'/'R' or ''.
    Mirrors the game's ConveyorData.ParseTag (first direction char wins)."""
    if not tag: return ""
    clean = tag[2:] if tag.startswith("!C") else tag
    for char in clean.upper():
        if char in CONVEYOR_DIRS:
            return char
    return ""

def parse_conveyor_link(tag):
    """The button link glued onto a !C tag, mirroring the game's
    ConveyorData.ParseLink: the FIRST digit run is the button-gate LinkId,
    'I' marks inverse and 'A' marks all/require-all (case-insensitive).
    Returns {"id", "inverse", "all"} or None when the tag carries no digits -
    a plain direction tag has no link and clears a previous one."""
    if not tag: return None
    up = tag.upper()
    m = re.search(r"\d+", up)
    if not m: return None
    return {"id": int(m.group(0)), "inverse": "I" in up, "all": "A" in up}

def conveyor_link_tag(link):
    """The link payload glued onto a direction tag (game BuildTag parity):
    '7' / '7I' / '7A' / '7IA', or '' when there is no link."""
    if not link: return ""
    return str(int(link["id"])) + ("I" if link.get("inverse") else "") + ("A" if link.get("all") else "")

def conveyor_letter(obj):
    letter = getattr(obj, 'conveyor', '')
    return letter if letter in CONVEYOR_DIRS else ""

def conveyor_string_inline(obj):
    """For real floors: ' !CU' / ' !CR7IA' / '' - the link payload rides IN
    the token, exactly like the game's compact inline tags."""
    letter = conveyor_letter(obj)
    if not letter: return ""
    return f" !C{letter}{conveyor_link_tag(getattr(obj, 'conveyor_link', None))}"

def conveyor_string_floor(direction, link, x, y, indent):
    """For markers / type-None holders: returns '\\n\\t*indent!C X Y TAG' or
    '' - ONE payload token (the game's standalone branch forwards args[3]
    only, so direction and link glue into it)."""
    if direction not in CONVEYOR_DIRS: return ""
    return "\n" + "\t"*indent + f"!C {int(x)} {int(y)} {direction}{conveyor_link_tag(link)}"

def imgui_conveyor_link_widgets(obj):
    """Button-link row for a conveyor tile: a LINKED conveyor only runs
    while its Link ID's gate condition holds (game ConveyorData.IsOn ->
    GateData.LinkOn(id, inverse, all) over the id's button roots)."""
    link = getattr(obj, 'conveyor_link', None)
    changed, value = imgui.checkbox("Button Link", link is not None)
    if imgui.is_item_hovered():
        imgui.set_tooltip("A linked conveyor runs while its Link ID's gate\ncondition holds (All = every hard button of that id\npressed, box RequireAll semantics; Inverse flips it)")
    if changed:
        obj.conveyor_link = {"id": 0, "inverse": False, "all": False} if value else None
        link = obj.conveyor_link
    if link is None:
        return
    changed, value = imgui.input_int("Link ID", link["id"])
    if changed: link["id"] = value
    imgui.same_line()
    changed, value = imgui.checkbox("Inverse", link["inverse"])
    if changed: link["inverse"] = value
    imgui.same_line()
    changed, value = imgui.checkbox("All", link["all"])
    if changed: link["all"] = value

def imgui_conveyor_editor(obj):
    """ONE direction per tile: picking an arrow replaces the previous one;
    clicking the active arrow again clears the conveyor AND its link (a
    direction-less link is not representable in a !C tag)."""
    if not hasattr(obj, 'conveyor'):
        obj.conveyor = ''
    if not hasattr(obj, 'conveyor_link'):
        obj.conveyor_link = None
    imgui.text("Conveyor:")
    imgui.same_line()
    for i, d in enumerate(CONVEYOR_DIRS):
        if i: imgui.same_line()
        imgui.push_id("cv" + d)
        c, v = imgui.checkbox(d, obj.conveyor == d)
        if c:
            obj.conveyor = d if v else ''
            if not obj.conveyor:
                obj.conveyor_link = None
        imgui.pop_id()
    if obj.conveyor:
        imgui_conveyor_link_widgets(obj)

def draw_conveyor(draw_list, x, y, width, height, direction, rgb=None):
    """The game's ConveyorArrow: a FILLED shaft + head arrow at 62% of the
    tile (SizeFrac, 64-unit glyph - shaft box (10,26)-(38,38), head
    triangle (34,14)(34,50)(57,32)), alpha 0.55 when on, white unless a
    linked button tints it (game ConveyorDataPatch.TintAt). The head is
    sliced into filled rects because the imgui binding has no triangle
    fill."""
    if direction not in CONVEYOR_DIRS:
        return
    if rgb is None:
        rgb = (1.0, 1.0, 1.0)
    color = imgui.get_color_u32_rgba(rgb[0], rgb[1], rgb[2], 0.55)
    size = min(width, height) * 0.62
    cx, cy = x + width/2, y + height/2
    if direction == 'L':
        tf = lambda u, v: (1-u, v)
    elif direction == 'U':
        tf = lambda u, v: (v, 1-u)
    elif direction == 'D':
        tf = lambda u, v: (v, u)
    else:
        tf = lambda u, v: (u, v)

    def P(u, v):
        fu, fv = tf(u, v)
        return (cx + (fu - 0.5) * size, cy + (fv - 0.5) * size)

    ax0, ay0 = P(10/64, 26/64)
    ax1, ay1 = P(38/64, 38/64)
    draw_list.add_rect_filled(min(ax0, ax1), min(ay0, ay1), max(ax0, ax1), max(ay0, ay1), color)
    steps = 5
    for i in range(steps):
        f = (i + 0.5) / steps
        hx0 = (34 + (57 - 34) * i / steps) / 64
        hx1 = (34 + (57 - 34) * (i + 1) / steps) / 64
        hh = (18 / 64.0) * (1.0 - f)
        bx0, by0 = P(hx0, 0.5 - hh)
        bx1, by1 = P(hx1, 0.5 + hh)
        draw_list.add_rect_filled(min(bx0, bx1), min(by0, by1), max(bx0, bx1), max(by0, by1), color)


GLUE_RGB = (0.2, 1.0, 0.35)

def draw_floor_glue(draw_list, x, y, width, height):
    """Floor glue exactly as the game's GlueShapes.Draw draws GlueDir.Floor:
    a green square frame around the whole tile edge (OutlineThickness 0.07,
    GlueColor 0.2/1/0.35 at alpha 0.8)."""
    side = min(width, height)
    if side <= 0:
        return
    color = imgui.get_color_u32_rgba(GLUE_RGB[0], GLUE_RGB[1], GLUE_RGB[2], 0.8)
    o = max(side * 0.07, 1.0)
    draw_list.add_rect_filled(x, y, x + width, y + o, color)
    draw_list.add_rect_filled(x, y + height - o, x + width, y + height, color)
    draw_list.add_rect_filled(x, y + o, x + o, y + height - o, color)
    draw_list.add_rect_filled(x + width - o, y + o, x + width, y + height - o, color)

def draw_glue_edges(draw_list, x, y, width, height, glue):
    """Directional glue exactly as the game's GlueShapes.Draw: green edge
    strips (FaceThickness 0.1, same GlueColor at 0.8); left/right strips
    stop at the up/down strips so corners do not double up."""
    if not glue:
        return
    color = imgui.get_color_u32_rgba(GLUE_RGB[0], GLUE_RGB[1], GLUE_RGB[2], 0.8)
    t = max(min(width, height) * 0.10, 1.0)
    up = glue & GLUE_UP
    down = glue & GLUE_DOWN
    if up:
        draw_list.add_rect_filled(x, y, x + width, y + t, color)
    if down:
        draw_list.add_rect_filled(x, y + height - t, x + width, y + height, color)
    sy0 = y + (t if up else 0)
    sy1 = y + height - (t if down else 0)
    if sy1 > sy0:
        if glue & GLUE_LEFT:
            draw_list.add_rect_filled(x, sy0, x + t, sy1, color)
        if glue & GLUE_RIGHT:
            draw_list.add_rect_filled(x + width - t, sy0, x + width, sy1, color)

ONEWAY_PLAYER_RGB = (0.25, 0.85, 1.0)
ONEWAY_BOX_RGB = (1.0, 0.55, 0.15)
ONEWAY_BOTH_RGB = (0.75, 0.45, 1.0)

def oneway_rgb(oneway):
    """The game's OneWayShapes.ColorOf: players-only = the player color
    (the game smooths the live player block's hue; the editor uses the
    fallback cyan), boxes-only = orange, both = purple."""
    if oneway == "B":
        return ONEWAY_BOX_RGB
    if oneway == "PB":
        return ONEWAY_BOTH_RGB
    return ONEWAY_PLAYER_RGB

def draw_oneway_gate(draw_list, x, y, width, height, oneway, reference=False):
    """The game's OneWayShapes.Outline: a colored square frame plus a faint
    wash - Floor style (thickness 0.04, outline 0.7, fill 0.2) on floor
    tiles, Reference style (0.03, 0.4, 0.1) on walls/blocks/refs - and the
    eyes in the gate color at the outline alpha on players-only gates
    (OneWayEyesTex)."""
    if oneway not in ("P", "B", "PB"):
        return
    r, g, b = oneway_rgb(oneway)
    outline_a = 0.4 if reference else 0.7
    fill_a = 0.1 if reference else 0.2
    thickness = 0.03 if reference else 0.04
    t = max(min(width, height) * thickness, 1.0)
    outline = imgui.get_color_u32_rgba(r, g, b, outline_a)
    draw_list.add_rect_filled(x, y, x + width, y + t, outline)
    draw_list.add_rect_filled(x, y + height - t, x + width, y + height, outline)
    draw_list.add_rect_filled(x, y + t, x + t, y + height - t, outline)
    draw_list.add_rect_filled(x + width - t, y + t, x + width, y + height - t, outline)
    draw_list.add_rect_filled(x + t, y + t, x + width - t, y + height - t,
                              imgui.get_color_u32_rgba(r, g, b, fill_a))
    if "P" in oneway:
        draw_eyes(draw_list, x + width/10, y + height/10, width * 8/10, height * 8/10,
                  True, outline, blink_offset=((time.time())*-7.12+1))


GATE_COPY_DIRS = ((1, 0), (-1, 0), (0, 1), (0, -1))

GATE_DEFAULT_HSV = (0.55, 0.85, 1.0)
GATE_DANGLING_RGB = (0.72, 0.72, 0.78)

def default_gate_button():
    return {"id": 0, "h": GATE_DEFAULT_HSV[0], "s": GATE_DEFAULT_HSV[1], "v": GATE_DEFAULT_HSV[2],
            "inverse": False, "partial": False, "toggle": False}

def default_gate_box():
    return {"id": 0, "inverse": False, "require_all": False}

def _gate_default(kind):
    return default_gate_button() if kind == "BU" else default_gate_box()

def _gate_clamp01(value):
    try:
        value = float(value)
    except (TypeError, ValueError):
        return 0.0
    if value != value:
        return 0.0
    return max(0.0, min(1.0, value))

def parse_gate_tag(tag):
    """Parse a compact '!D' tile tag (' !DBU3IP' / ' !DBO3IR' / ' !DBOC') -
    mirrors the game's GateData.ApplyCompactTag: any 'C' in the flags makes
    the gate CONNECTED (the game checks flags.IndexOf('C'), digits or not),
    and Normalize then wipes the flags off connected tiles while a compact
    tag can never carry H S V - so a C spec is {"copy": True} plus the parsed
    id (kept for the dangling case, overwritten by the root once linked).
    Buttons keep the game's default color here; boxes carry no color at all.
    Returns ('BU'|'BO', spec) or None."""
    if not tag: return None
    body = tag[2:] if tag.startswith("!D") else tag
    if len(body) < 2: return None
    kind = body[:2].upper()
    if kind not in ("BU", "BO"): return None
    digits = 0
    while 2 + digits < len(body) and body[2 + digits].isdigit(): digits += 1
    flags = body[2 + digits:].upper()
    try:
        gate_id = int(body[2:2 + digits]) if digits else 0
    except ValueError:
        gate_id = 0
    if "C" in flags:
        spec = {"copy": True}
        if digits: spec["id"] = gate_id
        return (kind, spec)
    if kind == "BU":
        return ("BU", {"id": gate_id, "h": GATE_DEFAULT_HSV[0], "s": GATE_DEFAULT_HSV[1], "v": GATE_DEFAULT_HSV[2],
                       "inverse": "I" in flags, "partial": "P" in flags, "toggle": "T" in flags})
    return ("BO", {"id": gate_id, "inverse": "I" in flags, "require_all": "R" in flags})

def parse_gate_args(rest):
    """Parse the tail of a standalone '!D X Y <kind> ...' line - mirrors the
    game's ParseButton/ParseBox. An ID token of 'C' marks a live link to the
    adjacent same-kind gate. BUTTONS (BU) wield an optional H S V group
    directly after the id (defaults 0.55/0.85/1, clamped 0..1 with
    V<=0 -> 0.05); GATE BOXES (BO) have no color of their own - their H S V
    tokens are consumed for compatibility with old files and DISCARDED, the
    fill always comes from the linked button. Only single-char flag tokens
    apply; a 'C' token anywhere after the id connects the gate (Normalize
    then wipes the button's I/P/T and the box's I/R; the parsed id and the
    button's H S V survive as the dangling fallback). Returns
    ('BU'|'BO', spec) or None."""
    if not rest: return None
    kind = rest[0].strip().upper()
    if kind not in ("BU", "BO"): return None

    tail = [tok.strip() for tok in rest[1:]]
    copy_mode = bool(tail) and tail[0].upper() == "C"
    if copy_mode:
        tail = tail[1:]

    gate_id = 0
    if not copy_mode and tail:
        try:
            gate_id = int(tail[0])
        except ValueError:
            pass
    payload = tail if copy_mode else tail[1:]
    hsv = []
    for tok in payload[:3]:
        try:
            hsv.append(float(tok))
        except ValueError:
            break
    flags_tail = payload[len(hsv):]

    if kind == "BU":
        copy_flag = False
        if not copy_mode:
            spec = {"id": gate_id, "h": GATE_DEFAULT_HSV[0], "s": GATE_DEFAULT_HSV[1], "v": GATE_DEFAULT_HSV[2],
                    "inverse": False, "partial": False, "toggle": False}
            if len(hsv) > 0:
                spec["h"] = _gate_clamp01(hsv[0])
            if len(hsv) > 1:
                spec["s"] = _gate_clamp01(hsv[1])
            if len(hsv) > 2:
                brightness = _gate_clamp01(hsv[2])
                spec["v"] = 0.05 if brightness <= 0.0 else brightness
            for tok in flags_tail:
                flag = tok.upper()
                if len(flag) == 1:
                    if flag == "I": spec["inverse"] = True
                    elif flag == "P": spec["partial"] = True
                    elif flag == "T": spec["toggle"] = True
                    elif flag == "C": copy_flag = True
            if copy_flag:
                out = {"copy": True, "id": gate_id}
                _gate_copy_hsv(out, hsv)
                return ("BU", out)
            return ("BU", spec)
        out = {"copy": True}
        _gate_copy_hsv(out, hsv)
        return ("BU", out)

    copy_flag = copy_mode
    if not copy_mode:
        for tok in flags_tail:
            if tok.upper() == "C" and len(tok) == 1:
                copy_flag = True
    if copy_flag:
        if copy_mode:
            return ("BO", {"copy": True})
        return ("BO", {"copy": True, "id": gate_id})
    spec = {"id": gate_id, "inverse": False, "require_all": False}
    for tok in flags_tail:
        flag = tok.upper()
        if len(flag) == 1:
            if flag == "I": spec["inverse"] = True
            elif flag == "R": spec["require_all"] = True
    return ("BO", spec)

def _gate_copy_hsv(spec, hsv):
    """Store a parsed H S V prefix on a connected spec as the dangling
    fallback (game parity: CopyFrom overwrites all three once a root is
    found, so only the parsed keys matter)."""
    if len(hsv) > 0: spec["h"] = _gate_clamp01(hsv[0])
    if len(hsv) > 1: spec["s"] = _gate_clamp01(hsv[1])
    if len(hsv) > 2:
        brightness = _gate_clamp01(hsv[2])
        spec["v"] = 0.05 if brightness <= 0.0 else brightness

def gate_tile_at(parent, x, y, kind):
    """The gate carrier of one kind the claim map sees on a tile: the first
    child carrying this kind's spec (one gate of a kind per tile - the
    game's (Level, x, y) dictionary key), or None."""
    attr = "gate_button" if kind == "BU" else "gate_box"
    for child in parent.get_children(x, y):
        if getattr(child, attr, None):
            return child
    return None

def gate_claim_map(parent, kind):
    """The game's GateData.ResolveGroups, mirrored on one block's grid: roots
    (non-C gates of this kind) are queued in children order (= file order),
    then claim every connected tile they reach first (right, left, up, down;
    one gate per tile). Returns {id(floor): root_floor} for the claimed C
    tiles - a connected tile no root reaches (or that only chains through
    other Cs) stays absent, exactly the game's Root == null dangling case.
    Cached on the parent with a fingerprint of the gate tiles (object id,
    tile, connected bit); root property edits need no invalidation because
    the map stores live floor objects, never value copies."""
    attr = "gate_button" if kind == "BU" else "gate_box"
    tiles = []
    for child in getattr(parent, "children", []) or []:
        if getattr(child, attr, None):
            tiles.append(child)
    fingerprint = tuple((id(f), f.x, f.y, bool(getattr(f, attr).get("copy"))) for f in tiles)
    cache = getattr(parent, "_gate_claim_cache", None)
    if cache is not None and cache[0] == kind and cache[1] == fingerprint:
        return cache[2]
    claimed = {}
    queue = []
    for f in tiles:
        if not getattr(f, attr).get("copy"):
            claimed[id(f)] = f
            queue.append(f)
    head = 0
    while head < len(queue):
        current = queue[head]
        head += 1
        root = claimed[id(current)]
        for dx, dy in GATE_COPY_DIRS:
            neighbor = gate_tile_at(parent, current.x + dx, current.y + dy, kind)
            if neighbor is None:
                continue
            if getattr(neighbor, attr).get("copy") and id(neighbor) not in claimed:
                claimed[id(neighbor)] = root
                queue.append(neighbor)
    setattr(parent, "_gate_claim_cache", (kind, fingerprint, claimed))
    return claimed

def gate_spec_root(floor, kind):
    """The root floor a connected gate copies from (game: tile.Root), or None
    for a plain gate or a dangling C."""
    attr = "gate_button" if kind == "BU" else "gate_box"
    spec = getattr(floor, attr, None)
    if spec is None or not spec.get("copy"):
        return None
    parent = getattr(floor, "parent", None)
    if parent is None:
        return None
    return gate_claim_map(parent, kind).get(id(floor))

def gate_effective_spec(floor, kind):
    """The full concrete properties a gate shows right now - the game's
    CopyFrom semantics. A plain spec returns itself; a linked C returns its
    ROOT's spec unchanged (the root's id/color/flags always win, whatever the
    C line carried); a dangling C falls back to the defaults plus its own
    parsed keys (id / H S V)."""
    attr = "gate_button" if kind == "BU" else "gate_box"
    spec = getattr(floor, attr, None)
    if spec is None:
        return None
    if not spec.get("copy"):
        return dict(spec)
    root = gate_spec_root(floor, kind)
    if root is not None:
        return dict(getattr(root, attr))
    eff = _gate_default(kind)
    eff.update({k: v for k, v in spec.items() if k != "copy"})
    return eff

def gate_tile_root(floor, kind):
    """The identity a gate tile draws and links through: the floor itself for
    a plain gate, its claimed root for a connected (C) gate (game:
    tile.Root), None for a non-gate or a dangling C (the game skips
    Root == null tiles when drawing)."""
    attr = "gate_button" if kind == "BU" else "gate_box"
    spec = getattr(floor, attr, None)
    if spec is None:
        return None
    if not spec.get("copy"):
        return floor
    return gate_spec_root(floor, kind)

def gate_root_groups(block, kind):
    """This block's gate tiles of one kind grouped by root for the link
    rendering (game GateSums / ButtonSums): [(root, [tiles...])] in file
    order - plain gates are their own roots, connected tiles join their
    root's group, dangling Cs are left out (game EnsureFresh skips
    Root == null tiles)."""
    groups = {}
    order = []
    for child in getattr(block, "children", []) or []:
        root = gate_tile_root(child, kind)
        if root is None:
            continue
        key = id(root)
        if key not in groups:
            groups[key] = (root, [])
            order.append(key)
        groups[key][1].append(child)
    return [groups[key] for key in order]

def gate_link_pairs(block):
    """The block-local box->button link lines (game GateDraw.Links): every
    BO root group draws to each BU root group whose EFFECTIVE LinkId equals
    the box root's id. Returns [(box_root, box_tiles, button_root,
    button_tiles)] - one button group feeds every box group it matches, and
    groups never pair across kinds (cross-type) or across blocks."""
    buttons = [(root, tiles, getattr(root, "gate_button")["id"])
               for root, tiles in gate_root_groups(block, "BU")]
    pairs = []
    for root, tiles in gate_root_groups(block, "BO"):
        box_id = getattr(root, "gate_box")["id"]
        for btn_root, btn_tiles, btn_id in buttons:
            if btn_id == box_id:
                pairs.append((root, tiles, btn_root, btn_tiles))
    return pairs

def gate_button_flag_string(button):
    return (("I" if button.get("inverse") else "") + ("P" if button.get("partial") else "")
            + ("T" if button.get("toggle") else ""))

def gate_box_flag_string(box):
    return ("I" if box.get("inverse") else "") + ("R" if box.get("require_all") else "")

def _gate_num(value):
    return f"{value:g}"

def _button_hsv_default(button):
    return ((button.get("h", GATE_DEFAULT_HSV[0]), button.get("s", GATE_DEFAULT_HSV[1]),
             button.get("v", GATE_DEFAULT_HSV[2])) == GATE_DEFAULT_HSV)

def _gate_hsv_fallback_prefix(spec):
    """' H'/' H S'/' H S V' - only the keys a C spec actually parsed, saved
    verbatim like the old box C lines (the game reads up to three floats
    after the C token as the dangling fallback)."""
    keys = [k for k in ("h", "s", "v") if k in spec]
    if not keys:
        return ""
    return " " + " ".join(_gate_num(spec[k]) for k in keys)

def gate_button_standalone(button, x, y, indent):
    """Standalone '!D ... BU' line. A PLAIN button prints its H S V only
    when it differs from the game's defaults (with the defaults it rides a
    compact inline tag, which cannot carry a color). A CONNECTED button
    prints the C token plus its dangling fallback: the id as a trailing C
    flag token when it has one, then the parsed H S V prefix."""
    if button.get("copy"):
        if "id" in button:
            return ("\n" + "\t"*indent
                    + f"!D {int(x)} {int(y)} BU {int(button['id'])}{_gate_hsv_fallback_prefix(button)} C")
        return ("\n" + "\t"*indent
                + f"!D {int(x)} {int(y)} BU C{_gate_hsv_fallback_prefix(button)}")
    flags = gate_button_flag_string(button)
    tail = (" " + " ".join(flags)) if flags else ""
    hsv = "" if _button_hsv_default(button) else (" " + " ".join(
        _gate_num(button.get(k, d)) for k, d in zip(("h", "s", "v"), GATE_DEFAULT_HSV)))
    return ("\n" + "\t"*indent
            + f"!D {int(x)} {int(y)} BU {int(button['id'])}{hsv}{tail}")

def gate_box_standalone(box, x, y, indent):
    """Standalone '!D ... BO' line - a box has NO color of its own (the fill
    is always the linked button's tint), so old H S V tokens never re-save
    and only id + flags print. A connected box prints the C token with its
    parsed id fallback as a trailing C flag."""
    if box.get("copy"):
        if "id" in box:
            return "\n" + "\t"*indent + f"!D {int(x)} {int(y)} BO {int(box['id'])} C"
        return "\n" + "\t"*indent + f"!D {int(x)} {int(y)} BO C"
    flags = gate_box_flag_string(box)
    tail = (" " + " ".join(flags)) if flags else ""
    return "\n" + "\t"*indent + f"!D {int(x)} {int(y)} BO {int(box['id'])}{tail}"

def gate_string_inline(obj):
    """Compact ' !D...' tags for an object's own line: the button only fits
    with the game's DEFAULT H S V (compact tags cannot carry a color), the
    box always fits now that it has no color of its own. Connected gates
    never ride inline - they save as real C lines in their block's C section."""
    text = ""
    button = getattr(obj, "gate_button", None)
    if button and not button.get("copy") and _button_hsv_default(button):
        text += f" !DBU{int(button['id'])}{gate_button_flag_string(button)}"
    box = getattr(obj, "gate_box", None)
    if box and not box.get("copy"):
        text += f" !DBO{int(box['id'])}{gate_box_flag_string(box)}"
    return text

def gate_string_extra(obj, x, y, indent):
    """Standalone '!D' line(s) a REAL carrier must emit outside its own
    line: a button with a custom color (the compact tag cannot carry H S V).
    Connected gates save in the block's C section instead."""
    button = getattr(obj, "gate_button", None)
    if not button or button.get("copy") or _button_hsv_default(button):
        return ""
    return gate_button_standalone(button, x, y, indent)

def gate_string_all(obj, x, y, indent):
    """Full standalone emission for OneWay markers / type-None holders -
    their own line is not a Floor line, so both kinds ride standalone
    '!D' lines. Connected gates save in the block's C section instead."""
    text = ""
    button = getattr(obj, "gate_button", None)
    if button and not button.get("copy"):
        text += gate_button_standalone(button, x, y, indent)
    box = getattr(obj, "gate_box", None)
    if box and not box.get("copy"):
        text += gate_box_standalone(box, x, y, indent)
    return text

def gate_copy_lines(block, indent):
    """The block's C section: one standalone '!D X Y <kind> C ...' line per
    connected gate, emitted AFTER all children so every concrete gate line
    (including each C's root) precedes them. The game's resolution is
    position-independent (BFS at flush time), so the section is grouped by
    root purely for readability: root's file position first, then file
    order, dangling Cs last. A connected BUTTON's parsed H S V fallback
    prefix re-saves verbatim; boxes carry no color, so their C lines are
    bare (id fallback when they parsed one)."""
    order = {id(child): i for i, child in enumerate(block.children)}
    entries = []
    for child in block.children:
        if not (0 <= child.x < block.width and 0 <= child.y < block.height):
            continue
        if getattr(child, "gate_button", None) and child.gate_button.get("copy"):
            entries.append((child, "BU"))
        if getattr(child, "gate_box", None) and child.gate_box.get("copy"):
            entries.append((child, "BO"))
    def root_rank(entry):
        root = gate_spec_root(entry[0], entry[1])
        return order.get(id(root), len(order)) if root is not None else len(order)
    entries.sort(key=root_rank)
    text = ""
    for floor, kind in entries:
        if kind == "BU":
            text += gate_button_standalone(floor.gate_button, floor.x, floor.y, indent)
        else:
            text += gate_box_standalone(floor.gate_box, floor.x, floor.y, indent)
    return text

def _gate_level_of(floor):
    """The Level a gate tile lives in (the game keys GateData by (Level, x, y)
    but EvaluateOpen matches LinkIds across Levels, so button color lookups
    must span the whole level tree)."""
    parent = getattr(floor, "parent", None)
    if parent is None:
        return None
    return getattr(parent, "level", None)

def _gate_all_blocks(level):
    """Every block in the level tree, depth-first from the top-level blocks
    (only blocks carry children, so a hasattr test avoids the Block import
    cycle); the seen-set makes self-nesting safe."""
    seen = set()
    stack = list(getattr(level, "blocks", {}).values()) if level is not None else []
    while stack:
        block = stack.pop()
        if id(block) in seen:
            continue
        seen.add(id(block))
        yield block
        for child in getattr(block, "children", []) or []:
            if hasattr(child, "children"):
                stack.append(child)

def gate_link_tint(level, link_id):
    """The color a LinkId renders in (game GateData.LinkTints, built in
    EnsureResolved): the FIRST button root in file order carrying this id,
    searched across the whole level tree - BUTTONS wield the H S V now, so
    gates and conveyors only COPY the button color. None when no button
    carries the id (the game falls back to its UnlinkedTint gray for boxes
    and to plain white for conveyors)."""
    for block in _gate_all_blocks(level):
        for child in getattr(block, "children", []) or []:
            spec = getattr(child, "gate_button", None)
            if not spec:
                continue
            if spec.get("copy") and gate_spec_root(child, "BU") is None:
                continue
            eff = gate_effective_spec(child, "BU")
            if eff["id"] == link_id:
                return colorsys.hsv_to_rgb(eff["h"], eff["s"], eff["v"])
    return None

def gate_linked_rgb(level, link_id):
    """A gate box / gate link line takes the color of its Link ID's first
    button root level-wide (game TintFor); the fallback gray equals the
    game's UnlinkedTint (0.72, 0.72, 0.78) for ids no button carries."""
    return gate_link_tint(level, link_id) or GATE_DANGLING_RGB

def draw_gate_button(draw_list, x, y, width, height, rgb):
    """Unpressed gate button exactly as the game's ButtonMarker: a ring,
    outer 15/32 and inner 9/32 of the half-tile (GateTex radii), in the
    button's link tint at alpha 0.8."""
    r, g, b = rgb
    color = imgui.get_color_u32_rgba(r, g, b, 0.8)
    side = min(width, height)
    outer = side / 2 * (15.0 / 32.0)
    inner = side / 2 * (9.0 / 32.0)
    draw_list.add_circle(x + width/2, y + height/2, outer, color,
                         num_segments=max(side//6, 8), thickness=max(outer - inner, 1.0))

def draw_gate_box(draw_list, x, y, width, height, rgb):
    """Closed gate box exactly as the game's BoxArt: the whole tile filled
    with the linked button's tint (TintFor -> LinkTints) at full alpha; the
    open state fades to 0.22 in-game but boxes start closed."""
    r, g, b = rgb
    draw_list.add_rect_filled(x, y, x + width, y + height, imgui.get_color_u32_rgba(r, g, b, 1.0))

def gate_button_draw_rgb(floor):
    """Button ring color: the button's OWN H S V (the game update moved the
    color to the buttons) via the gate's EFFECTIVE spec, so a connected (C)
    button follows its root's color. None without a spec."""
    spec = getattr(floor, "gate_button", None)
    if not spec:
        return None
    eff = gate_effective_spec(floor, "BU")
    return colorsys.hsv_to_rgb(eff["h"], eff["s"], eff["v"])

def gate_box_draw_rgb(floor):
    """Gate box fill color: the LINKED BUTTON's color via the box's
    EFFECTIVE id (game TintFor -> LinkTints), searched level-wide so
    cross-block links color too - the box has no color of its own. A
    dangling C box draws the editor's gray indicator (the game skips
    Root == null boxes entirely)."""
    spec = getattr(floor, "gate_box", None)
    if not spec:
        return None
    if spec.get("copy") and gate_spec_root(floor, "BO") is None:
        return GATE_DANGLING_RGB
    eff = gate_effective_spec(floor, "BO")
    return gate_linked_rgb(_gate_level_of(floor), eff["id"])

def conveyor_draw_rgb(floor):
    """A LINKED conveyor takes the color of its Link ID's first button root
    (game ConveyorData.TintAt -> GateData.TryGetLinkTint); None (white)
    when the conveyor has no link or no button carries that id."""
    link = getattr(floor, "conveyor_link", None)
    if not link:
        return None
    return gate_link_tint(_gate_level_of(floor), int(link["id"]))

def imgui_gate_button_widgets(obj):
    button = obj.gate_button
    linked = bool(button.get("copy"))
    changed, value = imgui.checkbox("Connected (C)", linked)
    if changed:
        obj.gate_button = {"copy": True} if value else gate_effective_spec(obj, "BU")
        button = obj.gate_button
        linked = value
    if linked:
        root = gate_spec_root(obj, "BU")
        if root is None:
            imgui.text("No adjacent BU yet")
        else:
            imgui.text(f"ID: {int(root.gate_button['id'])} (linked)")
        imgui.same_line()
        if imgui.button("Remove"):
            obj.gate_button = None
        return
    changed, value = imgui.input_int("ID", button["id"])
    if changed: button["id"] = value
    changed, value = imgui.input_float("H", button["h"])
    if changed: button["h"] = _gate_clamp01(value)
    changed, value = imgui.input_float("S", button["s"])
    if changed: button["s"] = _gate_clamp01(value)
    changed, value = imgui.input_float("V", button["v"])
    if changed: button["v"] = _gate_clamp01(value)
    changed, value = imgui.checkbox("Inverse", button["inverse"])
    if changed: button["inverse"] = value
    imgui.same_line()
    changed, value = imgui.checkbox("Partial", button["partial"])
    if changed: button["partial"] = value
    imgui.same_line()
    changed, value = imgui.checkbox("Toggle", button["toggle"])
    if changed: button["toggle"] = value
    if imgui.is_item_hovered():
        imgui.set_tooltip("A toggle button latches its press on/off\nwith each press (game 'T' flag)")
    imgui.same_line()
    if imgui.button("Remove"):
        obj.gate_button = None

def imgui_gate_box_widgets(obj):
    box = obj.gate_box
    linked = bool(box.get("copy"))
    changed, value = imgui.checkbox("Connected (C)", linked)
    if changed:
        obj.gate_box = {"copy": True} if value else gate_effective_spec(obj, "BO")
        box = obj.gate_box
        linked = value
    if linked:
        root = gate_spec_root(obj, "BO")
        if root is None:
            imgui.text("No adjacent BO yet")
        else:
            imgui.text(f"ID: {int(root.gate_box['id'])} (linked)")
        imgui.same_line()
        if imgui.button("Remove"):
            obj.gate_box = None
        return
    changed, value = imgui.input_int("ID", box["id"])
    if changed: box["id"] = value
    rgb = gate_box_draw_rgb(obj)
    if rgb is not None:
        r, g, b = rgb
        imgui.push_style_color(imgui.COLOR_TEXT, r, g, b, 1.0)
        imgui.text(f"Color: the ID {int(box['id'])} button's")
        imgui.pop_style_color(1)
    else:
        imgui.text("Color: no button with this ID (gray)")
    changed, value = imgui.checkbox("Inverse", box["inverse"])
    if changed: box["inverse"] = value
    imgui.same_line()
    changed, value = imgui.checkbox("Require All", box["require_all"])
    if changed: box["require_all"] = value
    imgui.same_line()
    if imgui.button("Remove"):
        obj.gate_box = None

def imgui_gate_editor(obj):
    if not hasattr(obj, "gate_button"): obj.gate_button = None
    if not hasattr(obj, "gate_box"): obj.gate_box = None
    imgui.text("Button Gate:")
    imgui.same_line()
    imgui.push_id("gateBU")
    if obj.gate_button is None:
        if imgui.button("Add"):
            obj.gate_button = default_gate_button()
    else:
        imgui_gate_button_widgets(obj)
    imgui.pop_id()
    imgui.text("Gate Box:")
    imgui.same_line()
    imgui.push_id("gateBO")
    if obj.gate_box is None:
        if imgui.button("Add"):
            obj.gate_box = default_gate_box()
    else:
        imgui_gate_box_widgets(obj)
    imgui.pop_id()


PORTAL_DEFAULT_SV = (0.6, 0.9)

def default_portal():
    return {"link": 0, "h": None, "s": None, "v": None, "order": None}

def parse_portal_args(rest):
    """Parse the tail of a standalone '!P X Y ...' line: LINK first, then an
    OPTIONAL HSV group (exactly three 0..1 floats - a partial group is a
    hand-edit error and is dropped), then an OPTIONAL ORDER int (the
    portal's cycle position in its LINK channel). A single trailing int
    with no HSV is an ORDER ('!P 1 1 4 2'). Returns the spec dict, or None
    without a parsable LINK."""
    if not rest: return None
    tokens = [tok.strip() for tok in rest if tok.strip()]
    if not tokens: return None
    spec = default_portal()
    try:
        spec["link"] = int(tokens[0])
    except ValueError:
        return None
    tail = tokens[1:]
    if len(tail) in (3, 4):
        try:
            h = float(tail[0]); s = float(tail[1]); v = float(tail[2])
        except ValueError:
            return spec
        spec["h"] = _gate_clamp01(h)
        spec["s"] = _gate_clamp01(s)
        brightness = _gate_clamp01(v)
        spec["v"] = 0.05 if brightness <= 0.0 else brightness
        tail = tail[3:]
    if len(tail) == 1:
        try:
            spec["order"] = int(tail[0])
        except ValueError:
            pass
    return spec

def portal_has_hsv(portal):
    return portal.get("h") is not None and portal.get("s") is not None and portal.get("v") is not None

def portal_string_standalone(portal, x, y, indent):
    text = f"!P {int(x)} {int(y)} {int(portal['link'])}"
    if portal_has_hsv(portal):
        text += f" {_gate_num(portal['h'])} {_gate_num(portal['s'])} {_gate_num(portal['v'])}"
    if portal.get("order") is not None:
        text += f" {int(portal['order'])}"
    return "\n" + "\t"*indent + text

def portal_draw_rgb(floor):
    """Portal color exactly as the game parses !P lines: the explicit H S V
    tint when the portal carries one, otherwise hue = link * 0.17 (mod 1)
    with S 0.6 / V 0.9 defaults (PortalDataPatch.TryParse), so same-LINK
    portals render identical and different channels separate. None without
    a spec."""
    spec = getattr(floor, "portal", None)
    if not spec:
        return None
    if portal_has_hsv(spec):
        return colorsys.hsv_to_rgb(spec["h"], spec["s"], spec["v"])
    hue = (int(spec["link"]) * 0.17) % 1.0
    return colorsys.hsv_to_rgb(hue, PORTAL_DEFAULT_SV[0], PORTAL_DEFAULT_SV[1])

def portal_is_linked(floor, level):
    """The game's PortalDataPatch.IsLinked: a portal is linked when its
    channel (link id) carries more than one portal; the editor equivalent
    scans the level's blocks for another floor on the same channel."""
    if not floor.portal:
        return False
    link = floor.portal.get("link")
    if link is None:
        return False
    for block in (level.blocks.values() if level else []):
        for child in block.children:
            if child is floor:
                continue
            portal = getattr(child, "portal", None)
            if portal and portal.get("link") == link:
                return True
    return False

def draw_portal(draw_list, x, y, width, height, rgb, linked=True, phase=0.0):
    """The portal exactly as the game's PortalDraw: a SQUARE ring - outer
    0.88, inner 0.58 of the inset tile - around a 30%-alpha inner fill;
    alpha 0.85 linked / 0.3 unlinked, breathing inset (BaseInset 0.08 +
    PulseInset 0.025 * sin(t * 2.5 + id)); same-channel portals share the
    pulse phase because the id IS the channel."""
    r, g, b = rgb
    a = 0.85 if linked else 0.3
    side = min(width, height)
    pad = max(side * (0.08 + 0.025 * sin(time.time() * 2.5 + phase)), 0.0)
    px0, py0 = x + pad, y + pad
    px1, py1 = x + width - pad, y + height - pad
    if px1 <= px0 or py1 <= py0:
        return
    cx, cy = (px0 + px1) / 2, (py0 + py1) / 2
    hw, hh = (px1 - px0) / 2, (py1 - py0) / 2
    ring = imgui.get_color_u32_rgba(r, g, b, a)
    fill = imgui.get_color_u32_rgba(r, g, b, a * 0.30)
    ix0, ix1 = cx - hw * 0.58, cx + hw * 0.58
    iy0, iy1 = cy - hh * 0.58, cy + hh * 0.58
    ox0, ox1 = cx - hw * 0.88, cx + hw * 0.88
    oy0, oy1 = cy - hh * 0.88, cy + hh * 0.88
    draw_list.add_rect_filled(ix0, iy0, ix1, iy1, fill)
    draw_list.add_rect_filled(ox0, oy0, ox1, iy0, ring)
    draw_list.add_rect_filled(ox0, iy1, ox1, oy1, ring)
    draw_list.add_rect_filled(ox0, iy0, ix0, iy1, ring)
    draw_list.add_rect_filled(ix1, iy0, ox1, iy1, ring)

def portal_chain_pairs(block):
    """The LINK channel cycles as the game chains them: one channel's
    portals sorted by ORDER (unset = slot 0, ties by file order); each
    portal leads to the NEXT portal in the sequence and the last wraps to
    the first - orders 1,2,3 give 1->2, 2->3, 3->1. Returns [(floor,
    dest_floor)] for every portal with a successor in this block; a lone
    portal in a channel has none (no self loop)."""
    file_index = {}
    channels = {}
    for idx, child in enumerate(getattr(block, "children", []) or []):
        spec = getattr(child, "portal", None)
        if not spec:
            continue
        file_index[id(child)] = idx
        channels.setdefault(int(spec["link"]), []).append(child)
    pairs = []
    for floors in channels.values():
        if len(floors) < 2:
            continue
        seq = sorted(floors, key=lambda f: ((f.portal.get("order") or 0), file_index[id(f)]))
        for i, floor in enumerate(seq):
            pairs.append((floor, seq[(i + 1) % len(seq)]))
    return pairs

def portal_chain_dest(floor, block):
    """The tile this portal leads to inside its block's channel cycle (None
    when the channel has no other portal in this block)."""
    for src, dest in portal_chain_pairs(block):
        if src is floor:
            return dest
    return None

def imgui_portal_widgets(obj):
    portal = obj.portal
    changed, value = imgui.input_int("Link ID", portal["link"])
    if changed: portal["link"] = value
    dest = None
    parent = getattr(obj, "parent", None)
    if parent is not None:
        dest = portal_chain_dest(obj, parent)
        if dest is not None:
            imgui.text(f"Leads to: ({int(dest.x)}, {int(dest.y)})")
    changed, value = imgui.checkbox("Custom HSV", portal_has_hsv(portal))
    if changed:
        if value:
            portal["h"], portal["s"], portal["v"] = GATE_DEFAULT_HSV[0], PORTAL_DEFAULT_SV[0], PORTAL_DEFAULT_SV[1]
        else:
            portal["h"] = portal["s"] = portal["v"] = None
    if portal_has_hsv(portal):
        changed, value = imgui.input_float("H", portal["h"])
        if changed: portal["h"] = _gate_clamp01(value)
        changed, value = imgui.input_float("S", portal["s"])
        if changed: portal["s"] = _gate_clamp01(value)
        changed, value = imgui.input_float("V", portal["v"])
        if changed: portal["v"] = _gate_clamp01(value)
    changed, value = imgui.checkbox("Chain Order", portal.get("order") is not None)
    if changed:
        portal["order"] = 1 if value else None
    if portal.get("order") is not None:
        changed, value = imgui.input_int("Order", portal["order"])
        if changed: portal["order"] = value
        if imgui.is_item_hovered():
            imgui.set_tooltip("Cycle position in the Link ID channel:\n1 leads to 2, 2 to 3, ... and the last\nwraps back to 1")
    imgui.same_line()
    if imgui.button("Remove"):
        obj.portal = None

def imgui_portal_editor(obj):
    if not hasattr(obj, "portal"): obj.portal = None
    imgui.text("Portal (!P):")
    imgui.same_line()
    imgui.push_id("portalP")
    if obj.portal is None:
        if imgui.button("Add"):
            obj.portal = default_portal()
    else:
        imgui_portal_widgets(obj)
    imgui.pop_id()
