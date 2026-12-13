# PYX Standard UI / HUD / Typography Library (320x240 PSX-native)
# Always renders inside the 320x240 framebuffer (never uses crisp_text).

from pyx import *

# Canonical PSX palette
COL_BG_MODAL = 0xd80c101a
COL_BG_HUD = 0xb80c101a
COL_BORDER = 0x324664
COL_SHADOW = 0x080c14

COL_GOLD = 0xffe058
COL_GREEN = 0x62f29c
COL_CYAN = 0x58d8ff
COL_RED = 0xff4852
COL_BODY = 0xe4ecf6
COL_MUTED = 0x8ea4be
COL_DARK = 0x161c2a


def ui_text(s, x, y, col=0xe4ecf6, small=False, scale=1, shadow=True):
    text(str(s), int(x), int(y), col, small=small, scale=scale, center=False, shadow=shadow)


def ui_ctext(s, y, col=0xe4ecf6, cx=160, small=False, scale=1, shadow=True):
    text(str(s), int(cx), int(y), col, small=small, scale=scale, center=True, shadow=shadow)


def ui_rtext(s, right_x, y, col=0xe4ecf6, small=False, scale=1, shadow=True):
    w = text_width(str(s), small=small, scale=scale)
    text(str(s), int(right_x) - w, int(y), col, small=small, scale=scale, center=False, shadow=shadow)


def ui_title(s, y, col=0xffe058, cx=160):
    text(str(s), int(cx), int(y), col, small=False, scale=2, center=True, shadow=True)


def ui_outline(x, y, w, h, col=0x324664, thick=1):
    ix, iy, iw, ih = int(x), int(y), int(w), int(h)
    for i in range(thick):
        rect(ix + i, iy + i, iw - i * 2, 1, col)
        rect(ix + i, iy + ih - 1 - i, iw - i * 2, 1, col)
        rect(ix + i, iy + i, 1, ih - i * 2, col)
        rect(ix + iw - 1 - i, iy + i, 1, ih - i * 2, col)


def ui_panel(x, y, w, h, accent=0xffe058, bg=0xd80c101a):
    ix, iy, iw, ih = int(x), int(y), int(w), int(h)
    rect(ix, iy, iw, ih, bg)
    ui_outline(ix, iy, iw, ih, COL_BORDER, 1)
    if accent is not None:
        rect(ix, iy, iw, 2, accent)


def ui_topbar(left="", center="", right="", height=18, progress=None, prog_col=0x58d8ff, urgent=False):
    rect(0, 0, 320, height, COL_BG_HUD)
    rect(0, height - 1, 320, 1, COL_RED if urgent else COL_BORDER)
    ty = 3 if height >= 16 else 2
    if left:
        ui_text(left, 6, ty, COL_BODY)
    if center:
        cc = COL_RED if (urgent and int(t() * 8) % 2 == 0) else COL_GOLD
        ui_ctext(center, ty, cc)
    if right:
        ui_rtext(right, 314, ty, COL_CYAN)
    if progress is not None:
        p = 0.0 if progress < 0.0 else (1.0 if progress > 1.0 else progress)
        rect(0, height - 2, int(320 * p), 2, COL_RED if urgent else prog_col)


def ui_bar(x, y, w, h, val, vmax, col=0x62f29c, trail_val=None, bg=0x161c2a):
    ix, iy, iw, ih = int(x), int(y), int(w), int(h)
    frac = 0.0 if vmax <= 0 else (0.0 if val < 0 else (1.0 if val > vmax else val / vmax))
    rect(ix, iy, iw, ih, bg)
    if trail_val is not None and vmax > 0:
        tf = 0.0 if trail_val < 0 else (1.0 if trail_val > vmax else trail_val / vmax)
        if tf > frac:
            rect(ix + 1, iy + 1, int((iw - 2) * tf), max(1, ih - 2), COL_GOLD)
    fill_w = int((iw - 2) * frac)
    if fill_w > 0:
        rect(ix + 1, iy + 1, fill_w, max(1, ih - 2), col)
    ui_outline(ix, iy, iw, ih, COL_BORDER, 1)


def ui_hit(x, y, w, h):
    mx, my = mouse_x(), mouse_y()
    return x <= mx <= x + w and y <= my <= y + h


def ui_button(x, y, w, h, label, hovered=False, active=False, accent=0xffe058):
    ix, iy, iw, ih = int(x), int(y), int(w), int(h)
    bg = 0xe8243248 if active else (0xe01c283c if hovered else 0xd0121826)
    bd = accent if (hovered or active) else COL_BORDER
    rect(ix, iy, iw, ih, bg)
    ui_outline(ix, iy, iw, ih, bd, 1)
    if hovered or active:
        rect(ix + 1, iy + 1, iw - 2, 1, accent)
    ty = iy + (ih - 11) // 2
    tc = accent if (hovered or active) else COL_BODY
    ui_ctext(label, ty, tc, cx=ix + iw // 2)
    return hovered and mouse_btnp(0)


def ui_hint_bar(msg, hidden=False):
    if hidden or not msg:
        return
    rect(0, 226, 320, 14, COL_BG_HUD)
    rect(0, 226, 320, 1, COL_BORDER)
    ui_ctext(msg, 230, COL_MUTED, small=True)


def ui_edge_flash(col, thickness=4):
    th = int(thickness)
    if th <= 0:
        return
    rect(0, 0, 320, th, col)
    rect(0, 240 - th, 320, th, col)
    rect(0, th, th, 240 - th * 2, col)
    rect(320 - th, th, th, 240 - th * 2, col)


def ui_verb_flash(verb, subtitle="", progress=0.0, accent=0xffe058):
    # WarioWare-style punchy centered verb flash over the live 3D scene
    band_h = 46 if subtitle else 34
    by = 120 - band_h // 2
    rect(0, by, 320, band_h, 0xc80a0e18)
    rect(0, by, 320, 2, accent)
    rect(0, by + band_h - 2, 320, 2, accent)
    # Slight pop scale on entry
    ui_title(verb, by + 6, accent)
    if subtitle:
        ui_ctext(subtitle, by + 33, COL_BODY, small=True)


def ui_title_screen(title, subtitle="", controls="", prompt="SPACE OR CLICK TO PLAY", accent=0xffe058):
    # Leaves center 3D scene open so players see the live game world immediately
    ui_panel(20, 12, 280, 54 if subtitle else 42, accent=accent)
    ui_title(title, 18, accent)
    if subtitle:
        ui_ctext(subtitle, 47, COL_BODY, small=True)
    ui_panel(20, 178, 280, 48, accent=COL_CYAN)
    if controls:
        ui_ctext(controls, 186, COL_MUTED, small=True)
    pulse = COL_GREEN if int(t() * 3) % 2 == 0 else COL_GOLD
    ui_ctext(prompt, 204, pulse)


def ui_game_over_modal(headline, score, detail="", stats=None, best=None, accent=0xffe058, allow_retry=True):
    # Strictly inside y=24..196 so the host Challenge Score banner (y=206..240) never overlaps
    ui_panel(30, 24, 260, 170, accent=accent)
    ui_ctext(headline, 34, accent)
    ui_title(str(int(score)), 54, COL_GOLD)
    if detail:
        ui_ctext(detail, 84, COL_CYAN)
    y = 104
    if stats:
        for label, val in stats[:3]:
            ui_text(str(label), 48, y, COL_MUTED, small=True)
            ui_rtext(str(val), 272, y, COL_BODY, small=True)
            y += 14
    if best is not None and not challenge_mode():
        ui_ctext("BEST: " + str(int(best)), 154, COL_MUTED, small=True)
    if allow_retry and not challenge_mode():
        ui_ctext("SPACE / CLICK TO PLAY AGAIN", 172, COL_GREEN)
