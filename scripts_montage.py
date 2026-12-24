#!/usr/bin/env python3
"""
Builds the 1080p HD Painting Party Video Montage (MP4) + custom 16:9 poster JPG.
Supports an optional --music path/to/audio.mp3 flag; otherwise generates a warm,
cheerful acoustic celesta + pizzicato holiday instrumental track.
"""
import argparse, json, math, os, subprocess, sys, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps, ImageFilter
import imageio_ffmpeg

W, H = 1920, 1080
FPS = 30

# Palette sampled directly from the 2026 family portraits
C_PAPER = (244, 236, 224)
C_PAPER_DEEP = (232, 220, 202)
C_CARD = (252, 248, 241)
C_SPRUCE = (27, 77, 75)
C_SPRUCE_DEEP = (19, 56, 55)
C_CRANBERRY = (184, 42, 36)
C_OCHRE = (216, 155, 60)
C_OCHRE_SOFT = (240, 207, 140)
C_INK = (30, 24, 21)
C_MUTED = (95, 85, 76)


def load_font(candidates, size):
    for path in candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size=size)
            except Exception:
                pass
    return ImageFont.load_default()


FONT_SERIF_BOLD = [
    "/System/Library/Fonts/Supplemental/Georgia Bold.ttf",
    "/System/Library/Fonts/Supplemental/Bodoni 72.ttc",
    "/System/Library/Fonts/Supplemental/Baskerville.ttc",
]
FONT_SERIF_ITALIC = [
    "/System/Library/Fonts/Supplemental/Georgia Italic.ttf",
    "/System/Library/Fonts/Supplemental/Georgia.ttf",
]
FONT_SANS_BOLD = [
    "/System/Library/Fonts/Supplemental/Futura.ttc",
    "/System/Library/Fonts/Avenir Next.ttc",
    "/System/Library/Fonts/HelveticaNeue.ttc",
]
FONT_SANS = [
    "/System/Library/Fonts/Avenir Next.ttc",
    "/System/Library/Fonts/HelveticaNeue.ttc",
]


def draw_star(draw, cx, cy, r_outer, r_inner, fill):
    pts = []
    for i in range(8):
        ang = math.radians(i * 45 - 90)
        r = r_outer if i % 2 == 0 else r_inner
        pts.append((cx + math.cos(ang) * r, cy + math.sin(ang) * r))
    draw.polygon(pts, fill=fill)


def add_subtle_grain(img, strength=5):
    arr = np.asarray(img, dtype=np.int16)
    rng = np.random.default_rng(2026)
    noise = rng.integers(-strength, strength + 1, size=(H, W, 1), dtype=np.int16)
    out = np.clip(arr + noise, 0, 255).astype(np.uint8)
    return Image.fromarray(out)


def fit_cover(im, tw, th, zoom=1.0):
    iw, ih = im.size
    scale = max(tw / iw, th / ih) * zoom
    nw, nh = max(1, int(iw * scale)), max(1, int(ih * scale))
    resized = im.resize((nw, nh), Image.Resampling.LANCZOS)
    x0 = (nw - tw) // 2
    y0 = (nh - th) // 2
    return resized.crop((x0, y0, x0 + tw, y0 + th))


def fit_contain_card(im, max_w, max_h):
    im_c = im.copy()
    im_c.thumbnail((max_w, max_h), Image.Resampling.LANCZOS)
    return im_c


def make_spruce_bg():
    img = Image.new("RGB", (W, H), C_SPRUCE_DEEP)
    draw = ImageDraw.Draw(img)
    # Subtle warm radial vignette via numpy
    y, x = np.ogrid[:H, :W]
    dx = (x - W * 0.5) / (W * 0.65)
    dy = (y - H * 0.45) / (H * 0.65)
    dist = np.clip(np.sqrt(dx * dx + dy * dy), 0, 1.3)
    arr = np.zeros((H, W, 3), dtype=np.float32)
    c1 = np.array([34, 92, 89], dtype=np.float32)
    c2 = np.array([14, 42, 41], dtype=np.float32)
    t = np.clip(dist / 1.15, 0, 1)[..., None]
    arr = c1 * (1 - t) + c2 * t
    img = Image.fromarray(arr.astype(np.uint8))
    draw = ImageDraw.Draw(img)
    # Double editorial border
    draw.rectangle([38, 38, W - 38, H - 38], outline=(240, 207, 140), width=2)
    draw.rectangle([48, 48, W - 48, H - 48], outline=(244, 236, 224), width=1)
    # Mid-century starbursts
    draw_star(draw, 118, 118, 28, 7, C_OCHRE)
    draw_star(draw, W - 118, 118, 28, 7, C_OCHRE)
    draw_star(draw, 165, 165, 11, 3, (112, 158, 166))
    draw_star(draw, W - 165, 165, 11, 3, (112, 158, 166))
    return add_subtle_grain(img, 4)


def make_paper_bg():
    img = Image.new("RGB", (W, H), C_PAPER)
    draw = ImageDraw.Draw(img)
    # Top spruce accent stripe + cranberry trim
    draw.rectangle([0, 0, W, 14], fill=C_SPRUCE_DEEP)
    draw.rectangle([0, 14, W, 20], fill=C_CRANBERRY)
    draw.rectangle([0, H - 14, W, H], fill=C_SPRUCE_DEEP)
    # Subtle outer frame line
    draw.rectangle([36, 40, W - 36, H - 36], outline=(210, 196, 176), width=2)
    return add_subtle_grain(img, 4)


def draw_centered_text(draw, y, text, font, fill):
    bbox = draw.textbbox((0, 0), text, font=font)
    tw = bbox[2] - bbox[0]
    draw.text(((W - tw) // 2, y), text, font=font, fill=fill)


def build_title_card(portraits, spruce_bg):
    img = spruce_bg.copy()
    draw = ImageDraw.Draw(img)

    f_kicker = load_font(FONT_SANS_BOLD, 28)
    f_title = load_font(FONT_SERIF_BOLD, 92)
    f_sub = load_font(FONT_SERIF_ITALIC, 38)

    draw_centered_text(draw, 150, "3RD ANNUAL CHRISTMAS TRADITION  ·  2026", f_kicker, C_OCHRE_SOFT)
    draw_centered_text(draw, 220, "The Family Portrait", f_title, (255, 248, 238))
    draw_centered_text(draw, 330, "Paint-Off", f_title, C_OCHRE_SOFT)
    draw_centered_text(draw, 465, "Ten family members. Ten canvases. Passed around the table.", f_sub, (232, 224, 212))

    # Cranberry rule with central star
    draw.line([(W // 2 - 220, 540), (W // 2 - 28, 540)], fill=C_CRANBERRY, width=3)
    draw.line([(W // 2 + 28, 540), (W // 2 + 220, 540)], fill=C_CRANBERRY, width=3)
    draw_star(draw, W // 2, 540, 16, 4, C_OCHRE)

    # Preview strip of 5 finished portraits along bottom!
    sample = [portraits[0], portraits[1], portraits[2], portraits[3], portraits[4]]
    card_w, card_h = 220, 275
    gap = 34
    total_w = len(sample) * card_w + (len(sample) - 1) * gap
    x0 = (W - total_w) // 2
    y0 = 605
    f_lbl = load_font(FONT_SERIF_ITALIC, 22)

    for idx, p in enumerate(sample):
        cx = x0 + idx * (card_w + gap)
        # Drop shadow
        draw.rounded_rectangle([cx + 6, y0 + 8, cx + card_w + 6, y0 + card_h + 44], radius=6, fill=(10, 26, 25))
        # Cream mat
        draw.rounded_rectangle([cx, y0, cx + card_w, y0 + card_h + 36], radius=6, fill=C_CARD)
        with Image.open(os.path.join("site", p["final"]["web"])) as pim:
            thumb = fit_cover(pim.convert("RGB"), card_w - 18, card_h - 10)
            img.paste(thumb, (cx + 9, y0 + 9))
        tb = draw.textbbox((0, 0), p["name"], font=f_lbl)
        draw.text((cx + (card_w - (tb[2] - tb[0])) // 2, y0 + card_h + 5), p["name"], font=f_lbl, fill=C_MUTED)

    return img


def build_candid_frame(candid_path, idx, total, paper_bg, zoom=1.0):
    img = paper_bg.copy()
    draw = ImageDraw.Draw(img)

    f_kicker = load_font(FONT_SANS_BOLD, 24)
    f_caption = load_font(FONT_SERIF_ITALIC, 44)

    draw_centered_text(draw, 68, f"AT THE TABLE  ·  PHOTO {idx + 1} OF {total}", f_kicker, C_CRANBERRY)

    # Framed candid photo in center
    fw, fh = 1280, 740
    fx = (W - fw) // 2
    fy = 132
    draw.rounded_rectangle([fx + 10, fy + 12, fx + fw + 10, fy + fh + 12], radius=12, fill=(215, 203, 185))
    draw.rounded_rectangle([fx, fy, fx + fw, fy + fh], radius=12, fill=C_CARD, outline=(200, 186, 166), width=2)

    with Image.open(candid_path) as cim:
        cim = cim.convert("RGB")
        # For portrait candids, place side-by-side or centered cleanly on warm mat
        iw, ih = cim.size
        inner_w, inner_h = fw - 36, fh - 36
        if iw >= ih:
            cropped = fit_cover(cim, inner_w, inner_h, zoom=zoom)
            img.paste(cropped, (fx + 18, fy + 18))
        else:
            # Blurred atmospheric side-fill + crisp upright portrait center!
            bg_fill = fit_cover(cim, inner_w, inner_h, zoom=1.08).filter(ImageFilter.GaussianBlur(18))
            # Blend with warm cream for refined look
            bg_fill = Image.blend(bg_fill, Image.new("RGB", (inner_w, inner_h), C_PAPER_DEEP), 0.35)
            img.paste(bg_fill, (fx + 18, fy + 18))
            fg = fit_cover(cim, int(inner_h * 0.78), inner_h, zoom=zoom)
            px = fx + 18 + (inner_w - fg.width) // 2
            draw.rectangle([px - 6, fy + 18, px + fg.width + 6, fy + 18 + fg.height], fill=C_CARD)
            img.paste(fg, (px, fy + 18))

    captions = [
        "One table. Ten easels. Zero chill.",
        "Every round, pass your canvas to the right.",
        "Trust the process... mostly.",
        "Peak holiday focus around the checkered cloth.",
        "Adding eyebrows to someone else's masterpiece.",
        "And somehow, everyone survived.",
    ]
    draw_centered_text(draw, 922, captions[idx % len(captions)], f_caption, C_SPRUCE_DEEP)
    return img


def build_portrait_base(portrait, paper_bg):
    """Pre-renders the static left half (reference portrait + person's name + header) with symmetrical portrait gallery frames."""
    img = paper_bg.copy()
    draw = ImageDraw.Draw(img)

    f_kicker = load_font(FONT_SANS_BOLD, 24)
    f_name = load_font(FONT_SERIF_BOLD, 74)
    f_lbl = load_font(FONT_SANS_BOLD, 22)

    # Top header
    draw.text((130, 56), "THE 2026 FAMILY PORTRAIT PAINT-OFF", font=f_kicker, fill=C_CRANBERRY)
    draw_star(draw, W - 140, 70, 18, 5, C_OCHRE)
    draw.line([(130, 98), (W - 130, 98)], fill=(215, 201, 180), width=2)

    # Left card: Vintage Reference Portrait (symmetrical 680 x 800 portrait frame!)
    lx, ly, lw, lh = 170, 130, 680, 800
    draw.rounded_rectangle([lx + 8, ly + 10, lx + lw + 8, ly + lh + 10], radius=12, fill=(216, 204, 186))
    draw.rounded_rectangle([lx, ly, lx + lw, ly + lh], radius=12, fill=C_CARD, outline=C_SPRUCE, width=3)

    with Image.open(os.path.join("site", portrait["reference"]["web"])) as rim:
        rim_fit = fit_cover(rim.convert("RGB"), lw - 44, lh - 134)
        img.paste(rim_fit, (lx + 22, ly + 20))

    draw.text((lx + 26, ly + lh - 68), "THE INSPIRATION", font=f_lbl, fill=C_SPRUCE)

    # Centered Subject Name along bottom editorial rail
    tb = draw.textbbox((0, 0), portrait["name"], font=f_name)
    tw = tb[2] - tb[0]
    draw.text(((W - tw) // 2, 954), portrait["name"], font=f_name, fill=C_SPRUCE_DEEP)

    # Decorative arrow centered between Left (x=850) and Right (x=1070)
    ax, ay = 960, 530
    draw.line([(ax - 44, ay), (ax + 34, ay)], fill=C_CRANBERRY, width=5)
    draw.polygon([(ax + 44, ay), (ax + 24, ay - 14), (ax + 24, ay + 14)], fill=C_CRANBERRY)

    return img


def make_circle_cameo(avatar_path, size=144, ring_color=C_CRANBERRY):
    """Creates an RGBA circular artist portrait medallion with cream mat, ring border, and soft shadow."""
    pad = 16
    out_sz = size + pad * 2
    out = Image.new("RGBA", (out_sz, out_sz), (0, 0, 0, 0))
    # Soft drop shadow
    sh = Image.new("RGBA", (out_sz, out_sz), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    sd.ellipse([pad - 2, pad + 3, pad + size + 2, pad + size + 7], fill=(15, 25, 24, 115))
    sh = sh.filter(ImageFilter.GaussianBlur(7))
    out.alpha_composite(sh)

    # Outer colored ring + crisp cream border
    dr = ImageDraw.Draw(out)
    dr.ellipse([pad - 4, pad - 4, pad + size + 4, pad + size + 4], fill=(*ring_color, 255))
    dr.ellipse([pad, pad, pad + size, pad + size], fill=(252, 248, 241, 255))

    # Circular cropped face inside
    inner = size - 10
    with Image.open(avatar_path) as aim:
        face = fit_cover(aim.convert("RGB"), inner, inner).convert("RGBA")
    mask = Image.new("L", (inner, inner), 0)
    ImageDraw.Draw(mask).ellipse([0, 0, inner, inner], fill=255)
    out.paste(face, (pad + 5, pad + 5), mask)
    return out


def render_portrait_stage_frame(base_img, stage_img, stage_idx, total_stages, stage_meta, cameo_cache, is_final=False, zoom=1.0):
    img = base_img.copy()
    draw = ImageDraw.Draw(img)

    # Symmetrical Right card: 680 x 800 portrait frame (zero pixels of painting covered!)
    rx, ry, rw, rh = 1070, 130, 680, 800
    draw.rounded_rectangle([rx + 10, ry + 12, rx + rw + 10, ry + rh + 12], radius=12, fill=(212, 199, 180))
    border_col = C_CRANBERRY if is_final else (196, 182, 162)
    draw.rounded_rectangle([rx, ry, rx + rw, ry + rh], radius=12, fill=C_CARD, outline=border_col, width=4 if is_final else 2)

    # Unobstructed painting area (slightly taller footer mat below so artist portrait sits cleanly underneath!)
    inner_w, inner_h = rw - 44, rh - 134
    photo_box = fit_cover(stage_img, inner_w, inner_h, zoom=zoom)
    img.paste(photo_box, (rx + 22, ry + 20))

    # Footer bar BELOW the painting: [Circular Artist Photo]   [1 · Amparo]   ...dots
    footer_cy = ry + 20 + inner_h + 56
    text_x = rx + 24

    avatar_rel = stage_meta.get("artistAvatar")
    if avatar_rel:
        cache_key = (avatar_rel, is_final, "footer68")
        if cache_key not in cameo_cache:
            cameo_cache[cache_key] = make_circle_cameo(
                os.path.join("site", avatar_rel),
                size=68,
                ring_color=C_CRANBERRY if is_final else C_SPRUCE,
            )
        cameo = cameo_cache[cache_key]
        # cameo total width = 68 + 32 = 100px (outer ring sits at ax+12 .. ax+88)
        ax = rx + 10
        ay = footer_cy - cameo.height // 2
        img_rgba = img.convert("RGBA")
        img_rgba.alpha_composite(cameo, (ax, ay))
        img = img_rgba.convert("RGB")
        draw = ImageDraw.Draw(img)
        text_x = rx + 122

    f_num = load_font(FONT_SANS_BOLD, 21)
    f_tag = load_font(FONT_SANS_BOLD, 14)

    # Clean number + artist name (generous clearance from circular photo!)
    artist_line = f"{stage_meta['round']} · {stage_meta['artist']}"
    draw.text((text_x, footer_cy - 24), artist_line, font=f_num, fill=C_CRANBERRY if is_final else C_SPRUCE_DEEP)
    sub_line = "FINISHED MASTERPIECE" if is_final else "PAINTED THIS TURN"
    draw.text((text_x, footer_cy + 7), sub_line, font=f_tag, fill=C_MUTED)

    # Round step dots neatly aligned on bottom right
    dot_r = 4
    dot_gap = 13
    dots_w = total_stages * dot_gap
    dx0 = rx + rw - 22 - dots_w
    dy = footer_cy
    for i in range(total_stages):
        col = C_CRANBERRY if i == stage_idx else (C_SPRUCE if i < stage_idx else (210, 198, 182))
        cx_d = dx0 + i * dot_gap + dot_r
        draw.ellipse([cx_d - dot_r, dy - dot_r, cx_d + dot_r, dy + dot_r], fill=col)

    # Celebratory vintage badge on final frame (positioned in top-right mat margin? Keep small crisp corner stamp)
    if is_final:
        f_stamp = load_font(FONT_SANS_BOLD, 22)
        st = "THE RESULT!"
        sb = draw.textbbox((0, 0), st, font=f_stamp)
        sw = (sb[2] - sb[0]) + 30
        sx = rx + rw - sw - 32
        sy = ry + 32
        draw.rounded_rectangle([sx, sy, sx + sw, sy + 44], radius=8, fill=C_CRANBERRY, outline=C_OCHRE_SOFT, width=3)
        draw.text((sx + 15, sy + 9), st, font=f_stamp, fill=(255, 248, 238))

    return img


def build_finale_wall(portraits, spruce_bg):
    img = spruce_bg.copy()
    draw = ImageDraw.Draw(img)

    f_title = load_font(FONT_SERIF_BOLD, 56)
    f_sub = load_font(FONT_SANS_BOLD, 24)
    f_name = load_font(FONT_SERIF_ITALIC, 22)

    draw_centered_text(draw, 64, "Happy Holidays 2026  ·  The Complete Salon", f_title, (255, 248, 238))
    draw_centered_text(draw, 134, "WITH LOVE FROM AMPARO & JESSE   ·   SEE YOU NEXT CHRISTMAS!", f_sub, C_OCHRE_SOFT)

    # 5 x 2 grid of all 10 finished portraits!
    cols, rows = 5, 2
    cw, ch = 264, 340
    gx, gy = 38, 30
    total_w = cols * cw + (cols - 1) * gx
    x0 = (W - total_w) // 2
    y0 = 196

    for idx, p in enumerate(portraits[:10]):
        r = idx // cols
        c = idx % cols
        x = x0 + c * (cw + gx)
        y = y0 + r * (ch + gy)
        draw.rounded_rectangle([x + 6, y + 8, x + cw + 6, y + ch + 8], radius=8, fill=(9, 25, 24))
        draw.rounded_rectangle([x, y, x + cw, y + ch], radius=8, fill=C_CARD)
        with Image.open(os.path.join("site", p["final"]["web"])) as pim:
            thumb = fit_cover(pim.convert("RGB"), cw - 18, ch - 46)
            img.paste(thumb, (x + 9, y + 9))
        tb = draw.textbbox((0, 0), p["name"], font=f_name)
        draw.text((x + (cw - (tb[2] - tb[0])) // 2, y + ch - 32), p["name"], font=f_name, fill=C_SPRUCE_DEEP)

    return img


def synthesize_holiday_music(duration_sec, out_wav):
    """
    Warm, joyful acoustic celesta + upright pizzicato bass + soft brushed sleigh shimmer
    in F major (cheerful jazz-holiday waltz/swing feel, zero harsh synth tones!).
    """
    sr = 44100
    n_samples = int((duration_sec + 1.0) * sr)
    left = np.zeros(n_samples, dtype=np.float64)
    right = np.zeros(n_samples, dtype=np.float64)

    def midi_to_hz(m):
        return 440.0 * (2.0 ** ((m - 69) / 12.0))

    def add_celesta(t_start, midi, dur, amp=0.14, pan=0.0):
        i0 = int(t_start * sr)
        n = int(min(dur * sr, n_samples - i0))
        if n <= 0 or i0 < 0:
            return
        t = np.arange(n) / sr
        f = midi_to_hz(midi)
        # Warm celesta / Rhodes-like bell harmonic spectrum (very gentle, musical)
        env = (1.0 - np.exp(-t / 0.008)) * np.exp(-t / (dur * 0.42))
        sig = (
            1.00 * np.sin(2 * np.pi * f * t)
            + 0.28 * np.sin(2 * np.pi * 2 * f * t) * np.exp(-t * 3.5)
            + 0.09 * np.sin(2 * np.pi * 3 * f * t) * np.exp(-t * 6.0)
            + 0.04 * np.sin(2 * np.pi * 4 * f * t) * np.exp(-t * 10.0)
        ) * env * amp
        l_gain = math.cos((pan + 1) * math.pi / 4)
        r_gain = math.sin((pan + 1) * math.pi / 4)
        left[i0 : i0 + n] += sig * l_gain
        right[i0 : i0 + n] += sig * r_gain

    def add_pizzicato_bass(t_start, midi, amp=0.19):
        i0 = int(t_start * sr)
        n = int(min(0.65 * sr, n_samples - i0))
        if n <= 0 or i0 < 0:
            return
        t = np.arange(n) / sr
        f = midi_to_hz(midi)
        env = (1.0 - np.exp(-t / 0.006)) * np.exp(-t / 0.22)
        sig = (
            1.0 * np.sin(2 * np.pi * f * t)
            + 0.42 * np.sin(2 * np.pi * 2 * f * t) * np.exp(-t * 6.0)
            + 0.12 * np.sin(2 * np.pi * 3 * f * t) * np.exp(-t * 12.0)
        ) * env * amp
        left[i0 : i0 + n] += sig * 0.72
        right[i0 : i0 + n] += sig * 0.72

    def add_shimmer(t_start, amp=0.025):
        i0 = int(t_start * sr)
        n = int(min(0.14 * sr, n_samples - i0))
        if n <= 0 or i0 < 0:
            return
        t = np.arange(n) / sr
        env = (1.0 - np.exp(-t / 0.005)) * np.exp(-t / 0.045)
        # Soft metallic sleigh-bell cluster (high gentle sines)
        sig = (
            np.sin(2 * np.pi * 3520 * t)
            + 0.8 * np.sin(2 * np.pi * 4435 * t)
            + 0.6 * np.sin(2 * np.pi * 5587 * t)
            + 0.4 * np.sin(2 * np.pi * 6644 * t)
        ) * 0.25 * env * amp
        left[i0 : i0 + n] += sig * 0.65
        right[i0 : i0 + n] += sig * 0.78

    # Cheerful 8-bar Vince-Guaraldi-inspired F major holiday progression (128 BPM)
    bpm = 128.0
    beat = 60.0 / bpm
    chords = [
        (41, [60, 65, 69, 72]),  # Fmaj7
        (45, [60, 64, 67, 72]),  # Am7
        (46, [62, 65, 69, 74]),  # Bbmaj7
        (48, [62, 65, 67, 70]),  # C9sus / C7
        (41, [60, 65, 69, 72]),  # Fmaj7
        (38, [60, 65, 69, 74]),  # Dm7
        (43, [62, 65, 67, 70]),  # Gm7
        (48, [64, 67, 70, 74]),  # C9
    ]
    melody_pattern = [
        # (beat_offset, midi, dur) across 8 bars (32 beats)
        (0.0, 77, 0.9), (1.0, 76, 0.5), (1.5, 77, 0.5), (2.0, 81, 1.2), (3.0, 77, 0.8),
        (4.0, 76, 1.0), (5.0, 72, 0.9), (6.0, 74, 1.5),
        (8.0, 74, 0.8), (9.0, 76, 0.5), (9.5, 77, 0.5), (10.0, 79, 1.2), (11.0, 74, 0.8),
        (12.0, 76, 1.2), (13.5, 72, 0.8), (14.5, 70, 1.2),
        (16.0, 69, 0.8), (17.0, 72, 0.7), (18.0, 77, 1.2), (19.0, 76, 0.8),
        (20.0, 74, 0.9), (21.0, 72, 0.8), (22.0, 69, 1.4),
        (24.0, 70, 0.8), (25.0, 74, 0.8), (26.0, 79, 1.2), (27.0, 77, 0.8),
        (28.0, 76, 1.0), (29.0, 74, 0.9), (30.0, 72, 1.6),
    ]

    bar_idx = 0
    while bar_idx * 4 * beat < duration_sec:
        bar_t = bar_idx * 4 * beat
        bass_root, chord_notes = chords[bar_idx % len(chords)]
        # Walking pizzicato bass on beats 1 and 3
        add_pizzicato_bass(bar_t, bass_root)
        add_pizzicato_bass(bar_t + 2.0 * beat, bass_root + 7)
        # Warm chord arpeggio comping
        for ci, cn in enumerate(chord_notes):
            add_celesta(bar_t + ci * 0.04, cn, 1.6, amp=0.055, pan=-0.3 + ci * 0.2)
            add_celesta(bar_t + 2.0 * beat + ci * 0.03, cn, 1.2, amp=0.045, pan=0.3 - ci * 0.2)
        # Soft sleigh shimmer on off-beats 2 and 4
        add_shimmer(bar_t + 1.0 * beat, amp=0.022)
        add_shimmer(bar_t + 3.0 * beat, amp=0.026)

        # Every 8-bar cycle, add playful celesta melody
        if bar_idx % 8 == 0:
            cycle_t = bar_t
            octave_shift = 0 if (bar_idx // 8) % 2 == 0 else 0
            for b_off, m_note, m_dur in melody_pattern:
                t_note = cycle_t + b_off * beat
                if t_note < duration_sec - 0.5:
                    add_celesta(t_note, m_note + octave_shift, m_dur * beat * 1.4, amp=0.11, pan=0.15)
        bar_idx += 1

    # Simple warm stereo delay / room reverb
    delay1 = int(0.11 * sr)
    delay2 = int(0.19 * sr)
    left_wet = left.copy()
    right_wet = right.copy()
    left_wet[delay1:] += right[:-delay1] * 0.22
    right_wet[delay1:] += left[:-delay1] * 0.22
    left_wet[delay2:] += left[:-delay2] * 0.12
    right_wet[delay2:] += right[:-delay2] * 0.12

    # Smooth fade-in (1.0s) and fade-out (2.5s)
    fade_in = int(1.0 * sr)
    fade_out = int(2.5 * sr)
    end_idx = int(duration_sec * sr)
    left_wet = left_wet[:end_idx]
    right_wet = right_wet[:end_idx]
    left_wet[:fade_in] *= np.linspace(0, 1, fade_in)
    right_wet[:fade_in] *= np.linspace(0, 1, fade_in)
    left_wet[-fade_out:] *= np.linspace(1, 0, fade_out)
    right_wet[-fade_out:] *= np.linspace(1, 0, fade_out)

    # Normalize gently
    peak = max(np.max(np.abs(left_wet)), np.max(np.abs(right_wet)), 1e-6)
    scale = 0.72 / peak
    stereo = np.stack([left_wet * scale, right_wet * scale], axis=1)
    pcm = np.clip(stereo * 32767.0, -32768, 32767).astype(np.int16)

    with wave.open(out_wav, "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--music", default="", help="Optional path to custom MP3/WAV/M4A music track")
    args = parser.parse_args()

    with open("site/data/photos.json") as f:
        cat = json.load(f)

    portraits = cat["portraits"]
    candids = cat["candids"]

    os.makedirs("site/assets/video", exist_ok=True)
    os.makedirs("work/video", exist_ok=True)

    spruce_bg = make_spruce_bg()
    paper_bg = make_paper_bg()

    # Build key title & poster frames
    print("Building title card & poster...")
    title_card = build_title_card(portraits, spruce_bg)
    title_card.save("site/assets/video/painting-party-2026-poster.jpg", "JPEG", quality=90, optimize=True)

    finale_card = build_finale_wall(portraits, spruce_bg)

    # Pre-plan all frames as a stream directly to ffmpeg!
    ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
    silent_mp4 = "work/video/montage_silent.mp4"
    final_mp4 = "site/assets/video/painting-party-2026.mp4"

    cmd = [
        ffmpeg_exe, "-y",
        "-f", "rawvideo", "-vcodec", "rawvideo",
        "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
        "-i", "-",
        "-c:v", "libx264", "-preset", "medium", "-crf", "21",
        "-pix_fmt", "yuv420p", "-movflags", "+faststart",
        silent_mp4,
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)

    total_frames = 0

    def emit(pil_img, count=1):
        nonlocal total_frames
        raw = pil_img.tobytes()
        for _ in range(count):
            proc.stdin.write(raw)
            total_frames += 1

    def emit_fade(img_a, img_b, frames):
        for i in range(frames):
            alpha = (i + 1) / (frames + 1)
            blended = Image.blend(img_a, img_b, alpha)
            emit(blended, 1)

    black = Image.new("RGB", (W, H), C_SPRUCE_DEEP)

    # 1. Opening Title Card (5.0s — matches opening brass fanfare!)
    emit_fade(black, title_card, 24)
    emit(title_card, int(4.2 * FPS))

    # 2. Curated Candid Party Table Burst (8 diverse joyful moments, smooth crossfades & 2.4s each!)
    curated_nums = [5, 3, 6, 13, 16, 17, 21, 22]
    featured_candids = [c for c in candids if c["round"] in curated_nums] or candids[:8]
    first_candid = build_candid_frame(os.path.join("site", featured_candids[0]["web"]), 0, len(featured_candids), paper_bg, zoom=1.0)
    emit_fade(title_card, first_candid, 16)
    last_frame = first_candid
    for idx, c in enumerate(featured_candids):
        c_path = os.path.join("site", c["web"])
        if idx > 0:
            next_start = build_candid_frame(c_path, idx, len(featured_candids), paper_bg, zoom=1.0)
            emit_fade(last_frame, next_start, 10)
            last_frame = next_start
        n_f = 72  # unhurried 2.4s hold per candid
        for fi in range(n_f):
            z = 1.0 + 0.048 * (fi / max(1, n_f - 1))
            if fi % 3 == 0:
                frame = build_candid_frame(c_path, idx, len(featured_candids), paper_bg, zoom=z)
            emit(frame, 1)
            last_frame = frame

    # 3. All 10 Portrait Evolutions (synced cleanly to the full 2:56 runtime of Cool Yule!)
    cameo_cache = {}
    for p_idx, p in enumerate(portraits):
        print(f"Rendering portrait {p_idx + 1}/10: {p['name']} ({len(p['stages'])} rounds)")
        base = build_portrait_base(p, paper_bg)
        stages = p["stages"] if p["stages"] else [p["reference"]]

        # Load stage images once
        stage_imgs = []
        for st in stages:
            with Image.open(os.path.join("site", st["web"])) as sim:
                stage_imgs.append(sim.convert("RGB"))

        first_stage_frame = render_portrait_stage_frame(base, stage_imgs[0], 0, len(stages), stages[0], cameo_cache, is_final=(len(stages) == 1))
        emit_fade(last_frame, first_stage_frame, 14)

        # Unhurried ~1.13s per turn (34 frames) so everyone savors each brushstroke!
        for si in range(len(stages) - 1):
            fr = render_portrait_stage_frame(base, stage_imgs[si], si, len(stages), stages[si], cameo_cache, is_final=False)
            emit(fr, 34)
            last_frame = fr

        # Final Masterpiece Hero Reveal (3.8s with smooth gentle push-in zoom!)
        final_idx = len(stages) - 1
        final_frames = 114
        for fi in range(final_frames):
            if fi % 3 == 0:
                z = 1.0 + 0.055 * (fi / max(1, final_frames - 1))
                fr = render_portrait_stage_frame(base, stage_imgs[final_idx], final_idx, len(stages), stages[final_idx], cameo_cache, is_final=True, zoom=z)
            emit(fr, 1)
            last_frame = fr

    # 4. Grand Finale Salon Wall (8.2s — lands right on Louis Armstrong's final "Yeah, Cool Yule!")
    emit_fade(last_frame, finale_card, 20)
    emit(finale_card, int(8.2 * FPS))
    emit_fade(finale_card, black, 24)

    proc.stdin.close()
    stderr = proc.stderr.read().decode("utf-8", errors="ignore")
    ret = proc.wait()
    if ret != 0:
        print("FFMPEG VIDEO ERR:", stderr[-800:])
        sys.exit(1)

    dur_sec = total_frames / FPS
    print(f"Video rendered: {total_frames} frames ({dur_sec:.1f}s)")

    # Audio track
    audio_src = args.music if (args.music and os.path.exists(args.music)) else "work/video/holiday_score.wav"
    if audio_src == "work/video/holiday_score.wav":
        print("Synthesizing warm holiday instrumental score...")
        synthesize_holiday_music(dur_sec, audio_src)

    # Mux video + audio cleanly (explicitly map video stream 0 and audio stream 1 so MP3 cover art is ignored!)
    is_custom_music = bool(args.music and os.path.exists(args.music))
    af_filter = f"afade=t=in:st=0:d=0.4,afade=t=out:st={max(0, dur_sec - 1.2):.2f}:d=1.2" if is_custom_music else f"afade=t=in:st=0:d=1.0,afade=t=out:st={max(0, dur_sec - 2.5):.2f}:d=2.5"
    mux_cmd = [
        ffmpeg_exe, "-y",
        "-i", silent_mp4,
        "-i", audio_src,
        "-map", "0:v:0", "-map", "1:a:0",
        "-t", f"{dur_sec:.2f}",
        "-c:v", "copy",
        "-c:a", "aac", "-b:a", "192k",
        "-af", af_filter,
        "-movflags", "+faststart",
        final_mp4,
    ]
    r = subprocess.run(mux_cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print("FFMPEG MUX ERR:", r.stderr[-800:])
        sys.exit(1)

    mb = os.path.getsize(final_mp4) / (1024 * 1024)
    mins = int(dur_sec // 60)
    secs = int(round(dur_sec % 60))
    print(f"DONE! {final_mp4} ({mb:.1f} MB, {mins}:{secs:02d})")

    # Also update durationLabel in site/content.json automatically!
    with open("site/content.json") as f:
        content = json.load(f)
    content["montage"]["durationLabel"] = f"{mins}:{secs:02d} · 1080p HD"
    with open("site/content.json", "w") as f:
        json.dump(content, f, indent=2)


if __name__ == "__main__":
    main()
