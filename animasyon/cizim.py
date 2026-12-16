"""Buz Tüccarı animasyonu için çizim motoru (Cairo).

Kalın, hafif titrek siyah konturlu, düz renkli 2D çizgi film görünümü:
- Konturlar her 4 karede bir yeniden "titrer" (el çizimi kaynama etkisi).
- Gradyan yok; gölgeler düz, yarı saydam mavi lekeler.
- Işık hep soldan; gölgeler sağa düşer.
"""
import math

import cairo

W, H, FPS = 1080, 1920, 30
G = {"f": 0}  # o anki kare (titreme için)


def hexc(h, a=1.0):
    h = h.lstrip("#")
    return (int(h[0:2], 16) / 255, int(h[2:4], 16) / 255, int(h[4:6], 16) / 255, a)


INK = hexc("201B2E")
SKY = hexc("F7C3D0")
SKY_HI = hexc("FAD6DF")
GROUND = hexc("EEA6B6")
GROUND_D = hexc("E08CA1")
GROUND_L = hexc("F6C4CF")
WOOD = hexc("F4BCC6")
WOOD_D = hexc("DC8EA0")
WOOD_B = hexc("8FA0EA")
WOOD_BD = hexc("6F82DA")
COB = hexc("3150C8")
COB_D = hexc("22389A")
COB_L = hexc("7E95E6")
EMR = hexc("1E9C6A")
EMR_D = hexc("137352")
GOLD = hexc("F8CB35")
GOLD_D = hexc("D69C17")
GOLD_L = hexc("FFF0A6")
ICE = hexc("BDF1F0")
ICE_D = hexc("80D5DB")
ICE_L = hexc("EBFFFF")
SKIN = hexc("F7C8A8")
SKIN_D = hexc("E6A386")
SKIN_P = hexc("F5AFA4")
CREAM = hexc("FFF3E1")
WHITE = hexc("FFFFFF")
GREY = hexc("8E91A8")
GREY_D = hexc("5E6179")
GREY_L = hexc("C9CBDA")
BLACK = hexc("221D2E")
RED = hexc("E2463B")
MOUTH = hexc("7B1F33")
TONGUE = hexc("F07F8E")
BROWN = hexc("8A5A3F")
BROWN_L = hexc("B47D58")
SNOW = hexc("F5F7FF")
PINE = hexc("273B98")
SHADOW = hexc("6A6CCF", 0.40)
BRASS = hexc("E5AD3E")
BRASS_D = hexc("B9822A")
SWEAT = hexc("A8DDFF")


# ---------------------------------------------------------------- yardımcılar
def clamp(v, a=0.0, b=1.0):
    return max(a, min(b, v))


def prog(t, a, b):
    if b <= a:
        return 1.0 if t >= a else 0.0
    return clamp((t - a) / (b - a))


def ease(p):
    return p * p * (3 - 2 * p)


def ep(t, a, b):
    return ease(prog(t, a, b))


def lerp(a, b, p):
    return a + (b - a) * p


def lerp2(p0, p1, k):
    return (lerp(p0[0], p1[0], k), lerp(p0[1], p1[1], k))


def back_out(p, s=1.7):
    p -= 1
    return p * p * ((s + 1) * p + s) + 1


def _hash(a, b, c):
    n = (a * 374761393 + b * 668265263 + c * 1442695041) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFF) / 32767.5 - 1.0


def rnd(i, k=0):
    """Kareye bağlı olmayan, tekrarlanabilir rastgele sayı [0,1)."""
    return (_hash(i, k, 99991) + 1) / 2


def jit(x, y, k):
    b = G["f"] // 4
    return _hash(int(round(x * 0.6)), int(round(y * 0.6)), b * 7 + k)


def cur_scale(ctx):
    m = ctx.get_matrix()
    return math.hypot(m.xx, m.yx) or 1.0


def wob(ctx, pts, amp):
    if not amp:
        return pts
    a = amp / cur_scale(ctx)
    return [(x + a * jit(x, y, 1), y + a * jit(x, y, 2)) for x, y in pts]


def path(ctx, pts, closed=True, smooth=True):
    n = len(pts)
    ctx.move_to(*pts[0])
    if not smooth or n < 3:
        for p in pts[1:]:
            ctx.line_to(*p)
    else:
        rng = range(n) if closed else range(n - 1)
        for i in rng:
            if closed:
                p0, p1, p2, p3 = pts[(i - 1) % n], pts[i], pts[(i + 1) % n], pts[(i + 2) % n]
            else:
                p0, p1, p2, p3 = pts[max(i - 1, 0)], pts[i], pts[i + 1], pts[min(i + 2, n - 1)]
            c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
            c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
            ctx.curve_to(c1[0], c1[1], c2[0], c2[1], p2[0], p2[1])
    if closed:
        ctx.close_path()


def shape(ctx, pts, fill=None, lw=5.0, stroke=INK, closed=True, smooth=True, amp=1.8):
    p = wob(ctx, pts, amp)
    path(ctx, p, closed, smooth)
    s = cur_scale(ctx)
    if fill is not None:
        ctx.set_source_rgba(*fill)
        if stroke is not None and lw:
            ctx.fill_preserve()
        else:
            ctx.fill()
    if stroke is not None and lw:
        ctx.set_source_rgba(*stroke)
        ctx.set_line_width(lw / s)
        ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.stroke()
    ctx.new_path()


def line(ctx, pts, lw=5.0, color=INK, smooth=True, amp=1.5):
    shape(ctx, pts, None, lw, color, closed=False, smooth=smooth, amp=amp)


def limb(ctx, pts, w, color, ow=5.0, amp=1.4):
    """Kalın 'erişte' uzuv: siyah dış kontur + renkli iç."""
    p = wob(ctx, pts, amp)
    s = cur_scale(ctx)
    ctx.set_line_join(cairo.LINE_JOIN_ROUND)
    ctx.set_line_cap(cairo.LINE_CAP_ROUND)
    for col, width in ((INK, w + 2 * ow / s), (color, w)):
        path(ctx, p, False, True)
        ctx.set_source_rgba(*col)
        ctx.set_line_width(width)
        ctx.stroke()


def ell(cx, cy, rx, ry, n=18, rot=0.0):
    out = []
    for i in range(n):
        a = 2 * math.pi * i / n
        x, y = rx * math.cos(a), ry * math.sin(a)
        out.append((cx + x * math.cos(rot) - y * math.sin(rot), cy + x * math.sin(rot) + y * math.cos(rot)))
    return out


def rectp(x, y, w, h, div=2):
    pts = []
    corners = [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]
    for i in range(4):
        a, b = corners[i], corners[(i + 1) % 4]
        for k in range(div):
            pts.append(lerp2(a, b, k / div))
    return pts


def box(ctx, x, y, w, h, fill, lw=5, div=2, amp=1.6):
    shape(ctx, rectp(x, y, w, h, div), fill, lw, smooth=False, amp=amp)


def flat(ctx, pts, color):
    shape(ctx, pts, color, 0, None, amp=0, smooth=False)


def shadow(ctx, x, y, w, l=None):
    """Zemine düşen düz mavi gölge, hep sağa doğru (ışık soldan)."""
    l = w * 1.1 if l is None else l
    m = ctx.get_matrix()
    ctx.save()
    ctx.translate(x + l * 0.42, y)
    ctx.scale(max(w * 0.5 + l * 0.5, 1), max(w * 0.085, 1))
    ctx.arc(0, 0, 1, 0, 2 * math.pi)
    ctx.restore()
    ctx.set_source_rgba(*SHADOW)
    ctx.fill()
    ctx.set_matrix(m)


def star(ctx, x, y, r, color=WHITE, rot=0.0):
    pts = []
    for i in range(8):
        rr = r if i % 2 == 0 else r * 0.28
        a = rot + i * math.pi / 4
        pts.append((x + rr * math.cos(a), y + rr * math.sin(a)))
    shape(ctx, pts, color, 0, None, smooth=False, amp=0)


def puff(ctx, x, y, r, color=WHITE, lw=3.5, stroke=INK):
    for dx, dy, k in ((-0.55, 0.15, 0.7), (0.5, 0.2, 0.75), (0, -0.25, 0.9), (0.05, 0.25, 0.8)):
        shape(ctx, ell(x + dx * r, y + dy * r, r * k, r * k * 0.85, 12), color, lw, stroke, amp=1.2)


def drop(ctx, x, y, r, color=SWEAT):
    pts = [(x, y - r * 1.8), (x + r * 0.9, y - r * 0.2), (x + r * 0.7, y + r * 0.7), (x, y + r),
           (x - r * 0.7, y + r * 0.7), (x - r * 0.9, y - r * 0.2)]
    shape(ctx, pts, color, 3, amp=0.6)


def heat_lines(ctx, t, xs, y0, y1, alpha=0.45):
    for i, x in enumerate(xs):
        ph = t * 1.6 + i * 0.37
        k = ph % 1.0
        yy = lerp(y1, y0, k)
        a = alpha * math.sin(math.pi * k)
        pts = [(x + 9 * math.sin(j * 0.9 + t * 7 + i), yy - j * 18) for j in range(7)]
        line(ctx, pts, 4, (1, 1, 1, a), amp=0)


def device(ctx, x, y):
    return ctx.user_to_device(x, y)


def in_device(ctx):
    ctx.save()
    ctx.identity_matrix()


def rope(ctx, p0, p1, sag=25, lw=4, color=BROWN):
    in_device(ctx)
    mid = ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2 + sag)
    line(ctx, [p0, mid, p1], lw + 3, INK, amp=0)
    line(ctx, [p0, mid, p1], lw, color, amp=0)
    ctx.restore()


# ---------------------------------------------------------------- yüz parçaları
def _eye(ctx, ex, ey, kind, look, sz=1.0, lid=SKIN_D):
    lx, ly = look
    if kind == "wink":
        line(ctx, [(ex - 13 * sz, ey + 2), (ex, ey - 6 * sz), (ex + 13 * sz, ey + 2)], 5)
    elif kind == "happy":
        line(ctx, [(ex - 12 * sz, ey + 3), (ex, ey - 6 * sz), (ex + 12 * sz, ey + 3)], 5)
    elif kind == "squeeze":
        line(ctx, [(ex - 12 * sz, ey - 6), (ex + 6 * sz, ey), (ex - 12 * sz, ey + 6)], 5, smooth=False)
    elif kind == "wide":
        shape(ctx, ell(ex, ey, 15 * sz, 16 * sz, 14), WHITE, 4)
        shape(ctx, ell(ex + lx * 5 * sz, ey + ly * 5 * sz, 4.5 * sz, 4.5 * sz, 10), BLACK, 0, None, amp=0)
    elif kind == "dot":
        shape(ctx, ell(ex + lx * 3, ey + ly * 3, 6 * sz, 7 * sz, 10), BLACK, 0, None, amp=0.5)
    else:  # yarı kapalı, kendinden emin
        shape(ctx, ell(ex, ey, 13 * sz, 9 * sz, 14), WHITE, 4)
        shape(ctx, ell(ex + lx * 5 * sz, ey + 1 + ly * 2, 5 * sz, 5 * sz, 10), BLACK, 0, None, amp=0)
        lidp = [(ex - 15 * sz, ey + 1), (ex - 11 * sz, ey - 9 * sz), (ex, ey - 12 * sz), (ex + 11 * sz, ey - 9 * sz),
                (ex + 15 * sz, ey + 1), (ex, ey - 1)]
        shape(ctx, lidp, lid, 4, amp=0.8)


# ---------------------------------------------------------------- tüccar
M_DEF = dict(legs="stand", walk=0.0, armB=(-0.12, 0.18), armF=(0.12, -0.15), crossed=False, expr="smirk",
             look=(0.0, 0.0), brow=(0.0, 0.7), head=0.0, hat=0.0, hat_lift=0.0, lean=0.0, holdF=None, holdB=None,
             saw_back=False, bob=0.0, shadow=True, kneel_lift=0.0, legswing=0.0)

M_EXPR = {
    "smirk": ("lid", "lid", "smirk"),
    "wink": ("lid", "wink", "smirk"),
    "surprise": ("wide", "wide", "o"),
    "happy": ("happy", "happy", "smile"),
    "blow": ("lid", "lid", "o"),
    "focus": ("lid", "lid", "flat"),
    "strain": ("squeeze", "squeeze", "grit"),
}


def arm_pts(sx, sy, a1, a2, l1, l2):
    ex, ey = sx + l1 * math.sin(a1), sy + l1 * math.cos(a1)
    hx, hy = ex + l2 * math.sin(a1 + a2), ey + l2 * math.cos(a1 + a2)
    return (sx, sy), (ex, ey), (hx, hy)


def merchant(ctx, x, y, s=1.0, face=1, **kw):
    """Tüccar. (x, y) ayak hizası (oturuyorsa: oturak + 300*s). Elleri cihaz koordinatında döndürür."""
    P = dict(M_DEF)
    P.update(kw)
    out = {}
    ctx.save()
    ctx.translate(x, y)
    if P["shadow"] and P["legs"] in ("stand", "walk", "kneel"):
        ctx.save()
        ctx.scale(s, s)
        shadow(ctx, 0, 0, 190, 260)
        ctx.restore()
    ctx.scale(s * face, s)
    legs = P["legs"]
    hy = {"stand": 300, "walk": 300, "kneel": 178, "sit": 300, "sitfront": 300}[legs]
    bob = P["bob"]
    if legs == "walk":
        ph = P["walk"]
        bob += -abs(math.sin(ph)) * 10
    # bacaklar
    LEG = GREY
    boots = []
    if legs == "stand":
        for sx in (-26, 26):
            hip, knee, foot = (sx, -hy), (sx * 1.05, -150), (sx * 1.1, -14)
            limb(ctx, [hip, knee, foot], 30, LEG)
            boots.append(foot)
    elif legs == "walk":
        ph = P["walk"]
        for k, sx in ((1, -18), (-1, 18)):
            a = 0.48 * math.sin(ph) * k
            hip = (sx, -hy + bob)
            foot = (sx + 286 * math.sin(a), -14 - max(0, 22 * math.cos(ph) * k))
            knee = ((hip[0] + foot[0]) / 2 + 14 * max(0.0, -math.cos(ph) * k), (hip[1] + foot[1]) / 2)
            limb(ctx, [hip, knee, foot], 30, LEG)
            boots.append(foot)
    elif legs == "kneel":
        limb(ctx, [(-18, -hy), (-34, -16), (-176, -14)], 30, LEG)
        boots.append((-190, -14))
        limb(ctx, [(22, -hy), (118, -hy + 4), (122, -14)], 30, LEG)
        boots.append((128, -14))
    elif legs == "sit":
        sw = P["legswing"]
        for sx in (-22, 22):
            knee = (sx + 128, -300)
            foot = (sx + 140 + 18 * math.sin(sw + sx), -68)
            limb(ctx, [(sx, -300), knee, foot], 30, LEG)
            boots.append(foot)
    elif legs == "sitfront":
        sw = P["legswing"]
        for i, sx in enumerate((-34, 34)):
            knee = (sx * 1.15, -255)
            foot = (sx * 1.2 + 6 * math.sin(sw + i * 2.0), -40)
            limb(ctx, [(sx, -300), knee, foot], 32, LEG)
            boots.append(foot)
    for fx, fy in boots:
        shape(ctx, ell(fx + 14, fy - 4, 30, 16, 14), BLACK, 5)

    ctx.save()
    ctx.translate(0, 300 - hy + bob - P["kneel_lift"])
    ctx.translate(0, -300)
    ctx.rotate(P["lean"])
    ctx.translate(0, 300)

    shB = (-60, -496)
    shF = (60, -496)
    L1, L2 = 145, 135

    def draw_arm(sh, ang, hold, key):
        a1, a2 = ang
        p0, p1, p2 = arm_pts(sh[0], sh[1], a1, a2, L1, L2)
        limb(ctx, [p0, p1, p2], 34, EMR)
        if hold is not None:
            ctx.save()
            ctx.translate(*p2)
            hold(ctx, a1 + a2)
            ctx.restore()
        shape(ctx, ell(p2[0], p2[1], 19, 19, 12), SKIN, 4.5)
        out[key] = device(ctx, *p2)

    if not P["crossed"]:
        draw_arm(shB, P["armB"], P["holdB"], "hB")
    if P["saw_back"]:
        ctx.save()
        ctx.translate(-30, -470)
        ctx.rotate(-2.2)
        saw(ctx, 300)
        ctx.restore()
    # ceket
    fl = 10 * math.sin(P["walk"]) if legs == "walk" else 0
    coat = [(-62, -520), (62, -520), (76, -400), (68, -300), (96 + fl, -165), (30, -176), (0, -300),
            (-30, -176), (-96 + fl, -165), (-68, -300), (-76, -400)]
    if legs in ("sit", "sitfront", "kneel"):
        coat = [(-62, -520), (62, -520), (76, -400), (72, -300), (88, -262), (-88, -262), (-72, -300), (-76, -400)]
    shape(ctx, coat, EMR, 5.5, smooth=False, amp=1.6)
    shape(ctx, [(-25, -512), (25, -512), (23, -335), (0, -306), (-23, -335)], BLACK, 4, smooth=False)
    for sx in (-1, 1):
        line(ctx, [(sx * 25, -512), (sx * 40, -420), (sx * 23, -335)], 4, EMR_D)
    for by in (-460, -420, -380):
        shape(ctx, ell(0, by, 4, 4, 8), GOLD, 2)
    shape(ctx, [(-25, -518), (25, -518), (0, -470)], WHITE, 4, smooth=False)

    # baş
    ctx.save()
    ctx.translate(0, -520)
    ctx.rotate(P["head"])
    ctx.translate(0, 520)
    for cx, cy, r in ((-58, -566, 40), (58, -566, 40), (-66, -522, 30), (66, -522, 30), (-46, -644, 38),
                      (46, -644, 38), (0, -656, 42), (-74, -600, 30), (74, -600, 30)):
        shape(ctx, ell(cx, cy, r, r * 0.95, 12), BLACK, 4, amp=2.2)
    shape(ctx, ell(0, -598, 58, 74, 20), SKIN, 5)
    for sx in (-1, 1):
        shape(ctx, [(sx * 58, -625), (sx * 44, -622), (sx * 44, -560), (sx * 52, -556), (sx * 59, -580)], BLACK, 3,
              smooth=False)
    for i, (dx, dy) in enumerate(((-30, -548), (-18, -540), (18, -540), (30, -548), (-6, -536), (8, -536))):
        shape(ctx, ell(dx, dy, 2.2, 2.2, 6), SKIN_D, 0, None, amp=0)
    eL, eR, mouth = M_EXPR.get(P["expr"], M_EXPR["smirk"])
    _eye(ctx, -23, -604, eL, P["look"])
    _eye(ctx, 23, -604, eR, P["look"])
    for sx, rb in ((-1, P["brow"][0]), (1, P["brow"][1])):
        by = -630 - 11 * rb
        line(ctx, [(sx * 37, by + 3 + 2 * rb), (sx * 23, by - 3), (sx * 9, by + 1 - 4 * rb)], 6)
    line(ctx, [(3, -600), (9, -583), (1, -579)], 4)
    for sx in (-1, 1):
        line(ctx, [(sx * 2, -568), (sx * 18, -564), (sx * 30, -556)], 5)
    if mouth == "smirk":
        line(ctx, [(-16, -551), (4, -549), (22, -560)], 5)
    elif mouth == "smile":
        line(ctx, [(-19, -556), (0, -545), (19, -556)], 5)
    elif mouth == "o":
        shape(ctx, ell(1, -548, 8, 9, 10), MOUTH, 4)
    elif mouth == "grit":
        shape(ctx, [(-16, -556), (16, -556), (14, -544), (-14, -544)], WHITE, 4, smooth=False)
    else:
        line(ctx, [(-14, -551), (14, -551)], 5)
    # şapka
    ctx.save()
    ctx.translate(0, -668 - P["hat_lift"])
    ctx.rotate(P["hat"])
    shape(ctx, [(-47, 0), (47, 0), (43, -84), (-43, -84)], BLACK, 5, smooth=False)
    shape(ctx, [(-47, -4), (47, -4), (46, -20), (-46, -20)], GREY_D, 3, smooth=False)
    shape(ctx, ell(0, 0, 80, 13, 18), BLACK, 5)
    line(ctx, [(-30, -70), (-28, -30)], 4, GREY_D)
    ctx.restore()
    ctx.restore()  # baş

    if P["crossed"]:
        draw_arm(shB, (-0.35, 1.95), None, "hB")
        draw_arm(shF, (0.35, -1.95), None, "hF")
    else:
        draw_arm(shF, P["armF"], P["holdF"], "hF")
    out["head"] = device(ctx, 0, -600)
    out["mouth"] = device(ctx, 30, -550)
    ctx.restore()
    ctx.restore()
    return out


# ---------------------------------------------------------------- komşu (kasap)
N_DEF = dict(expr="laugh", armB=(-0.35, 0.25), armF=(0.35, -0.25), hat=0.0, holdF=None, holdB=None, sweat=0.0,
             droop=0.0, legs="stand", walk=0.0, head=0.0, look=(0, 0), shadow=True, t=0.0)


def neighbor(ctx, x, y, s=1.0, face=1, **kw):
    P = dict(N_DEF)
    P.update(kw)
    out = {}
    ctx.save()
    ctx.translate(x, y)
    if P["shadow"]:
        ctx.save()
        ctx.scale(s, s)
        shadow(ctx, 0, 0, 240, 260)
        ctx.restore()
    ctx.scale(s * face, s)
    bob = 0
    for k, sx in ((1, -38), (-1, 38)):
        a = 0.35 * math.sin(P["walk"]) * k if P["legs"] == "walk" else 0
        foot = (sx + 140 * math.sin(a), -12)
        limb(ctx, [(sx, -150), ((sx + foot[0]) / 2, -80), foot], 36, BROWN)
        shape(ctx, ell(foot[0] + 12, -6, 32, 16, 12), BLACK, 5)
    SH = hexc("5D80E2")
    SHL = hexc("3E5FC7")
    shB, shF = (-92, -372), (92, -372)

    def draw_arm(sh, ang, hold, key):
        p0, p1, p2 = arm_pts(sh[0], sh[1], ang[0], ang[1], 112, 104)
        limb(ctx, [p0, p1, p2], 40, SH)
        if hold is not None:
            ctx.save()
            ctx.translate(*p2)
            hold(ctx, ang[0] + ang[1])
            ctx.restore()
        shape(ctx, ell(p2[0], p2[1], 21, 21, 12), SKIN, 4.5)
        out[key] = device(ctx, *p2)

    draw_arm(shB, P["armB"], P["holdB"], "hB")
    body = ell(0, -282, 118, 150, 22)
    shape(ctx, body, SH, 5.5)
    ctx.save()
    path(ctx, body)
    ctx.clip()
    for gx in range(-120, 130, 30):
        line(ctx, [(gx, -440), (gx, -130)], 4, SHL, smooth=False, amp=0.8)
    for gy in range(-430, -130, 30):
        line(ctx, [(-120, gy), (120, gy)], 4, SHL, smooth=False, amp=0.8)
    ctx.restore()
    shape(ctx, body, None, 5.5)
    shape(ctx, [(-62, -352), (62, -352), (86, -150), (-86, -150)], WHITE, 5, smooth=False)
    line(ctx, [(-50, -352), (-30, -420)], 5)
    line(ctx, [(50, -352), (30, -420)], 5)
    # baş
    ctx.save()
    ctx.translate(0, -420)
    ctx.rotate(P["head"])
    ctx.translate(0, 420)
    shape(ctx, ell(0, -474, 74, 68, 20), SKIN, 5)
    e = P["expr"]
    lk = P["look"]
    if e == "laugh":
        for ex in (-26, 30):
            line(ctx, [(ex - 12, -490), (ex, -500), (ex + 12, -490)], 5)
    elif e == "shock":
        for ex in (-26, 30):
            _eye(ctx, ex, -494, "wide", lk, 1.1)
    elif e == "relief":
        for ex in (-26, 30):
            line(ctx, [(ex - 12, -494), (ex, -488), (ex + 12, -494)], 5)
    else:
        for ex in (-26, 30):
            _eye(ctx, ex, -494, "dot", lk)
    # kaşlar
    if e == "sheepish":
        line(ctx, [(-42, -512), (-12, -524)], 7, GREY_D)
        line(ctx, [(16, -524), (46, -512)], 7, GREY_D)
    elif e == "shock":
        line(ctx, [(-42, -526), (-12, -532)], 7, GREY_D)
        line(ctx, [(16, -532), (46, -526)], 7, GREY_D)
    else:
        line(ctx, [(-42, -514), (-12, -518)], 7, GREY_D)
        line(ctx, [(16, -518), (46, -514)], 7, GREY_D)
    shape(ctx, ell(8, -470, 24, 19, 14), SKIN_P, 4.5)
    # ağız
    if e == "laugh":
        shape(ctx, ell(6, -414, 34, 28, 16), MOUTH, 5)
        shape(ctx, ell(8, -402, 18, 10, 12), TONGUE, 0, None, amp=0)
        shape(ctx, [(-18, -436), (30, -436), (28, -428), (-16, -428)], WHITE, 3, smooth=False)
    elif e == "shock":
        shape(ctx, ell(6, -418, 10, 12, 12), MOUTH, 4)
    elif e in ("relief", "sheepish", "chew"):
        line(ctx, [(-14, -424), (6, -416), (26, -424)], 5)
    else:
        line(ctx, [(-12, -420), (24, -420)], 5)
    d = P["droop"] * 18
    shape(ctx, [(-52, -440 + d), (-26, -456), (6, -452), (38, -456), (66, -440 + d), (46, -428 + d * 0.6),
                (8, -440), (-30, -428 + d * 0.6)], GREY_L, 5)
    ctx.save()
    ctx.translate(0, -530)
    ctx.rotate(P["hat"])
    dome = [(-56, 4), (-52, -26), (-30, -46), (0, -52), (30, -46), (52, -26), (56, 4)]
    shape(ctx, dome, BROWN, 5)
    shape(ctx, [(-54, 0), (54, 0), (54, -10), (-54, -10)], BLACK, 3, smooth=False)
    shape(ctx, ell(0, 6, 84, 12, 18), BROWN, 5)
    ctx.restore()
    if P["sweat"] > 0:
        for i in range(3):
            k = (P["t"] * 1.3 + i * 0.33) % 1.0
            drop(ctx, -80 + i * 75, -520 + k * 70, 9 * P["sweat"])
    ctx.restore()
    draw_arm(shF, P["armF"], P["holdF"], "hF")
    out["head"] = device(ctx, 0, -470)
    out["mouth"] = device(ctx, 8, -414)
    ctx.restore()
    return out


# ---------------------------------------------------------------- madenciler
MINERS = [
    dict(shirt=hexc("E5573F"), pants=hexc("5A70DA"), hat="felt", beard=hexc("9A6243"), skin=SKIN),
    dict(shirt=hexc("A070DA"), pants=hexc("8A5A3F"), hat="cap", beard=None, skin=SKIN_P),
    dict(shirt=hexc("F28E3A"), pants=hexc("3A50B9"), hat="none", beard=hexc("F1F1F6"), skin=SKIN),
    dict(shirt=hexc("4FB3E8"), pants=hexc("8A5A3F"), hat="felt", beard=hexc("2B2433"), skin=SKIN_P),
    dict(shirt=hexc("E8D24A"), pants=hexc("5A70DA"), hat="cap", beard=hexc("C9733C"), skin=SKIN),
]
MN_DEF = dict(legs="stand", walk=0.0, armB=(-0.2, 0.2), armF=(0.2, -0.2), rot=0.0, expr="tired", look=(0, 0),
              holdF=None, holdB=None, sweat=0.0, head=0.0, shadow=True, t=0.0, lie=0.0)


def miner(ctx, x, y, s, v, face=1, **kw):
    P = dict(MN_DEF)
    P.update(kw)
    V = MINERS[v % len(MINERS)]
    out = {}
    ctx.save()
    ctx.translate(x, y)
    if P["shadow"] and abs(P["rot"]) < 0.3:
        ctx.save()
        ctx.scale(s, s)
        shadow(ctx, 0, 0, 170, 220)
        ctx.restore()
    ctx.scale(s * face, s)
    if P["rot"]:
        ctx.translate(0, -60 * abs(math.sin(P["rot"])))
        ctx.rotate(P["rot"])
    legs = P["legs"]
    hy = {"stand": 250, "walk": 250, "kneel": 150, "sit": 250}[legs]
    bob = -abs(math.sin(P["walk"])) * 12 if legs == "walk" else 0
    feet = []
    if legs in ("stand", "walk"):
        for k, sx in ((1, -24), (-1, 24)):
            a = 0.55 * math.sin(P["walk"]) * k if legs == "walk" else 0
            hip = (sx, -hy + bob)
            foot = (sx + 236 * math.sin(a), -12 - (max(0, 20 * math.cos(P["walk"]) * k) if legs == "walk" else 0))
            knee = ((hip[0] + foot[0]) / 2 + (10 if legs == "walk" else 0), (hip[1] + foot[1]) / 2)
            limb(ctx, [hip, knee, foot], 32, V["pants"])
            feet.append(foot)
    elif legs == "kneel":
        limb(ctx, [(-16, -hy), (-30, -14), (-150, -12)], 32, V["pants"])
        feet.append((-160, -12))
        limb(ctx, [(20, -hy), (110, -hy), (112, -12)], 32, V["pants"])
        feet.append((118, -12))
    elif legs == "sit":
        for sx in (-20, 20):
            limb(ctx, [(sx, -250), (sx + 120, -250 - 40), (sx + 170, -12)], 32, V["pants"])
            feet.append((sx + 175, -12))
    for fx, fy in feet:
        shape(ctx, ell(fx + 12, fy - 2, 28, 15, 12), BROWN, 5)
    ctx.save()
    ctx.translate(0, 250 - hy + bob)
    shB, shF = (-58, -440), (58, -440)

    def draw_arm(sh, ang, hold, key):
        p0, p1, p2 = arm_pts(sh[0], sh[1], ang[0], ang[1], 120, 112)
        limb(ctx, [p0, p1, p2], 32, V["shirt"])
        if hold is not None:
            ctx.save()
            ctx.translate(*p2)
            hold(ctx, ang[0] + ang[1])
            ctx.restore()
        shape(ctx, ell(p2[0], p2[1], 18, 18, 12), V["skin"], 4.5)
        out[key] = device(ctx, *p2)

    draw_arm(shB, P["armB"], P["holdB"], "hB")
    torso = [(-62, -462), (62, -462), (70, -300), (60, -236), (-60, -236), (-70, -300)]
    shape(ctx, torso, V["shirt"], 5.5)
    shape(ctx, [(-64, -268), (64, -268), (62, -236), (-62, -236)], V["pants"], 4.5, smooth=False)
    line(ctx, [(-34, -460), (-30, -270)], 5)
    line(ctx, [(34, -460), (30, -270)], 5)
    # baş
    ctx.save()
    ctx.translate(0, -470)
    ctx.rotate(P["head"])
    ctx.translate(0, 470)
    hx, hyy = 0, -530
    shape(ctx, ell(hx, hyy, 54, 60, 18), V["skin"], 5)
    if V["beard"] is not None:
        shape(ctx, [(-52, -536), (-46, -496), (-22, -470), (0, -464), (22, -470), (46, -496), (52, -536),
                    (30, -506), (0, -502), (-30, -506)], V["beard"], 4.5)
    e = P["expr"]
    lk = P["look"]
    if e in ("tired", "faint"):
        for ex in (-19, 19):
            _eye(ctx, ex, -540, "lid", lk, 0.85, lid=V["skin"])
        line(ctx, [(-14, -506), (-5, -511), (4, -505), (13, -510)], 4.5)
    elif e == "wow":
        for ex in (-19, 19):
            _eye(ctx, ex, -542, "wide", lk, 0.95)
        shape(ctx, ell(0, -503, 11, 13, 12), MOUTH, 4)
    elif e == "happy":
        for ex in (-19, 19):
            line(ctx, [(ex - 11, -538), (ex, -546), (ex + 11, -538)], 5)
        shape(ctx, [(-18, -512), (18, -512), (10, -496), (-10, -496)], MOUTH, 4)
    elif e == "grimace":
        for ex in (-19, 19):
            _eye(ctx, ex, -540, "squeeze", lk, 0.8)
        line(ctx, [(-16, -506), (-8, -512), (0, -504), (8, -512), (16, -506)], 4.5, smooth=False)
    elif e == "puff":
        for ex in (-19, 19):
            _eye(ctx, ex, -542, "wide", lk, 0.8)
        shape(ctx, ell(-34, -510, 16, 14, 10), V["skin"], 4)
        shape(ctx, ell(34, -510, 16, 14, 10), V["skin"], 4)
        line(ctx, [(-8, -505), (8, -505)], 5)
    else:
        for ex in (-19, 19):
            _eye(ctx, ex, -540, "dot", lk)
        line(ctx, [(-12, -506), (12, -506)], 4.5)
    shape(ctx, ell(4, -522, 10, 9, 10), SKIN_D, 3.5)
    if V["hat"] == "felt":
        shape(ctx, [(-40, -574), (-34, -616), (34, -616), (40, -574)], BROWN_L, 5, smooth=False)
        shape(ctx, ell(0, -574, 72, 12, 16), BROWN_L, 5)
    elif V["hat"] == "cap":
        shape(ctx, [(-52, -566), (-46, -598), (0, -610), (46, -598), (52, -566)], V["shirt"], 5)
        shape(ctx, ell(48, -566, 34, 8, 12), V["shirt"], 4)
    else:
        line(ctx, [(-44, -560), (-30, -574)], 4)
        line(ctx, [(30, -574), (44, -560)], 4)
    if P["sweat"] > 0:
        for i in range(2):
            k = (P["t"] * 1.4 + i * 0.5) % 1.0
            drop(ctx, -62 + i * 124, -560 + k * 60, 8 * P["sweat"])
    ctx.restore()
    draw_arm(shF, P["armF"], P["holdF"], "hF")
    out["head"] = device(ctx, 0, -530)
    out["mouth"] = device(ctx, 0, -505)
    ctx.restore()
    ctx.restore()
    return out


# ---------------------------------------------------------------- eşyalar
def saw(ctx, length=260):
    shape(ctx, [(28, -20), (length, -10), (length, 8), (28, 16)], GREY_L, 4.5, smooth=False)
    teeth = [(28, 16)]
    n = int((length - 28) / 16)
    for i in range(n):
        x0 = 28 + i * 16
        teeth += [(x0 + 8, 26), (x0 + 16, 16 - 8 * (i + 1) / n * 0)]
    line(ctx, teeth, 3, smooth=False, amp=0.5)
    shape(ctx, [(-34, -26), (34, -26), (34, 24), (-34, 24)], BROWN_L, 4.5, smooth=False)
    shape(ctx, ell(0, -2, 13, 9, 10), INK, 0, None, amp=0)


def tongs(ctx, opn=0.3, length=110):
    w = 12 + opn * 22
    for sx in (-1, 1):
        line(ctx, [(0, -40), (sx * 4, 0), (sx * w, length * 0.6), (sx * w * 0.9, length), (sx * (w - 14), length + 8)],
             6.5, GREY_D)
    shape(ctx, ell(0, 0, 6, 6, 8), GREY_D, 3)


def ice_block(ctx, x, y, w, h, glow=0.0, t=0.0):
    d = min(w, h) * 0.28
    if glow > 0:
        for i, r in enumerate((2.1, 1.7, 1.35)):
            shape(ctx, ell(x + d / 2, y - h / 2, w * r * 0.55 * (1 + 0.03 * math.sin(t * 5 + i)),
                           h * r * 0.7, 20), (ICE_L[0], ICE_L[1], ICE_L[2], 0.22 * glow), 0, None, amp=0)
        for i in range(10):
            a = i * math.pi / 5 + t * 0.6
            r0, r1 = w * 0.75, w * (0.95 + 0.12 * math.sin(t * 6 + i))
            cx, cy = x + d / 2, y - h / 2
            line(ctx, [(cx + r0 * math.cos(a), cy + r0 * math.sin(a) * 0.8),
                       (cx + r1 * math.cos(a), cy + r1 * math.sin(a) * 0.8)], 5, (1, 1, 1, 0.8 * glow), amp=0)
    shape(ctx, [(x - w / 2, y - h), (x + w / 2, y - h), (x + w / 2 + d, y - h - d), (x - w / 2 + d, y - h - d)],
          ICE_L, 4.5, smooth=False)
    shape(ctx, [(x + w / 2, y - h), (x + w / 2 + d, y - h - d), (x + w / 2 + d, y - d), (x + w / 2, y)], ICE_D, 4.5,
          smooth=False)
    box(ctx, x - w / 2, y - h, w, h, ICE, 4.5)
    line(ctx, [(x - w * 0.3, y - h * 0.25), (x - w * 0.05, y - h * 0.7)], 4, WHITE, amp=0.5)
    line(ctx, [(x - w * 0.12, y - h * 0.2), (x + w * 0.02, y - h * 0.42)], 4, WHITE, amp=0.5)
    if glow > 0:
        for i in range(4):
            k = (t * 0.9 + i * 0.25) % 1.0
            star(ctx, x - w * 0.4 + rnd(i, 3) * w * 1.1, y - h * (0.2 + rnd(i, 4) * 1.1), 16 * math.sin(math.pi * k),
                 WHITE, rot=t)


def straw(ctx, x, y, w, h, amt=1.0):
    if amt <= 0:
        return
    hh = h * amt
    n = 9
    top = [(x - w / 2 + w * i / (n - 1), y - hh - (14 if i % 2 else 0) * amt) for i in range(n)]
    pts = [(x - w / 2 - 8, y)] + top + [(x + w / 2 + 8, y)]
    shape(ctx, pts, GOLD, 5)
    for i in range(7):
        xx = x - w / 2 + 16 + i * (w - 30) / 6
        line(ctx, [(xx, y - 6), (xx + 10, y - hh * 0.8)], 3.5, GOLD_D, amp=1)


def cart(ctx, x, y, s=1.0, face=1, wheel=0.0, ice=0, straw_amt=0.0, glow=0.0, t=0.0, empty_items=False,
         shaft=True):
    """Tahta el arabası; (x, y) zemin. Sap ucunu cihaz koordinatında döndürür."""
    ctx.save()
    ctx.translate(x, y)
    ctx.save()
    ctx.scale(s, s)
    shadow(ctx, 0, 0, 330, 300)
    ctx.restore()
    ctx.scale(s * face, s)
    out = {}
    if shaft:
        line(ctx, [(140, -130), (330, -112)], 12, INK, amp=1)
        line(ctx, [(140, -130), (330, -112)], 6, BROWN_L, amp=1)
        out["tip"] = device(ctx, 330, -112)
    for i in range(ice):
        ice_block(ctx, -90 + (i % 3) * 82, -208 - (i // 3) * 70, 76, 64, glow=glow if i == ice - 1 else 0, t=t)
    if straw_amt > 0:
        straw(ctx, 0, -200, 270, 90, straw_amt)
    if empty_items:
        shape(ctx, [(-70, -200), (-60, -262), (30, -262), (40, -200)], GOLD, 5)
        line(ctx, [(-40, -256), (-30, -210)], 3.5, GOLD_D)
        line(ctx, [(0, -256), (10, -210)], 3.5, GOLD_D)
        ctx.save()
        ctx.translate(70, -215)
        tongs(ctx, 0.5, 70)
        ctx.restore()
    box(ctx, -150, -210, 300, 120, WOOD, 5.5)
    for yy in (-170, -130):
        line(ctx, [(-150, yy), (150, yy)], 4, WOOD_D, smooth=False)
    line(ctx, [(-100, -205), (-100, -95)], 4, WOOD_D)
    line(ctx, [(100, -205), (100, -95)], 4, WOOD_D)
    # tekerlek
    shape(ctx, ell(0, -76, 76, 76, 24), None, 14)
    shape(ctx, ell(0, -76, 76, 76, 24), None, 7, WOOD_D)
    for i in range(6):
        a = wheel + i * math.pi / 3
        line(ctx, [(0, -76), (66 * math.cos(a), -76 + 66 * math.sin(a))], 5, INK, amp=0.8)
    shape(ctx, ell(0, -76, 14, 14, 10), BROWN, 4)
    ctx.restore()
    return out


def thermometer(ctx, x, y, level, crack=0.0):
    box(ctx, x - 28, y - 150, 56, 300, WOOD_D, 5)
    shape(ctx, [(x - 11, y - 128), (x + 11, y - 128), (x + 11, y + 96), (x - 11, y + 96)], WHITE, 4.5)
    shape(ctx, ell(x, y + 108, 21, 21, 14), RED, 4.5)
    top = lerp(y + 96, y - 124, clamp(level))
    flat(ctx, rectp(x - 5, top, 10, y + 100 - top, 1), RED)
    for i in range(6):
        line(ctx, [(x - 11, y + 80 - i * 36), (x - 3, y + 80 - i * 36)], 3, INK, smooth=False, amp=0.3)
    if crack > 0:
        line(ctx, [(x - 14, y - 112), (x - 2, y - 98), (x - 9, y - 84), (x + 6, y - 72), (x + 14, y - 60)], 3.5,
             smooth=False, amp=0.6)
        line(ctx, [(x - 2, y - 98), (x + 10, y - 104)], 3, smooth=False, amp=0.6)
        if crack < 1:
            for i in range(5):
                a = -2.4 + i * 0.5
                r = 30 + 90 * crack
                star(ctx, x + r * math.cos(a), y - 100 + r * math.sin(a), 10, WHITE)


def scale_(ctx, x, y, s, tilt, lload=None, rload=None, t=0.0):
    """İki kefeli pirinç terazi. tilt>0: sağ kefe aşağı."""
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(s, s)
    shape(ctx, [(-70, 0), (70, 0), (50, -26), (-50, -26)], BRASS, 5, smooth=False)
    box(ctx, -10, -300, 20, 276, BRASS, 4.5)
    ends = []
    for sx in (-1, 1):
        ex = sx * 172 * math.cos(tilt)
        ey = -300 + sx * 172 * math.sin(tilt)
        ends.append((ex, ey))
    for (ex, ey), load in zip(ends, (lload, rload)):
        py = ey + 124
        line(ctx, [(ex, ey), (ex - 52, py - 4)], 3, INK, smooth=False, amp=0.4)
        line(ctx, [(ex, ey), (ex + 52, py - 4)], 3, INK, smooth=False, amp=0.4)
        if load:
            pan_load(ctx, ex, py - 6, load, t)
        shape(ctx, [(ex - 72, py - 4), (ex + 72, py - 4), (ex + 50, py + 18), (ex - 50, py + 18)], BRASS, 5)
    ctx.save()
    ctx.translate(0, -300)
    ctx.rotate(tilt)
    box(ctx, -186, -9, 372, 18, BRASS_D, 4.5)
    ctx.restore()
    shape(ctx, ell(0, -306, 17, 17, 12), BRASS, 4.5)
    ctx.restore()


def gold_lump(ctx, x, y, r, t=0.0, spark=True):
    pts = [(x - r, y), (x - r * 0.8, y - r * 0.6), (x - r * 0.2, y - r * 0.9), (x + r * 0.5, y - r * 0.75),
           (x + r, y - r * 0.2), (x + r * 0.7, y + r * 0.2), (x - r * 0.4, y + r * 0.25)]
    shape(ctx, pts, GOLD, 4.5)
    line(ctx, [(x - r * 0.4, y - r * 0.45), (x + r * 0.1, y - r * 0.6)], 3.5, GOLD_L, amp=0.5)
    if spark:
        k = (t * 1.2) % 1.0
        star(ctx, x + r * 0.6, y - r * 0.8, 14 * math.sin(math.pi * k), WHITE)


def pan_load(ctx, x, y, load, t):
    if load == "flake":
        gold_lump(ctx, x, y, 12, t)
    elif load == "nugget":
        gold_lump(ctx, x, y - 8, 44, t)
    elif load == "ice":
        ice_block(ctx, x - 8, y + 4, 40, 34)
    elif load == "chip":
        ice_block(ctx, x - 2, y + 2, 10, 9)
    elif load == "coins":
        for i in range(3):
            shape(ctx, ell(x - 14 + i * 12, y - i * 5, 12, 5, 10), GREY_L, 3.5)


def coins(ctx, n=3):
    for i in range(n):
        shape(ctx, ell(-6 + i * 9, -4 - i * 6, 12, 6, 10), GREY_L, 3.5)


def chest(ctx, x, y, s, fill=0.0, t=0.0):
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(s, s)
    shape(ctx, [(-110, -122), (110, -122), (124, -214), (-96, -214)], BROWN, 5, smooth=False)
    shape(ctx, [(-96, -134), (110, -134), (118, -200), (-86, -200)], BROWN_L, 0, None, smooth=False, amp=0)
    if fill > 0:
        hgt = 20 + 120 * fill
        n = 11
        top = []
        for i in range(n):
            u = i / (n - 1)
            bump = math.sin(math.pi * u) * hgt + (8 if i % 2 else 0)
            top.append((-104 + 208 * u, -118 - bump))
        shape(ctx, [(-106, -116)] + top + [(106, -116)], GOLD, 5)
        for i in range(9):
            u = rnd(i, 11)
            yy = -118 - math.sin(math.pi * u) * hgt * rnd(i, 12)
            gold_lump(ctx, -96 + 192 * u, yy, 10 + 6 * rnd(i, 13), spark=False)
        for i in range(3):
            k = (t * 1.1 + i * 0.33) % 1.0
            u = rnd(i, 14)
            star(ctx, -90 + 180 * u, -128 - math.sin(math.pi * u) * hgt * 0.9, 20 * math.sin(math.pi * k), WHITE)
    box(ctx, -110, -122, 220, 122, BROWN_L, 5.5)
    for xx in (-70, 70):
        box(ctx, xx - 9, -122, 18, 122, GREY_D, 4)
    box(ctx, -14, -100, 28, 26, GOLD, 4)
    ctx.restore()


def cup(ctx, x=0, y=0, s=1.0, ice=False, fog=0.0, t=0.0, water=True):
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(s, s)
    line(ctx, [(30, -54), (52, -46), (52, -22), (28, -14)], 6)
    shape(ctx, [(-32, -70), (32, -70), (26, 0), (-26, 0)], GREY_L, 5, smooth=False)
    if water:
        shape(ctx, ell(0, -68, 30, 7, 14), ICE, 3.5)
    if ice:
        ice_block(ctx, -6, -62, 26, 22)
    line(ctx, [(-18, -56), (-14, -12)], 4, WHITE, amp=0.5)
    if fog > 0:
        for i in range(3):
            k = (t * 0.8 + i * 0.33) % 1.0
            a = fog * 0.75 * math.sin(math.pi * k)
            pts = [(-14 + i * 14 + 8 * math.sin(j * 1.2 + t * 4 + i), -80 - k * 70 - j * 12) for j in range(5)]
            line(ctx, pts, 6, (1, 1, 1, a), amp=0)
    ctx.restore()


def gold_pan(ctx, x=0, y=0, s=1.0, flakes=0, rot=0.0):
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(s, s)
    ctx.rotate(rot)
    shape(ctx, ell(0, 0, 62, 18, 18), GREY_D, 5)
    shape(ctx, ell(0, -2, 46, 11, 16), GREY, 3)
    for i in range(flakes):
        shape(ctx, ell(-18 + i * 16, -2 + (i % 2) * 3, 5, 3, 8), GOLD, 2)
    ctx.restore()


def shovel(ctx, x, y, s=1.0, rot=0.0):
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(s, s)
    ctx.rotate(rot)
    limb(ctx, [(0, 0), (0, -220)], 9, BROWN_L, ow=4)
    line(ctx, [(-16, -226), (16, -226)], 8)
    shape(ctx, [(-24, 0), (24, 0), (26, 40), (0, 62), (-26, 40)], GREY_L, 4.5)
    ctx.restore()


def canteen(ctx, steam=0.0, t=0.0):
    shape(ctx, ell(0, 30, 26, 30, 14), GREY, 4.5)
    box(ctx, -7, -6, 14, 10, BROWN, 3)
    if steam > 0:
        for i in range(2):
            k = (t * 1.2 + i * 0.5) % 1.0
            pts = [(-6 + i * 12 + 6 * math.sin(j + t * 6), -12 - k * 60 - j * 10) for j in range(4)]
            line(ctx, pts, 5, (1, 1, 1, steam * math.sin(math.pi * k)), amp=0)


def parasol(ctx, base, top, r=240):
    line(ctx, [base, top], 10, INK, amp=0.8)
    line(ctx, [base, top], 5, BROWN_L, amp=0.8)
    tx, ty = top
    n = 8
    edge = []
    for i in range(n + 1):
        u = i / n
        a = math.pi + math.pi * u
        edge.append((tx + r * math.cos(a), ty + 0.42 * r + 0.32 * r * math.sin(a) * 0.3))
    for i in range(n):
        col = hexc("F28FA8") if i % 2 == 0 else CREAM
        p0, p1 = edge[i], edge[i + 1]
        mid = ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2 + 20)
        shape(ctx, [(tx, ty - 8), p0, mid, p1], col, 5, smooth=False, amp=1.4)
    shape(ctx, ell(tx, ty - 14, 9, 9, 8), GOLD, 3.5)


def bucket(ctx, x, y, s=1.0, ice=True):
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(s, s)
    if ice:
        for i in range(4):
            ice_block(ctx, -54 + i * 34, -98 - (i % 2) * 10, 30, 26)
    shape(ctx, [(-72, -100), (72, -100), (58, 0), (-58, 0)], BROWN_L, 5.5, smooth=False)
    for yy in (-74, -26):
        line(ctx, [(-68, yy), (68, yy)], 5, GREY_D, smooth=False)
    ctx.restore()


def tent(ctx, x, y, w, h, col=CREAM):
    shape(ctx, [(x - w / 2, y), (x, y - h), (x + w / 2, y)], col, 5.5, smooth=False)
    shape(ctx, [(x - w * 0.12, y), (x, y - h * 0.55), (x + w * 0.12, y)], COB_D, 4.5, smooth=False)
    box(ctx, x + w * 0.18, y - h * 0.38, w * 0.14, h * 0.16, WOOD_B, 3.5)
    line(ctx, [(x, y - h), (x, y - h - 26)], 5)


def sluice(ctx, x, y, s=1.0):
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(s, s)
    shape(ctx, [(-160, -150), (160, -70), (160, -30), (-160, -110)], WOOD_B, 5, smooth=False)
    for xx in (-120, 0, 120):
        line(ctx, [(xx, -120 + (xx + 160) * 0.25), (xx, 0)], 9, INK, smooth=False)
        line(ctx, [(xx, -120 + (xx + 160) * 0.25), (xx, 0)], 4, WOOD_BD, smooth=False)
    ctx.restore()


def dog(ctx, x, y, s, t):
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(s, s)
    shadow(ctx, 0, 0, 160, 120)
    shape(ctx, ell(0, -36, 92, 36, 18), CREAM, 5)
    shape(ctx, ell(-30, -40, 26, 18, 12), hexc("E7B48C"), 0, None, amp=0)
    line(ctx, [(88, -50), (128, -76 + 8 * math.sin(t * 9))], 8)
    shape(ctx, ell(-92, -58, 42, 36, 16), CREAM, 5)
    shape(ctx, [(-108, -88), (-84, -86), (-90, -42), (-112, -52)], hexc("C98A62"), 4.5)
    shape(ctx, ell(-128, -50, 10, 8, 10), BLACK, 0, None, amp=0)
    line(ctx, [(-92, -68), (-80, -70)], 4)
    tl = 12 + 10 * abs(math.sin(t * 10))
    shape(ctx, [(-122, -36), (-106, -36), (-108, -36 + tl), (-118, -36 + tl)], TONGUE, 3.5)
    ctx.restore()


# ---------------------------------------------------------------- arka planlar
def sky(ctx, sun=True):
    ctx.set_source_rgba(*SKY)
    ctx.rectangle(-3000, -3000, 9000, 9000)
    ctx.fill()
    if sun:
        shape(ctx, ell(150, 330, 105, 105, 22), hexc("FFE9D2"), 0, None, amp=0)
        shape(ctx, ell(150, 330, 70, 70, 20), CREAM, 0, None, amp=0)


def cloud(ctx, x, y, s):
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(s, s)
    shape(ctx, [(-120, 0), (-100, -40), (-50, -60), (0, -90), (60, -70), (110, -40), (130, 0)], SKY_HI, 4)
    ctx.restore()


def mountains(ctx, peaks, base, col=COB_L):
    for (px, ph, pw) in peaks:
        pts = [(px - pw, base), (px - pw * 0.35, base - ph * 0.7), (px, base - ph), (px + pw * 0.4, base - ph * 0.62),
               (px + pw, base)]
        shape(ctx, pts, col, 5, smooth=False)
        cap = [(px - pw * 0.28, base - ph * 0.72), (px, base - ph), (px + pw * 0.3, base - ph * 0.7),
               (px + pw * 0.14, base - ph * 0.62), (px, base - ph * 0.7), (px - pw * 0.13, base - ph * 0.6)]
        shape(ctx, cap, SNOW, 4.5, smooth=False)
        flat(ctx, [(px, base - ph), (px + pw * 0.4, base - ph * 0.62), (px + pw, base), (px + pw * 0.15, base)],
             (COB[0], COB[1], COB[2], 0.25))


def shop(ctx, x, y, w, h, col, col_d, porch=True, sign=True, window=True):
    box(ctx, x, y - h, w, h, col, 5)
    for i in range(1, int(w / 26)):
        line(ctx, [(x + i * 26, y - h + 6), (x + i * 26, y - 4)], 3, (col_d[0], col_d[1], col_d[2], 0.55),
             smooth=False, amp=0.8)
    shape(ctx, [(x - 10, y - h), (x + w + 10, y - h), (x + w + 4, y - h - 22), (x - 4, y - h - 22)], col_d, 5,
          smooth=False)
    if sign:
        box(ctx, x + w * 0.18, y - h + 16, w * 0.64, h * 0.16, CREAM, 4)
    bx = x + w * 0.58
    box(ctx, bx, y - h * 0.5, w * 0.24, h * 0.5, COB_D, 4.5)
    if window:
        box(ctx, x + w * 0.12, y - h * 0.5, w * 0.32, h * 0.26, COB, 4.5)
        line(ctx, [(x + w * 0.28, y - h * 0.5), (x + w * 0.28, y - h * 0.24)], 3.5)
    if porch:
        shape(ctx, [(x - 14, y - h * 0.64), (x + w + 14, y - h * 0.64), (x + w + 24, y - h * 0.56),
                    (x - 24, y - h * 0.56)], col_d, 4.5, smooth=False)
        for px in (x + 4, x + w - 4):
            line(ctx, [(px, y - h * 0.56), (px, y)], 5)


def street(ctx, t, x0=-200, x1=1300, near=None):
    """Sınır kasabası ana caddesi. near: ('merchant'|'butcher', x) yakın soldaki dükkân."""
    sky(ctx)
    cloud(ctx, 760, 260, 1.1)
    cloud(ctx, 330, 470, 0.7)
    mountains(ctx, [(640, 520, 330), (300, 300, 230), (980, 360, 260), (1500, 420, 300), (1950, 330, 260),
                    (2400, 450, 320)], 1060)
    flat(ctx, rectp(-3000, 1100, 9000, 2000, 1), GROUND)
    # karşı sıradaki dükkânlar
    i = 0
    xx = -260
    while xx < x1 + 300:
        w = 170 + 60 * rnd(i, 1)
        h = 200 + 90 * rnd(i, 2)
        if xx + w > x0 - 300:
            col = WOOD if i % 2 == 0 else WOOD_B
            cd = WOOD_D if i % 2 == 0 else WOOD_BD
            shop(ctx, xx, 1140, w, h, col, cd, porch=i % 3 != 1)
        xx += w + 18
        i += 1
    line(ctx, [(-3000, 1142), (6000, 1142)], 5, INK, smooth=False, amp=0)
    for k in range(-2, int((x1 - x0) / 150) + 4):
        xk = x0 + k * 150
        line(ctx, [(xk, 1300 + (k % 3) * 40), (xk + 70, 1300 + (k % 3) * 40)], 4, GROUND_D, smooth=False, amp=1)
    for yy, a in ((1600, 0.5), (1760, 0.5)):
        line(ctx, [(x0 - 400, yy), (x1 + 400, yy + 6)], 5, (GROUND_D[0], GROUND_D[1], GROUND_D[2], a), amp=2)
    if near:
        kind, nx = near
        if kind == "merchant":
            col, cd = hexc("F7CDD5"), WOOD_D
        else:
            col, cd = WOOD_B, WOOD_BD
        flat(ctx, [(nx + 470, 1440), (nx + 1000, 1520), (nx + 1000, 1580), (nx + 470, 1480)], SHADOW)
        box(ctx, nx - 60, 520, 530, 890, col, 6)
        for k in range(1, 20):
            line(ctx, [(nx - 60 + k * 28, 526), (nx - 60 + k * 28, 1404)], 3, (cd[0], cd[1], cd[2], 0.5),
                 smooth=False, amp=0.8)
        box(ctx, nx + 30, 560, 300, 90, CREAM, 5)
        box(ctx, nx + 230, 960, 150, 440, COB_D, 5)
        box(ctx, nx - 30, 900, 210, 230, COB, 5)
        line(ctx, [(nx + 75, 900), (nx + 75, 1130)], 4)
        line(ctx, [(nx - 30, 1015), (nx + 180, 1015)], 4)
        if kind == "merchant":
            for k in range(3):
                gold_pan(ctx, nx + 10 + k * 60, 1000 + 70, 0.6)
            for k in range(3):
                shovel(ctx, nx + 20 + k * 55, 1110, 0.4, 0.15)
        else:
            for k in range(3):
                line(ctx, [(nx - 10 + k * 70, 920), (nx - 10 + k * 70, 960)], 4)
                shape(ctx, ell(nx - 10 + k * 70, 990, 22, 32, 12), SKIN_P, 4)
        shape(ctx, [(nx - 80, 690), (nx + 490, 690), (nx + 500, 740), (nx - 80, 740)], cd, 5, smooth=False)
        for px in (nx - 40, nx + 450):
            limb(ctx, [(px, 740), (px, 1408)], 16, cd, ow=4, amp=1)
        box(ctx, nx - 80, 1400, 580, 44, cd, 5)


def lake(ctx, t):
    sky(ctx)
    cloud(ctx, 800, 300, 1.0)
    mountains(ctx, [(560, 720, 420), (180, 480, 300), (960, 560, 330)], 1180)
    for i in range(16):
        px = -40 + i * 76 + 20 * rnd(i, 5)
        ph = 170 + 60 * rnd(i, 6)
        base = 1260
        for k in range(3):
            w = 58 - k * 14
            yb = base - k * ph * 0.28
            shape(ctx, [(px - w, yb), (px, yb - ph * 0.45), (px + w, yb)], PINE, 4.5, smooth=False)
        shape(ctx, [(px - 12, base - ph * 0.72), (px, base - ph * 0.86), (px + 12, base - ph * 0.72)], SNOW, 3,
              smooth=False)
    shape(ctx, [(-60, 1240), (300, 1225), (700, 1250), (1140, 1230), (1140, 1300), (-60, 1300)], SNOW, 5)
    flat(ctx, rectp(-1000, 1290, 3200, 1500, 1), ICE)
    line(ctx, [(-1000, 1292), (2200, 1292)], 5, smooth=False, amp=0)
    for i in range(7):
        y0 = 1360 + i * 80
        x0 = -40 + rnd(i, 8) * 700
        line(ctx, [(x0, y0), (x0 + 120, y0 + 10), (x0 + 260, y0 - 4)], 4, ICE_D, amp=1)
        line(ctx, [(x0 + 300, y0 + 40), (x0 + 360, y0 + 44)], 4, ICE_L, amp=1)
    shape(ctx, [(720, 1600), (820, 1340), (1140, 1300), (1140, 1700)], SNOW, 5)
    for i in range(4):
        shape(ctx, ell(820 + i * 80, 1360 + i * 30, 60, 20, 14), WHITE, 0, None, amp=0)


def camp(ctx, t, high=False, props=True):
    sky(ctx)
    if not high:
        cloud(ctx, 760, 280, 1.0)
        mountains(ctx, [(820, 420, 300), (330, 300, 260)], 1020)
        shape(ctx, [(-100, 1080), (200, 980), (520, 1010), (840, 960), (1180, 1020), (1180, 1100), (-100, 1100)],
              EMR_D, 5)
        flat(ctx, rectp(-1000, 1080, 3200, 1500, 1), GROUND)
        line(ctx, [(-1000, 1082), (2200, 1082)], 5, smooth=False, amp=0)
        shape(ctx, [(900, 1084), (1010, 1084), (840, 1200), (700, 1330), (560, 1330), (720, 1200)], GROUND_L, 4.5)
        shape(ctx, [(330, 1084), (520, 1084), (300, 1500), (120, 1920), (-200, 1920), (-200, 1400)], COB, 5.5)
        for i in range(8):
            k = (t * 0.25 + i / 8) % 1.0
            yy = lerp(1110, 1880, k)
            xx = lerp(380, -60, k) + 40 * rnd(i, 3)
            line(ctx, [(xx, yy), (xx + 60, yy - 4)], 5, ICE_L, amp=0.6)
        for i in range(70):
            px = 200 + rnd(i, 21) * 950
            py = 1100 + rnd(i, 22) * 820
            if px < 420 - (py - 1084) * 0.45:
                continue
            r = 5 + 7 * rnd(i, 23)
            shape(ctx, ell(px, py, r * 1.4, r, 10), GROUND_D if i % 3 else CREAM, 0, None, amp=0)
        tent(ctx, 830, 1230, 220, 190, CREAM)
        tent(ctx, 1010, 1190, 180, 160, WOOD_B)
        sluice(ctx, 1010, 1420, 0.8)
        if props:
            gold_pan(ctx, 700, 1500, 0.6)
            shovel(ctx, 600, 1440, 0.5, 1.35)
            shovel(ctx, 980, 1560, 0.5, -1.2)
    else:
        mountains(ctx, [(700, 220, 300), (250, 170, 240)], 420)
        shape(ctx, [(-100, 430), (300, 360), (700, 400), (1180, 350), (1180, 460), (-100, 460)], EMR_D, 5)
        flat(ctx, rectp(-1000, 440, 3200, 2000, 1), GROUND)
        shape(ctx, [(180, 440), (330, 440), (260, 900), (90, 1500), (-60, 1920), (-200, 1920), (-200, 1300)], COB,
              5.5)
        for i in range(10):
            k = (t * 0.25 + i / 10) % 1.0
            yy = lerp(470, 1880, k)
            xx = lerp(250, -40, k) + 30 * rnd(i, 3)
            line(ctx, [(xx, yy), (xx + 40, yy - 3)], 4, ICE_L, amp=0.6)
        for i in range(90):
            px = 150 + rnd(i, 31) * 1000
            py = 470 + rnd(i, 32) * 1450
            if px < 330 - (py - 440) * 0.2:
                continue
            r = (3 + 5 * rnd(i, 33)) * (0.5 + py / 1920)
            shape(ctx, ell(px, py, r * 1.4, r, 10), GROUND_D if i % 3 else CREAM, 0, None, amp=0)
        tent(ctx, 900, 640, 130, 110, CREAM)
        tent(ctx, 1010, 720, 110, 95, WOOD_B)
