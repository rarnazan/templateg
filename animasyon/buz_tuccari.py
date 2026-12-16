#!/usr/bin/env python3
"""Buz Tüccarı — 60 sn, 9:16, konuşmasız 2D animasyon (Cairo ile kodla çizilir).

Sahne planı: output/buz-tuccari-sahne-promptlari.pdf

Kullanım:
    python animasyon/buz_tuccari.py                     # output/buz-tuccari.mp4
    python animasyon/buz_tuccari.py --still 12.5        # o saniyenin karesini PNG olarak kaydet
    python animasyon/buz_tuccari.py --sheet             # her sahneden kareler (kontrol için)
"""
import argparse
import math
import os
import subprocess
import sys
import tempfile
from multiprocessing import Pool
from pathlib import Path

import cairo

sys.path.insert(0, str(Path(__file__).resolve().parent))
from cizim import *  # noqa: E402,F401,F403

ROOT = Path(__file__).resolve().parent.parent


# ---------------------------------------------------------------- yardımcılar
def camera(ctx, z=1.0, cx=540, cy=960, shake=0.0, t=0.0):
    ctx.translate(W / 2 + shake * math.sin(t * 91), H / 2 + shake * math.cos(t * 77))
    ctx.scale(z, z)
    ctx.translate(-cx, -cy)


def ik(rig, sh, target, l1, l2, bend=1.0, body_dy=0.0):
    """İki kemikli kol için açı hesabı. rig=(x, y, s, face); target dünya koordinatı."""
    x, y, s, face = rig
    tx = (target[0] - x) / (s * face)
    ty = (target[1] - y) / s - body_dy
    dx, dy = tx - sh[0], ty - sh[1]
    d = max(1.0, min(math.hypot(dx, dy), l1 + l2 - 0.5))
    phi = math.atan2(dx, dy)
    ca = clamp((l1 * l1 + d * d - l2 * l2) / (2 * l1 * d), -1, 1)
    cb = clamp((l1 * l1 + l2 * l2 - d * d) / (2 * l1 * l2), -1, 1)
    alpha, beta = math.acos(ca), math.acos(cb)
    return (phi + bend * alpha, -bend * (math.pi - beta))


def mix_angles(a, b, k):
    return (lerp(a[0], b[0], k), lerp(a[1], b[1], k))


def arc_pos(p0, p1, k, hgt):
    x = lerp(p0[0], p1[0], k)
    y = lerp(p0[1], p1[1], k) - hgt * 4 * k * (1 - k)
    return x, y


def bump(t, a, b):
    """a–b arasında 0→1→0."""
    if t <= a or t >= b:
        return 0.0
    return math.sin(math.pi * (t - a) / (b - a))


M_SH_F, M_SH_B = (60, -496), (-60, -496)
M_L = (145, 135)
N_SH_F, N_SH_B = (92, -372), (-92, -372)
N_L = (112, 104)
MN_SH_F, MN_SH_B = (58, -440), (-58, -440)
MN_L = (120, 112)


def breath(ctx, pos, t, every=1.3, offs=0.0, dirx=1):
    k = ((t + offs) % every) / every
    if k < 0.6:
        kk = k / 0.6
        in_device(ctx)
        puff(ctx, pos[0] + dirx * (20 + 60 * kk), pos[1] - 10 - 20 * kk, 14 + 22 * kk,
             (1, 1, 1, 0.85 * (1 - kk)), lw=0, stroke=None)
        ctx.restore()


def swish(ctx, pos, t, a, b, r=70):
    p = prog(t, a, b)
    if 0 < p < 1:
        in_device(ctx)
        for i in range(3):
            ang = -2.4 + i * 0.35
            pts = [(pos[0] + (r + i * 14) * math.cos(ang + j * 0.25), pos[1] + (r + i * 14) * math.sin(ang + j * 0.25))
                   for j in range(4)]
            line(ctx, pts, 5, (1, 1, 1, 1 - p), amp=0)
        ctx.restore()


def ping(ctx, pos, t, t0, r=40):
    p = prog(t, t0, t0 + 0.35)
    if 0 < p < 1:
        in_device(ctx)
        star(ctx, pos[0], pos[1], r * math.sin(math.pi * p), WHITE, rot=p)
        for i in range(6):
            a = i * math.pi / 3
            rr = 20 + 50 * p
            line(ctx, [(pos[0] + rr * math.cos(a), pos[1] + rr * math.sin(a)),
                       (pos[0] + (rr + 18) * math.cos(a), pos[1] + (rr + 18) * math.sin(a))], 4, (1, 1, 1, 1 - p), amp=0)
        ctx.restore()


# ---------------------------------------------------------------- Sahne 1: kasaba sıcaktan kavruluyor (4 sn)
def s1(ctx, t):
    k = ep(t, 1.0, 1.45) - ep(t, 2.1, 2.6)
    shk = 7 if 1.55 <= t < 1.85 else 0
    camera(ctx, lerp(1.3, 2.05, k), lerp(500, 450, k), lerp(1260, 1010, k), shk, t)
    street(ctx, t, near=("merchant", 0))
    heat_lines(ctx, t, [560, 680, 800, 920, 1040, 640, 900], 1160, 1480)
    thermometer(ctx, 450, 1010, lerp(0.42, 1.0, ep(t, 0.25, 1.55)), 0 if t < 1.55 else min(1.0, (t - 1.55) / 0.5))
    if t < 1.7:
        look = (1, -0.4)
    elif t < 3.1:
        look = (1, 0.6)
    else:
        look = (0.7, -0.9)
    head = 0.09 * ep(t, 3.1, 3.4)
    merchant(ctx, 230, 1405, 0.82, crossed=True, look=look, head=head,
             brow=(0, 0.6 + 0.5 * ep(t, 3.1, 3.4)), expr="smirk")
    dog(ctx, 610, 1488, 0.72, t)
    for i in range(3):
        st = 1.65 + 0.28 * i
        p = prog(t, st, st + 1.75)
        if not 0 < p < 1:
            continue
        s = 0.62 + 0.07 * i
        x = lerp(-200, 1320, p)
        y = 1575 + 85 * i
        ph = t * 15 + i
        for j in range(3):
            kk = ((t * 3 + j / 3) % 1.0)
            puff(ctx, x - (70 + 110 * kk) * s, y - 20, (16 + 30 * kk) * s, (GROUND_L[0], GROUND_L[1], GROUND_L[2],
                                                                                1 - kk), lw=2.5)
        hold = None
        if i == 0:
            hold = lambda c, a: shovel(c, 0, 40, 0.75, -2.5)
        elif i == 1:
            hold = lambda c, a: gold_pan(c, 0, 10, 0.8, rot=0.3)
        miner(ctx, x, y, s, i, legs="walk", walk=ph, armF=(0.9 * math.sin(ph), -0.6), armB=(-0.9 * math.sin(ph), -0.6),
              expr="tired", sweat=1.0, t=t, holdF=hold)


# ---------------------------------------------------------------- Sahne 2: herkesin tersine, dağa (6 sn)
def s2(ctx, t):
    if t < 4.95:
        wt = min(t, 3.9)
        mx = 420 + 330 * max(0.0, wt - 0.5)
        my, ms = 1610, 0.8
        if t > 3.9:
            p = ep(t, 3.9, 4.95)
            mx = 1542 + 240 * p
            my = lerp(1610, 1300, p)
            ms = lerp(0.8, 0.42, p)
        cx = clamp(420 + 330 * max(0.0, wt - 0.5) + 60, 430, 1640)
        camera(ctx, 1.3, cx, 1330)
        street(ctx, t, x0=cx - 700, x1=cx + 700, near=("butcher", 0))
        heat_lines(ctx, t, [cx - 300, cx - 100, cx + 150, cx + 380], 1170, 1480)
        for i in range(3):
            bx = 1700 + 260 * i - 150 * t
            miner(ctx, bx, 1205, 0.34, i + 2, face=-1, legs="walk", walk=t * 11 + i, armF=(0.6 * math.sin(t * 11 + i), -0.4),
                  armB=(-0.6 * math.sin(t * 11 + i), -0.4), sweat=1, t=t, holdF=lambda c, a: shovel(c, 0, 40, 0.75, -2.5))
        sh = 5 * math.sin(t * 30)
        neighbor(ctx, 235, 1405, 0.9, 1, expr="laugh", armF=(1.75 + 0.05 * math.sin(t * 20), 0.1),
                 armB=(0.45, -1.9 + 0.1 * math.sin(t * 25)), hat=0.12 * math.sin(t * 14), head=0.04 * sh, t=t)
        ph = t * 9
        cart_s = ms * 0.95
        cr = cart(ctx, mx - 320 * ms, my - 4, cart_s, 1, wheel=mx / 55, empty_items=True)
        tip_lift = ep(t, 2.85, 3.15) - ep(t, 3.45, 3.75)
        mo = merchant(ctx, mx, my, ms, 1, legs="walk", walk=ph, saw_back=True, armB=(-0.75, 0.35),
                      armF=mix_angles((0.35 * math.sin(ph), -0.2), (2.75, 0.55), tip_lift),
                      hat_lift=22 * tip_lift, hat=-0.15 * tip_lift, expr="smirk", look=(1, 0))
        rope(ctx, mo["hB"], cr["tip"], sag=10)
    else:
        camera(ctx, 1.9, 300, 1110)
        street(ctx, t, near=("butcher", 0))
        sh = 7 * math.sin(t * 34)
        no = neighbor(ctx, 235, 1405 + abs(sh) * 0.5, 0.9, 1, expr="laugh", armF=(0.5, -1.8 + 0.12 * math.sin(t * 30)),
                      armB=(2.7, 0.9), hat=0.18 * math.sin(t * 16), head=0.05 * math.sin(t * 34), t=t)
        hx, hy = no["head"]
        in_device(ctx)
        for i in range(2):
            k = ((t * 1.8 + i * 0.5) % 1.0)
            drop(ctx, hx - 70 - 40 * k + i * 140 + 80 * k * i, hy - 20 + 120 * k, 12)
        ctx.restore()


# ---------------------------------------------------------------- Sahne 3: donmuş gölde buz kesmek (8 sn)
def s3(ctx, t):
    camera(ctx, 1.25, 600, 1340)
    lake(ctx, t)
    CX, CY, CS = 880, 1430, 0.78
    slot3 = (CX - 74 * CS, CY - 208 * CS)
    n_ice = 2 if t < 5.95 else 3
    cr = cart(ctx, CX, CY, CS, -1, ice=n_ice, straw_amt=ep(t, 6.0, 6.7), t=t)
    BX, BY = 575, 1585
    # kesik çizgisi
    if t < 3.05:
        p = clamp(t / 3.0)
        per = [(BX - 95, BY - 40), (BX + 95, BY - 40), (BX + 95, BY), (BX - 95, BY), (BX - 95, BY - 40)]
        total = 4
        n = p * total
        pts = [per[0]]
        for i in range(int(n)):
            pts.append(per[i + 1])
        if n < total:
            pts.append(lerp2(per[int(n)], per[int(n) + 1], n - int(n)))
        if len(pts) > 1:
            line(ctx, pts, 5, ICE_D, smooth=False, amp=1)
        for i in range(5):
            kk = (t * 3 + i * 0.2) % 1.0
            star(ctx, BX - 60 + 120 * rnd(i, int(t * 3)), BY - 30 - 60 * kk, 9 * (1 - kk), WHITE)
    elif t < 3.45:
        p = prog(t, 3.0, 3.35)
        ice_block(ctx, BX, BY - 4 - 30 * back_out(p), 190, 74)
        ping(ctx, device(ctx, BX, BY - 60), t, 3.0, 60)
    if t < 3.45:
        saw_off = 0.22 * math.sin(t * 11) if t < 3.0 else 0
        mo = merchant(ctx, 330, 1570, 0.85, 1, legs="kneel", armF=(1.25 + saw_off, -0.55), armB=(1.05 + saw_off, -0.35),
                      holdF=(lambda c, a: (c.rotate(0.42), saw(c, 300))) if t < 3.0 else None,
                      expr="strain" if (t % 1.2) < 0.5 and t < 3 else "focus", look=(1, 0.8))
    elif t < 5.4:
        p = prog(t, 3.45, 5.4)
        mx = lerp(390, 700, p)
        ph = (t - 3.45) * 7

        def hold(c, a):
            tongs(c, 0.55, 90)
            ice_block(c, 8, 175, 190, 74)
        mo = merchant(ctx, mx, 1575, 0.85, 1, legs="walk", walk=ph, armF=(0.55, -0.35), armB=(0.45, -0.25), holdF=hold,
                      lean=-0.12, bob=-6 * abs(math.sin(ph)), expr="strain")
    elif t < 7.3:
        lift = ep(t, 5.4, 5.95)
        if t < 5.95:
            pos = arc_pos((775, 1560), (slot3[0] + 4, slot3[1]), lift, 90)
            ice_block(ctx, pos[0], pos[1], 76 * CS / 0.78 * 1.0, 64)
        clap = bump(t, 6.7, 7.3)
        if t < 6.0:
            armF = (lerp(0.7, 2.3, lift), -0.4)
            armB = (lerp(0.6, 2.1, lift), -0.3)
        elif t < 6.7:
            armF = (1.9 + 0.45 * math.sin(t * 14), -0.3)
            armB = (1.6 + 0.45 * math.sin(t * 14 + 1.5), -0.2)
        else:
            armF = (1.45, -0.9 + 0.3 * math.sin(t * 34))
            armB = (1.25, -0.55)
        mo = merchant(ctx, 690, 1575, 0.85, 1, armF=armF, armB=armB,
                      holdF=(lambda c, a: tongs(c, 0.55, 90)) if t < 6.0 else None,
                      expr="blow" if t > 6.75 else "smirk", look=(1, -0.5))
        if t > 6.7:
            ping(ctx, mo["hF"], t, 6.85, 30)
            ping(ctx, mo["hF"], t, 7.1, 26)
    else:
        mo = merchant(ctx, 650, 1575, 0.85, -1, armF=(2.65, 0.6), armB=(-0.1, 0.2), expr="smirk", look=(1, 0))
        rope(ctx, mo["hF"], cr["tip"], sag=30)
    breath(ctx, mo["mouth"], t, 1.2, dirx=1 if t < 7.3 else -1)
    if t > 6.75:
        breath(ctx, mo["mouth"], t, 0.5, 0.2, dirx=1)


# ---------------------------------------------------------------- Sahne 4: nehirde bitkin madenciler (6 sn)
def s4(ctx, t):
    camera(ctx, 1.3, lerp(500, 600, ep(t, 0, 6)), 1360)
    camp(ctx, t)
    heat_lines(ctx, t, [450, 600, 760, 900, 1040], 1150, 1500, 0.55)
    # A: nehir kenarında diz çökmüş
    ra = -1.45 * ep(t, 1.85, 2.4)
    found = t > 1.35

    def holdA(c, a):
        gold_pan(c, -10, 14, 0.95, flakes=3 if found else 0, rot=0.12 * math.sin(t * 8) if t < 1.35 else 0)
        if 1.35 < t < 1.9:
            star(c, -10, 0, 26 * bump(t, 1.35, 1.9), GOLD_L)
    miner(ctx, 360, 1515, 0.72, 0, face=-1, legs="kneel" if ra > -0.6 else "stand", rot=ra,
          armF=(0.9, -0.3) if ra > -0.6 else (2.4, 0.2), armB=(0.8, -0.2), holdF=holdA if ra > -0.6 else None,
          expr="wow" if 1.35 < t < 1.8 else ("faint" if t > 2.4 else "tired"), sweat=1 if t < 2.4 else 0, t=t)
    if t > 2.4:
        gold_pan(ctx, 250, 1560, 0.7, flakes=3)
    # B: pan ile yelpazelenen
    rb = -1.45 * ep(t, 4.0, 4.6)
    miner(ctx, 650, 1560, 0.74, 1, rot=rb, armF=(2.25 + 0.4 * math.sin(t * 16), 0.5) if rb > -0.5 else (2.6, 0.3),
          armB=(-0.3, 0.3), holdF=(lambda c, a: gold_pan(c, 0, -22, 0.8, rot=1.45)) if rb > -0.5 else None,
          expr="tired" if t < 4.6 else "faint", sweat=1 if t < 4.6 else 0, t=t)
    # C: sıcak su içip tüküren
    rc = -1.45 * ep(t, 4.5, 5.1)
    drink = ep(t, 2.2, 2.6) - ep(t, 3.1, 3.4)
    expr = "tired"
    if 2.6 < t < 3.15:
        expr = "puff"
    elif 3.15 <= t < 4.5:
        expr = "grimace"
    elif t >= 5.1:
        expr = "faint"
    co = miner(ctx, 880, 1700, 0.8, 2, face=-1, rot=rc,
               armF=mix_angles((0.4, -0.3), (2.75, -1.2), drink) if rc > -0.5 else (2.4, 0.2), armB=(-0.25, 0.2),
               head=-0.25 * drink, holdF=(lambda c, a: canteen(c, steam=1.0, t=t)) if rc > -0.5 else None,
               expr=expr, sweat=1 if t < 4.5 else 0, t=t)
    if 3.15 < t < 3.9:
        mx, my = co["mouth"]
        in_device(ctx)
        for i in range(9):
            k = prog(t, 3.15 + i * 0.03, 3.6 + i * 0.03)
            if 0 < k < 1:
                drop(ctx, mx - 220 * k * (0.6 + 0.08 * i), my - 60 * math.sin(math.pi * k) + 90 * k * k, 8, ICE)
        ctx.restore()


# ---------------------------------------------------------------- Sahne 5: saman açılıyor: buz! (6 sn)
def s5(ctx, t):
    p = ep(t, 0, 2.0)
    cxw, cyw, cs = lerp(930, 640, p), lerp(1150, 1360, p), lerp(0.38, 0.8, p)
    push = ep(t, 2.6, 3.4) if t < 3.6 else 0
    camera(ctx, lerp(1.25, 1.95, push), lerp(560, cxw - 30, push), lerp(1310, cyw - 190, push))
    camp(ctx, t)
    heat_lines(ctx, t, [450, 620, 800, 980], 1150, 1500, 0.4)
    glow = ep(t, 2.3, 2.8)
    cr = cart(ctx, cxw, cyw, cs, -1, wheel=-p * 9, ice=3, straw_amt=1.0 if t < 2.25 else 0, glow=glow, t=t)
    if t < 2.0:
        ph = t * 9
        mo = merchant(ctx, cxw - 310 * cs, cyw + 6, cs, -1, legs="walk", walk=ph, armF=(2.6, 0.6),
                      armB=(-0.4 * math.sin(ph), -0.2), expr="smirk", look=(1, 0))
        rope(ctx, mo["hF"], cr["tip"], sag=16)
    else:
        yank = ep(t, 2.05, 2.3)
        mx, my, ms = cxw - 260 * cs, cyw + 6, cs
        down = ep(t, 2.8, 3.3)
        gest = ep(t, 4.7, 5.0)
        armF = mix_angles(mix_angles((1.5, -0.25), (3.0, -0.55), yank), mix_angles((0.25, -0.3), (1.4, -0.3), gest), down)
        merchant(ctx, mx, my, ms, 1, armF=armF, armB=(-0.3, 0.3),
                 expr="smirk" if t < 2.6 else "wink" if 3.6 < t < 4.0 else "smirk", look=(1, -0.3), brow=(0, 1))
    if 2.2 < t < 3.4:
        for i in range(16):
            k = prog(t, 2.22 + 0.01 * i, 3.3)
            if 0 < k < 1:
                x0, y0 = cxw - 100 * cs + 200 * cs * rnd(i, 51), cyw - 230 * cs
                vx = -300 + 700 * rnd(i, 52)
                vy = -700 - 400 * rnd(i, 53)
                x = x0 + vx * k
                y = y0 + vy * k + 1400 * k * k
                ctx.save()
                ctx.translate(x, y)
                ctx.rotate(k * 9 + i)
                line(ctx, [(-16, 0), (16, 3)], 7, INK, amp=0)
                line(ctx, [(-16, 0), (16, 3)], 4, GOLD, amp=0)
                ctx.restore()
    if t > 2.5:
        for i in range(9):
            k = ((t - 2.5) * 0.32 + i / 9) % 1.0
            x = lerp(cxw - 80, -80, k)
            y = cyw + 20 + 380 * k + 20 * math.sin(i + t * 2)
            puff(ctx, x, y, 34 + 46 * k, (1, 1, 1, 0.55 * glow * math.sin(math.pi * k)), lw=0, stroke=None)
    # ön plandaki madenciler
    up = ep(t, 3.75, 4.5)
    for i, (x, y) in enumerate(((190, 1850), (540, 1900), (890, 1860))):
        r = -1.45 * (1 - up)
        mo = miner(ctx, x, y, 0.7, i, face=1 if i != 2 else -1, legs="sit", rot=r,
                   head=0.25 * ep(t, 3.6, 3.75) * (1 - up) if t < 4.5 else 0,
                   expr="faint" if t < 3.6 else "wow", look=(0.3 if i == 0 else -0.3, -1), armF=(0.3, -0.3),
                   armB=(-0.5, 0.2), shadow=False, t=t)
        swish(ctx, mo["head"], t, 3.6, 3.95)
    # tezgâh + terazi
    if t > 4.6:
        k = prog(t, 4.6, 5.1)
        dy = -500 * (1 - back_out(k)) if k < 1 else 0
        TX, TY = 470, 1500
        ctx.save()
        ctx.translate(0, dy)
        for lx in (TX - 120, TX + 120):
            line(ctx, [(lx, TY - 70), (lx, TY)], 12)
            line(ctx, [(lx, TY - 70), (lx, TY)], 6, WOOD_D)
        box(ctx, TX - 150, TY - 92, 300, 24, WOOD, 5)
        ctx.restore()
        k2 = prog(t, 4.9, 5.4)
        if k2 > 0:
            dy2 = -500 * (1 - back_out(k2)) if k2 < 1 else 0
            scale_(ctx, TX, TY - 92 + dy2, 0.4, 0.0)
        if t > 5.05:
            ping(ctx, device(ctx, TX, TY - 95), t, 5.05, 30)


# ---------------------------------------------------------------- yakın plan tezgâh (sahne 6 ve 8)
SC_X, SC_Y, SC_S = 540, 1500, 1.15
PAN_L = (SC_X - 172 * SC_S, SC_Y + (-300 + 118) * SC_S)
PAN_R = (SC_X + 172 * SC_S, SC_Y + (-300 + 118) * SC_S)


def pan_pos(side, tilt):
    sx = -1 if side == "L" else 1
    return (SC_X + sx * 172 * math.cos(tilt) * SC_S, SC_Y + (-300 + sx * 172 * math.sin(tilt) + 118) * SC_S)


def closeup_bg(ctx, t):
    ctx.save()
    camera(ctx, 2.5, 640, 1250)
    camp(ctx, t, props=False)
    cart(ctx, 640, 1360, 0.8, -1, ice=2, glow=0.5, t=t, shaft=False)
    ctx.restore()
    flat(ctx, rectp(0, 0, W, H, 1), (1, 0.85, 0.9, 0.18))
    # ön planı biraz büyüt ve aşağı al
    ctx.translate(540, 700)
    ctx.scale(1.12, 1.12)
    ctx.translate(-540, -700)


def counter_fg(ctx):
    box(ctx, -20, SC_Y, W + 40, 50, WOOD_D, 6)
    box(ctx, -20, SC_Y + 50, W + 40, H - SC_Y, WOOD, 6)
    for i in range(1, 6):
        line(ctx, [(0, SC_Y + 50 + i * 90), (W, SC_Y + 50 + i * 90)], 4, WOOD_D, smooth=False)


M_RIG6 = (170, 2270, 2.0, 1)
TONG = 200  # maşa ucunun elden uzaklığı (dünya px)


def s6(ctx, t):
    closeup_bg(ctx, t)
    tilt = 0.0
    tilt += 0.16 * ep(t, 2.6, 2.85)
    tilt -= 0.16 * ep(t, 3.3, 3.55) * (1 + 0.25 * math.sin(max(0, t - 3.3) * 18) * math.exp(-max(0, t - 3.3) * 5))
    tilt += 0.16 * ep(t, 3.75, 3.95)
    tilt -= 0.16 * ep(t, 4.85, 5.1)
    pl, pr = pan_pos("L", tilt), pan_pos("R", tilt)
    lload = "ice" if 3.3 <= t < 3.75 else None
    rload = "flake" if 2.6 <= t < 4.85 else None
    # tüccar
    rest = (0.35, -1.2)
    if t < 1.0:
        aF = rest
    elif t < 2.0:
        aF = mix_angles(rest, ik(M_RIG6, M_SH_F, (480, 1190), *M_L, bend=-1), ep(t, 1.1, 1.4))
    elif t < 2.6:
        aF = mix_angles(ik(M_RIG6, M_SH_F, (480, 1190), *M_L, bend=-1), ik(M_RIG6, M_SH_F, (330, 1230), *M_L, bend=-1),
                        ep(t, 2.0, 2.3))
    elif t < 3.6:
        aF = mix_angles(ik(M_RIG6, M_SH_F, (330, 1230), *M_L, bend=-1),
                        ik(M_RIG6, M_SH_F, (pl[0], pl[1] - TONG + 10), *M_L, bend=-1), ep(t, 2.6, 3.2))
    elif t < 4.1:
        aF = mix_angles(ik(M_RIG6, M_SH_F, (pl[0], pl[1] - TONG + 10), *M_L, bend=-1),
                        ik(M_RIG6, M_SH_F, (705, 1350 - 126 - TONG), *M_L, bend=-1), ep(t, 3.7, 4.0))
    else:
        aF = mix_angles(ik(M_RIG6, M_SH_F, (705, 1350 - 126 - TONG), *M_L, bend=-1), rest, ep(t, 4.1, 4.5))
    holds_ice = 2.0 <= t < 3.25 or 3.7 <= t < 4.0
    holdF = None
    if 2.0 <= t < 4.1:
        def holdF(c, a, hi=holds_ice):
            tongs(c, 0.25 if hi else 0.5, 90)
            if hi:
                ice_block(c, 4, 124, 40, 34)
    shake = 0.14 * math.sin((t - 1.1) * 20) * bump(t, 1.1, 2.0)
    look = (1, 0) if t < 4.6 else ((-0.8, 0.6) if t < 5.4 else (0, 0))
    merchant(ctx, *M_RIG6[:3], 1, armF=aF, armB=(-0.2, 0.3), holdF=holdF, head=shake, look=look,
             expr="smirk", brow=(0, 0.9))
    # madenci
    MR = (910, 2160, 2.0, -1)
    if t < 1.0:
        aM = ik(MR, MN_SH_F, (700, 1420), *MN_L, bend=1)
        holdM = lambda c, a: coins(c)
    elif t < 2.0:
        aM = mix_angles(ik(MR, MN_SH_F, (700, 1420), *MN_L, bend=1), (0.4, -0.3), ep(t, 1.3, 1.7))
        holdM = (lambda c, a: coins(c)) if t < 1.5 else None
    elif t < 2.6:
        aM = mix_angles((0.4, -0.3), ik(MR, MN_SH_F, (pr[0], pr[1] - 24), *MN_L, bend=1), ep(t, 2.0, 2.5))
        holdM = lambda c, a: gold_lump(c, 0, -6, 12, t)
    elif t < 3.5:
        aM = mix_angles(ik(MR, MN_SH_F, (pr[0], pr[1] - 24), *MN_L, bend=1), (0.4, -0.3), ep(t, 2.7, 3.1))
        holdM = None
    elif t < 4.05:
        aM = mix_angles((0.4, -0.3), ik(MR, MN_SH_F, (700, 1420), *MN_L, bend=1), ep(t, 3.4, 3.7))
        holdM = lambda c, a: cup(c, 0, 40, 0.9, ice=t >= 4.0)
    else:
        aM = mix_angles(ik(MR, MN_SH_F, (700, 1420), *MN_L, bend=1), ik(MR, MN_SH_F, (840, 1250), *MN_L, bend=1),
                        ep(t, 4.05, 4.35))
        holdM = lambda c, a: cup(c, 0, 40, 0.9, ice=True, fog=1, t=t)
    happy = t > 4.4
    mo = miner(ctx, *MR[:3], 1, face=-1, armF=aM, armB=(-0.2, 0.3), holdF=holdM, head=-0.2 * ep(t, 4.1, 4.4),
               expr="happy" if happy else ("tired" if t < 2.6 else "wow"), sweat=0 if happy else 1, t=t)
    if happy:
        hx, hy = mo["head"]
        in_device(ctx)
        for i in range(4):
            k = ((t * 0.9 + i * 0.25) % 1.0)
            pts = [(hx - 100 + i * 60 + 10 * math.sin(j + t * 5), hy - 60 - k * 220 - j * 22) for j in range(5)]
            line(ctx, pts, 7, (1, 1, 1, 0.8 * math.sin(math.pi * k)), amp=0)
        ctx.restore()
    if 4.0 <= t < 4.3:
        for i in range(5):
            k = prog(t, 4.0, 4.3)
            drop(ctx, 705 + (i - 2) * 26 * (1 + k), 1240 - 70 * math.sin(math.pi * k) + i * 3, 9, ICE)
    scale_(ctx, SC_X, SC_Y, SC_S, tilt, lload, rload, t)
    fill = 0.18 + 0.1 * ep(t, 5.35, 5.5)
    counter_fg(ctx)
    chest(ctx, 115, SC_Y + 30, 0.75, fill, t)
    if 4.85 < t < 5.4:
        k = prog(t, 4.85, 5.35)
        x, y = arc_pos(pr, (115, SC_Y - 120), ease(k), 260)
        gold_lump(ctx, x, y, 12, t)
    ping(ctx, device(ctx, 115, SC_Y - 120), t, 5.35, 60)


# ---------------------------------------------------------------- Sahne 7: kuyruk nehir boyunca (8 sn)
def s7(ctx, t):
    k = ep(t, 4.0, 8.0)
    camera(ctx, lerp(1, 2.3, k), lerp(540, 600, k), lerp(960, 1610, k))
    camp(ctx, t, high=True)
    N = 13

    def qpos(i):
        u = (i + 1) / (N + 1)
        return (540 + 230 * math.sin(u * 5.2 + 0.25), 1625 - 1090 * u, 0.4 - 0.26 * u)

    def spos(i):
        y = 560 + rnd(i, 42) * 880
        x = 380 + rnd(i, 41) * 640
        return (x, y, 0.13 + 0.27 * (y - 440) / 1480)

    people = []
    for i in range(N):
        start = 1.0 + 0.12 * i
        sx, sy, ss = spos(i)
        qx, qy, qs = qpos(i)
        p = ep(t, start, start + 1.5)
        x, y, s = lerp(sx, qx, p), lerp(sy, qy, p), lerp(ss, qs, p)
        people.append((y, i, x, s, p, start, sx, sy, ss, qx))
    for i in range(N):
        sx, sy, ss = spos(i)
        if t > 1.0 + 0.12 * i:
            shovel(ctx, sx + 40 * ss, sy, ss * 1.2, 1.4 + 0.3 * rnd(i, 9))
    for y, i, x, s, p, start, sx, sy, ss, qx in sorted(people):
        if t < start:
            dig = math.sin(t * 7 + i)
            miner(ctx, x, y, s, i, face=1 if i % 2 else -1, armF=(0.7 + 0.4 * dig, -0.6), armB=(0.5 + 0.4 * dig, -0.4),
                  holdF=lambda c, a: shovel(c, 0, 0, 0.8, 0.5), sweat=1, t=t, expr="tired")
        elif p < 1:
            ph = t * 14 + i
            miner(ctx, x, y, s, i, face=1 if qx > sx else -1, legs="walk", walk=ph,
                  armF=(0.9 * math.sin(ph), -0.6), armB=(-0.9 * math.sin(ph), -0.6), expr="wow", t=t)
        else:
            step = 6 * abs(math.sin((t - 3) * math.pi / 0.55)) if t > 3 else 0
            miner(ctx, x, y - step * s, s, i, face=-1 if x > 540 else 1, expr="wow" if i > 0 else "happy",
                  armF=(0.3, -0.3), armB=(-0.3, 0.3), t=t)
    # tezgâh, tüccar, sandık
    merchant(ctx, 470, 1700, 0.42, 1, armF=(1.4 + 0.3 * math.sin(t * 9), -0.6), armB=(-0.2, 0.3), expr="smirk",
             shadow=False)
    for lx in (400, 640):
        line(ctx, [(lx, 1660), (lx, 1720)], 8)
    box(ctx, 380, 1640, 280, 26, WOOD, 4.5)
    box(ctx, 390, 1666, 260, 54, WOOD_D, 4.5)
    scale_(ctx, 520, 1640, 0.18, 0.08 * math.sin(t * 6))
    fill = lerp(0.12, 1.05, ep(t, 3.0, 8.0))
    chest(ctx, 720, 1735, 0.5, fill, t)
    for j in range(10):
        tj = 3.0 + 0.5 * j
        kk = prog(t, tj, tj + 0.4)
        if 0 < kk < 1:
            x, y = arc_pos((600, 1600), (720, 1660 - 60 * fill), ease(kk), 120)
            gold_lump(ctx, x, y, 9, spark=False)
        ping(ctx, device(ctx, 720, 1660 - 60 * fill), t, tj + 0.4, 34)


# ---------------------------------------------------------------- Sahne 8: gülen komşu kuyruğun sonunda (6 sn)
def s8(ctx, t):
    sh = 9 if 1.9 <= t < 2.15 else 0
    ctx.save()
    camera(ctx, 1, 540, 960, sh, t)
    closeup_bg(ctx, t)
    tilt = 0.42 * back_out(prog(t, 1.9, 2.1), 2.4) if t >= 1.9 else 0.0
    tilt -= 0.42 * ep(t, 5.35, 5.6)
    pl, pr = pan_pos("L", tilt), pan_pos("R", tilt)
    rload = "nugget" if 1.9 <= t < 5.35 else None
    lload = "chip" if 3.9 <= t < 4.6 else None
    BLK = (335, SC_Y)
    rest = (0.35, -1.2)
    if t < 3.0:
        aF = rest
    elif t < 3.5:
        aF = mix_angles(rest, ik(M_RIG6, M_SH_F, (BLK[0] + 6, BLK[1] - 66 - TONG + 14), *M_L, bend=-1), ep(t, 3.0, 3.35))
    elif t < 4.0:
        aF = mix_angles(ik(M_RIG6, M_SH_F, (BLK[0] + 6, BLK[1] - 66 - TONG + 14), *M_L, bend=-1),
                        ik(M_RIG6, M_SH_F, (pl[0], pl[1] - TONG + 10), *M_L, bend=-1), ep(t, 3.5, 3.85))
    elif t < 4.6:
        aF = ik(M_RIG6, M_SH_F, (pl[0], pl[1] - TONG + 10), *M_L, bend=-1)
    else:
        aF = mix_angles(ik(M_RIG6, M_SH_F, (pl[0], pl[1] - TONG + 10), *M_L, bend=-1), rest, ep(t, 4.6, 5.0))
    holdF = None
    if 3.0 <= t < 4.6:
        def holdF(c, a):
            tongs(c, 0.15, 90)
            if 3.4 <= t < 3.9:
                ice_block(c, 0, 122, 10, 9)
    flick = 4.4 < t < 4.6
    look = (1, 0.1) if t < 4.6 else (1, -0.2)
    merchant(ctx, *M_RIG6[:3], 1, armF=aF, armB=(-0.2, 0.3), holdF=holdF, look=look,
             brow=(0, 0.6 + 0.6 * ep(t, 2.1, 2.4)), head=0.06 * ep(t, 2.1, 2.5) - (0.08 if flick else 0),
             expr="smirk")
    # komşu
    NR = (905, 2060, 2.0, -1)
    if t < 1.2:
        wipe = math.sin(t * 14)
        aN = ik(NR, N_SH_F, (850 + 45 * wipe, 1060), *N_L, bend=1)
        holdN = lambda c, a: shape(c, [(-30, -10), (26, -16), (34, 30), (-20, 40)], WHITE, 4)
    elif t < 1.9:
        aN = mix_angles(ik(NR, N_SH_F, (850, 1060), *N_L, bend=1), ik(NR, N_SH_F, (pr[0] + 10, pr[1] - 50), *N_L, bend=1),
                        ep(t, 1.2, 1.8))
        holdN = lambda c, a: gold_lump(c, -6, 0, 44, t)
    elif t < 2.6:
        aN = mix_angles(ik(NR, N_SH_F, (pr[0] + 10, pr[1] - 50), *N_L, bend=1), (0.4, -0.4), ep(t, 2.0, 2.4))
        holdN = None
    elif t < 4.6:
        aN = (0.4, -0.4)
        holdN = None
    elif t < 5.05:
        aN = mix_angles((0.4, -0.4), ik(NR, N_SH_F, (720, 1340), *N_L, bend=1), ep(t, 4.6, 4.9))
        holdN = (lambda c, a: ice_block(c, 0, -10, 10, 9)) if t > 4.85 else None
    else:
        aN = mix_angles(ik(NR, N_SH_F, (720, 1340), *N_L, bend=1), ik(NR, N_SH_F, (860, 1240), *N_L, bend=1),
                        ep(t, 5.05, 5.3))
        holdN = (lambda c, a: ice_block(c, 0, -10, 10, 9)) if t < 5.3 else None
    if t < 3.9:
        e = "sheepish"
    elif t < 5.3:
        e = "shock"
    else:
        e = "relief"
    shrug = bump(t, 4.55, 5.0)
    neighbor(ctx, *NR[:3], -1, expr=e, armF=aN, armB=(lerp(-0.3, -2.2, shrug), lerp(0.3, 1.2, shrug)), holdF=holdN,
             droop=ep(t, 3.95, 4.2) * (1 - ep(t, 5.3, 5.6)), hat=0.18, sweat=1 if t < 5.3 else 0, t=t,
             look=(1, 0.4) if t < 3.9 else (0.6, 0.4), shadow=False)
    if 4.45 < t < 4.85:
        kk = prog(t, 4.45, 4.85)
        x, y = arc_pos((pl[0], pl[1] - 10), (720, 1330), kk, 200)
        ice_block(ctx, x, y, 10, 9)
    scale_(ctx, SC_X, SC_Y, SC_S, tilt, lload, rload, t)
    counter_fg(ctx)
    ice_block(ctx, BLK[0], BLK[1] + 8, 110, 66)
    chest(ctx, 115, SC_Y + 30, 0.75, 0.9, t)
    if 5.35 < t < 5.85:
        k = prog(t, 5.35, 5.8)
        x, y = arc_pos(pr, (115, SC_Y - 160), ease(k), 280)
        gold_lump(ctx, x, y, 40, t)
    ping(ctx, device(ctx, 115, SC_Y - 160), t, 5.8, 80)
    ctx.restore()


# ---------------------------------------------------------------- Sahne 9: final (10 sn)
def s9(ctx, t):
    k = ep(t, 3.0, 7.0)
    camera(ctx, lerp(1.7, 1.15, k), lerp(450, 540, k), lerp(1420, 1260, k))
    camp(ctx, t)
    heat_lines(ctx, t, [640, 780, 920, 1060], 1100, 1320, 0.5)
    for i in range(4):
        x = 640 + i * 120
        dig = math.sin(t * 6 + i * 1.7)
        hold = (lambda c, a: shovel(c, 0, 0, 0.8, 0.5)) if i % 2 == 0 else (lambda c, a: gold_pan(c, 0, 10, 0.8,
                                                                                               rot=0.4 * math.sin(t * 9)))
        miner(ctx, x, 1185 + (i % 2) * 30, 0.3, i, face=-1 if i % 2 else 1,
              armF=(0.8 + 0.4 * dig, -0.6) if i % 2 == 0 else (1.6 + 0.3 * math.sin(t * 9), -0.4),
              armB=(0.6 + 0.4 * dig, -0.4), holdF=hold, sweat=1, t=t, expr="tired")
    cart(ctx, 760, 1560, 0.85, 1, ice=0, shaft=False)
    parasol(ctx, (300, 1700), (420, 930), 270)
    CHX, CHY, CHS = 450, 1700, 1.6
    chest(ctx, CHX, CHY, CHS, 1.0, t)
    MRIG = (450, 1790, 0.95, 1)
    CUBE = (545, 1362)
    rest = (0.55, -1.0)
    reach = (CUBE[0] - 4, CUBE[1] - 110)
    over_cup = (316, 1178)
    cup_rest = (310, 1395)
    if t < 0.8:
        aF = mix_angles(rest, ik(MRIG, M_SH_F, reach, *M_L, bend=-1), ep(t, 0.1, 0.7))
    elif t < 1.4:
        aF = mix_angles(ik(MRIG, M_SH_F, reach, *M_L, bend=-1), ik(MRIG, M_SH_F, over_cup, *M_L, bend=1), ep(t, 0.85, 1.35))
    elif t < 2.6:
        aF = mix_angles(ik(MRIG, M_SH_F, over_cup, *M_L, bend=1), rest, ep(t, 1.8, 2.5))
    else:
        aF = rest
    toast = ep(t, 7.0, 8.2)
    aB = mix_angles(ik(MRIG, M_SH_B, cup_rest, *M_L, bend=1), ik(MRIG, M_SH_B, (292, 1150), *M_L, bend=1), toast)
    has_ice = t >= 1.6
    holdF = None
    if t < 2.6:
        def holdF(c, a):
            tongs(c, 0.2 if 0.75 <= t < 1.4 else 0.5, 90)
            if 0.75 <= t < 1.4:
                ice_block(c, 4, 124, 34, 28)
    if t < 0.75:
        ice_block(ctx, *CUBE, 34, 28, glow=0.5, t=t)
    mo = merchant(ctx, *MRIG[:3], 1, legs="sitfront", legswing=t * 2.5, armF=aF, armB=aB, holdF=holdF,
                  holdB=lambda c, a: cup(c, 0, 50, 0.95, ice=has_ice, fog=ep(t, 1.6, 2.2), t=t),
                  expr="wink" if 8.5 <= t < 9.6 else "smirk", brow=(0, 0.7 + 0.6 * toast),
                  look=(0.2, -0.1) if t > 3 else (1, 0.3), head=-0.06 * toast, shadow=False)
    if 1.4 <= t < 1.6:
        kk = prog(t, 1.4, 1.6)
        ice_block(ctx, over_cup[0] + 4, lerp(over_cup[1] + 120, cup_rest[1] - 30, kk * kk), 34, 28)
    if 1.6 <= t < 1.95:
        kk = prog(t, 1.6, 1.95)
        for i in range(6):
            drop(ctx, cup_rest[0] + (i - 2.5) * 16 * (1 + kk * 2), cup_rest[1] - 60 - 70 * math.sin(math.pi * kk), 6, ICE)
    ctx.save()
    ctx.scale(1, 1)
    shadow(ctx, 450, 1795, 170, 200)
    ctx.restore()
    bucket(ctx, 450, 1795, 0.95)
    ping(ctx, mo["hB"], t, 1.6, 34)
    if 8.5 <= t < 9.1:
        hx, hy = mo["head"]
        ping(ctx, (hx + 40, hy - 10), t, 8.55, 40)


SCENES = [(s1, 4), (s2, 6), (s3, 8), (s4, 6), (s5, 6), (s6, 6), (s7, 8), (s8, 6), (s9, 10)]
TOTAL = sum(d for _, d in SCENES) * FPS
FREEZE = (sum(d for _, d in SCENES) - 0.6) * FPS  # son poz donar


def draw_frame(frame):
    f = min(frame, int(FREEZE))
    G["f"] = f
    t = f / FPS
    acc = 0.0
    for fn, d in SCENES:
        if t < acc + d or fn is SCENES[-1][0]:
            lt = t - acc
            break
        acc += d
    surf = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H)
    ctx = cairo.Context(surf)
    ctx.set_source_rgb(1, 1, 1)
    ctx.paint()
    fn(ctx, lt)
    return surf


def render_chunk(args):
    a, b, out = args
    p = subprocess.Popen(
        ["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr0", "-s", f"{W}x{H}", "-r", str(FPS),
         "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", out],
        stdin=subprocess.PIPE)
    for fr in range(a, b):
        surf = draw_frame(fr)
        surf.flush()
        p.stdin.write(bytes(surf.get_data()))
    p.stdin.close()
    p.wait()
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--still", type=float, help="Bu saniyenin karesini PNG kaydet")
    ap.add_argument("--sheet", action="store_true")
    ap.add_argument("--out", default=str(ROOT / "output" / "buz-tuccari.mp4"))
    ap.add_argument("--jobs", type=int, default=os.cpu_count() or 4)
    a = ap.parse_args()
    if a.still is not None:
        path = Path(a.out).with_suffix(f".{a.still:05.2f}.png")
        draw_frame(int(round(a.still * FPS))).write_to_png(str(path))
        print(path)
        return
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        n = a.jobs
        step = math.ceil(TOTAL / n)
        jobs = [(i * step, min(TOTAL, (i + 1) * step), os.path.join(td, f"part{i:02d}.mp4")) for i in range(n)]
        with Pool(n) as pool:
            parts = pool.map(render_chunk, jobs)
        lst = os.path.join(td, "list.txt")
        Path(lst).write_text("".join(f"file '{p}'\n" for p in parts))
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy",
                        "-movflags", "+faststart", a.out], check=True)
    print(f"✓ Video hazır: {a.out}")


if __name__ == "__main__":
    main()
