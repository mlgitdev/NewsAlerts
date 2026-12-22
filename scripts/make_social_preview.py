"""Generate high-resolution 1280x640 institutional hero brochure & social preview for NewsAlerts."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont


def _composite_rounded_rect(
    base: Image.Image,
    box: list[int],
    radius: int,
    fill: tuple[int, int, int, int] | None = None,
    outline: tuple[int, int, int, int] | None = None,
    width: int = 1,
) -> Image.Image:
    """Alpha-composite a semi-transparent rounded rectangle cleanly onto an RGBA canvas."""
    overlay = Image.new("RGBA", base.size, (0, 0, 0, 0))
    odraw = ImageDraw.Draw(overlay)
    odraw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)
    return Image.alpha_composite(base, overlay)


def create_social_preview(output_path: Path):
    W, H = 1280, 640
    img = Image.new("RGBA", (W, H), (10, 14, 22, 255))
    draw = ImageDraw.Draw(img)

    # 1. Base Gradient Background (Deep Institutional Navy/Black)
    for y in range(H):
        t = y / (H - 1)
        r = int(9 * (1 - t) + 14 * t)
        g = int(12 * (1 - t) + 20 * t)
        b = int(18 * (1 - t) + 32 * t)
        draw.line([(0, y), (W, y)], fill=(r, g, b, 255))

    # 2. Subtle Background Grid (Faint institutional graph lines)
    grid_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gdraw = ImageDraw.Draw(grid_layer)
    for x in range(0, W, 40):
        gdraw.line([(x, 0), (x, H)], fill=(255, 255, 255, 6))
    for y in range(0, H, 40):
        gdraw.line([(0, y), (W, y)], fill=(255, 255, 255, 6))
    img = Image.alpha_composite(img, grid_layer)

    # 3. Ambient Radial Glows (Soft Bloom)
    glow_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    glow_draw = ImageDraw.Draw(glow_layer)

    def draw_glow(cx, cy, radius, color):
        for r in range(radius, 0, -4):
            alpha = int(color[3] * (1.0 - (r / radius) ** 1.6))
            glow_draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(color[0], color[1], color[2], alpha))

    draw_glow(220, 150, 280, (34, 201, 147, 30))
    draw_glow(1080, 480, 360, (99, 102, 241, 42))
    draw_glow(920, 180, 280, (34, 211, 238, 28))

    img = Image.alpha_composite(img, glow_layer)

    # 4. Load High-DPI Windows Fonts
    font_bold_42 = ImageFont.truetype(r"C:\Windows\Fonts\segoeuib.ttf", 40)
    font_bold_26 = ImageFont.truetype(r"C:\Windows\Fonts\segoeuib.ttf", 23)
    font_bold_15 = ImageFont.truetype(r"C:\Windows\Fonts\segoeuib.ttf", 14)
    font_bold_14 = ImageFont.truetype(r"C:\Windows\Fonts\segoeuib.ttf", 13)
    font_reg_14 = ImageFont.truetype(r"C:\Windows\Fonts\segoeui.ttf", 14)
    font_reg_13 = ImageFont.truetype(r"C:\Windows\Fonts\segoeui.ttf", 12)
    font_mono_13 = ImageFont.truetype(r"C:\Windows\Fonts\consolab.ttf", 13)
    font_mono_11 = ImageFont.truetype(r"C:\Windows\Fonts\consolab.ttf", 11)

    # 5. Left Column: Brand Header
    base_dir = Path(__file__).resolve().parent.parent
    icon_path = base_dir / "assets" / "app_icon_transparent.png"
    if icon_path.exists():
        app_icon = Image.open(icon_path).convert("RGBA").resize((58, 58), Image.Resampling.LANCZOS)
        img = _composite_rounded_rect(
            img,
            [48, 44, 112, 108],
            radius=14,
            fill=(16, 23, 38, 255),
            outline=(34, 201, 147, 130),
            width=1,
        )
        img.paste(app_icon, (51, 47), app_icon)

    draw = ImageDraw.Draw(img)
    draw.text((126, 44), "NewsAlerts", font=font_bold_42, fill=(255, 255, 255))

    # Version Badge (Dynamic from VERSION file as SSOT, cleanly alpha-composited)
    ver_file = base_dir / "VERSION"
    if ver_file.exists():
        ver_text = f"v{ver_file.read_text('utf-8').strip()}"
    else:
        try:
            from app.version import __version__
            ver_text = f"v{__version__}"
        except ImportError:
            ver_text = "v2.15.0"

    v_bbox = draw.textbbox((0, 0), ver_text, font=font_mono_13)
    vw = v_bbox[2] - v_bbox[0] + 18
    vx = 126 + 236
    vy = 56
    img = _composite_rounded_rect(
        img,
        [vx, vy, vx + vw, vy + 24],
        radius=6,
        fill=(34, 201, 147, 36),
        outline=(52, 211, 153, 150),
        width=1,
    )
    draw = ImageDraw.Draw(img)
    draw.text((vx + 9, vy + 5), ver_text, font=font_mono_13, fill=(80, 235, 178))

    # Slogan / Value Proposition
    draw.text((48, 124), "Real-Time Momentum Intelligence", font=font_bold_26, fill=(52, 211, 153))

    sub_line1 = "Institutional-grade US small-cap momentum screener, high-of-day"
    sub_line2 = "tape, catalyst wire + Stock Info split view, and BamSEC filings."
    draw.text((48, 158), sub_line1, font=font_reg_14, fill=(148, 163, 184))
    draw.text((48, 178), sub_line2, font=font_reg_14, fill=(148, 163, 184))

    # Core + v3.4.0 Flagship Features (with crisp indicator dots)
    bullets = [
        ((56, 189, 248), "iOS Frosted Glass UI", "Rounded chrome, 0-100% slider & Standard mode"),
        ((34, 201, 147), "Screener & News Flame", "Multi-tab presets, fresh-news badge & bells"),
        ((34, 211, 238), "Stock Info Split View", "Exchange, origin radar & resizable splitter"),
        ((251, 191, 36), "Running Momentum Tape", "HOD & squeeze prints with Back-to-Top pill"),
        ((244, 63, 94), "Zero-Lag Wire & BamSEC", "Benzinga PRs, 8-K/424B + opt-in AlphAI"),
        ((59, 130, 246), "TV Cloud & Locates", "1-click watchlists + ETB / HTB / NO BORROW"),
        ((168, 85, 247), "Updates & Download Hub", "What's New modal, live checks & multi-OS hub"),
    ]

    by = 216
    for dot_color, title_txt, desc_txt in bullets:
        draw.ellipse([48, by + 4, 58, by + 14], fill=dot_color)
        draw.ellipse([46, by + 2, 60, by + 16], outline=(dot_color[0], dot_color[1], dot_color[2], 70), width=1)
        draw.text((70, by), title_txt, font=font_bold_15, fill=(255, 255, 255))
        t_bbox = draw.textbbox((70, by), title_txt, font=font_bold_15)
        tx_end = t_bbox[2]
        draw.text((tx_end + 8, by + 2), f"·  {desc_txt}", font=font_reg_13, fill=(120, 136, 158))
        by += 32

    # Architecture & OS Pills at bottom
    pills = [
        ("Windows x64", (34, 201, 147)),
        ("macOS arm64", (34, 201, 147)),
        ("Linux x64", (34, 201, 147)),
        ("~15MB Standalone", (192, 132, 252)),
        ("Zero Electron", (148, 163, 184)),
        ("Native Speed", (148, 163, 184)),
    ]

    px = 48
    py = 566
    for text, text_col in pills:
        bbox = draw.textbbox((0, 0), text, font=font_bold_14)
        pw = bbox[2] - bbox[0] + 16
        ph = 26
        img = _composite_rounded_rect(
            img,
            [px, py, px + pw, py + ph],
            radius=6,
            fill=(16, 22, 35, 240),
            outline=(text_col[0], text_col[1], text_col[2], 100),
            width=1,
        )
        draw = ImageDraw.Draw(img)
        draw.text((px + 8, py + 4), text, font=font_bold_14, fill=text_col)
        px += pw + 6

    # Helper for rounded corner masks with anti-aliasing
    def round_corners(image: Image.Image, radius: int) -> Image.Image:
        scale = 3
        w, h = image.size
        mask = Image.new("L", (w * scale, h * scale), 0)
        mdraw = ImageDraw.Draw(mask)
        mdraw.rounded_rectangle([0, 0, w * scale - 1, h * scale - 1], radius=radius * scale, fill=255)
        mask = mask.resize((w, h), Image.Resampling.LANCZOS)
        out = image.copy()
        out.putalpha(mask)
        return out

    # 6. Right Side Visual Showcase: Elevated v3.0.0 iOS Glass Terminal Window
    terminal_path = base_dir / "docs" / "img" / "terminal.png"
    if terminal_path.exists():
        term_img = Image.open(terminal_path).convert("RGBA")
        term_w, term_h = 592, 336
        term_resized = term_img.resize((term_w, term_h), Image.Resampling.LANCZOS)
        term_rounded = round_corners(term_resized, 12)

        tx, ty = 642, 48

        shadow_box = Image.new("RGBA", (term_w + 60, term_h + 60), (0, 0, 0, 0))
        sdraw = ImageDraw.Draw(shadow_box)
        sdraw.rounded_rectangle([25, 25, term_w + 25, term_h + 25], radius=16, fill=(0, 0, 0, 210))
        shadow_box = shadow_box.filter(ImageFilter.GaussianBlur(22))
        img.paste(shadow_box, (tx - 25, ty - 25), shadow_box)

        img = _composite_rounded_rect(
            img,
            [tx - 1, ty - 1, tx + term_w + 1, ty + term_h + 1],
            radius=13,
            outline=(255, 255, 255, 45),
            width=1,
        )
        img.paste(term_rounded, (tx, ty), term_rounded)

    # 7. Overlaid Floating Strategy Card
    strat_path = base_dir / "docs" / "img" / "strategies.png"
    if strat_path.exists():
        strat_img = Image.open(strat_path).convert("RGBA")
        strat_w, strat_h = 228, 214
        strat_resized = strat_img.resize((strat_w, strat_h), Image.Resampling.LANCZOS)
        strat_rounded = round_corners(strat_resized, 10)

        sx, sy = 668, 336

        strat_shadow = Image.new("RGBA", (strat_w + 50, strat_h + 50), (0, 0, 0, 0))
        ssdraw = ImageDraw.Draw(strat_shadow)
        ssdraw.rounded_rectangle([20, 20, strat_w + 20, strat_h + 20], radius=14, fill=(0, 0, 0, 230))
        strat_shadow = strat_shadow.filter(ImageFilter.GaussianBlur(18))
        img.paste(strat_shadow, (sx - 20, sy - 20), strat_shadow)

        img = _composite_rounded_rect(
            img,
            [sx - 1, sy - 1, sx + strat_w + 1, sy + strat_h + 1],
            radius=11,
            outline=(34, 201, 147, 100),
            width=1,
        )
        img.paste(strat_rounded, (sx, sy), strat_rounded)

    # 8. Overlaid Live Momentum Alert Card (matching live v3.4.0 Glass terminal capture)
    bx, by_card = 910, 356
    bw, bh = 324, 68
    b_shadow = Image.new("RGBA", (bw + 40, bh + 40), (0, 0, 0, 0))
    bsdraw = ImageDraw.Draw(b_shadow)
    bsdraw.rounded_rectangle([15, 15, bw + 15, bh + 15], radius=12, fill=(0, 0, 0, 215))
    b_shadow = b_shadow.filter(ImageFilter.GaussianBlur(12))
    img.paste(b_shadow, (bx - 15, by_card - 15), b_shadow)

    img = _composite_rounded_rect(
        img,
        [bx, by_card, bx + bw, by_card + bh],
        radius=10,
        fill=(15, 23, 40, 248),
        outline=(34, 201, 147, 125),
        width=1,
    )
    img = _composite_rounded_rect(
        img,
        [bx, by_card + 4, bx + 4, by_card + bh - 4],
        radius=2,
        fill=(34, 201, 147, 255),
    )
    img = _composite_rounded_rect(
        img,
        [bx + 12, by_card + 11, bx + 34, by_card + 31],
        radius=4,
        fill=(34, 201, 147, 45),
        outline=(34, 201, 147, 120),
    )
    draw = ImageDraw.Draw(img)
    draw.text((bx + 20, by_card + 12), "!", font=font_bold_15, fill=(52, 211, 153))
    draw.text((bx + 42, by_card + 12), "CABO", font=font_bold_15, fill=(255, 255, 255))
    draw.text((bx + 92, by_card + 12), "+168.71%", font=font_bold_15, fill=(74, 222, 128))
    draw.rounded_rectangle([bx + 174, by_card + 13, bx + 210, by_card + 29], radius=4, fill=(234, 179, 8, 255))
    draw.text((bx + 180, by_card + 14), "HTB", font=font_mono_11, fill=(0, 0, 0))
    draw.text((bx + 42, by_card + 39), "4.72M Float · 55.6M Vol · 61x rVol", font=font_mono_11, fill=(56, 189, 248))

    # 9. Overlaid BamSEC SEC Filings Card
    fx, fy = 910, 438
    fw, fh = 324, 68
    f_shadow = Image.new("RGBA", (fw + 40, fh + 40), (0, 0, 0, 0))
    fsdraw = ImageDraw.Draw(f_shadow)
    fsdraw.rounded_rectangle([15, 15, fw + 15, fh + 15], radius=12, fill=(0, 0, 0, 220))
    f_shadow = f_shadow.filter(ImageFilter.GaussianBlur(12))
    img.paste(f_shadow, (fx - 15, fy - 15), f_shadow)

    img = _composite_rounded_rect(
        img,
        [fx, fy, fx + fw, fy + fh],
        radius=10,
        fill=(15, 23, 40, 248),
        outline=(244, 63, 94, 125),
        width=1,
    )
    img = _composite_rounded_rect(
        img,
        [fx, fy + 4, fx + 4, fy + fh - 4],
        radius=2,
        fill=(244, 63, 94, 255),
    )
    img = _composite_rounded_rect(
        img,
        [fx + 12, fy + 12, fx + 62, fy + 30],
        radius=4,
        fill=(244, 63, 94, 48),
        outline=(244, 63, 94, 150),
    )
    draw = ImageDraw.Draw(img)
    draw.text((fx + 17, fy + 14), "42 SEC", font=font_mono_11, fill=(251, 113, 133))
    draw.text((fx + 70, fy + 12), "BamSEC", font=font_bold_15, fill=(255, 255, 255))
    alphai_logo_path = base_dir / "assets" / "alphai" / "alphai-logo-white.png"
    if alphai_logo_path.exists():
        draw.text((fx + 132, fy + 13), "+", font=font_bold_14, fill=(148, 163, 184))
        al_img = Image.open(alphai_logo_path).convert("RGBA")
        al_h = 15
        al_w = max(1, int(round(al_img.width * (al_h / al_img.height))))
        al_resized = al_img.resize((al_w, al_h), Image.Resampling.LANCZOS)
        img.paste(al_resized, (fx + 148, fy + 13), al_resized)
        draw = ImageDraw.Draw(img)
        draw.text((fx + 148 + al_w + 6, fy + 14), "(opt-in)", font=font_mono_11, fill=(125, 211, 252))
    else:
        draw.text((fx + 132, fy + 13), "EDGAR Dilution Radar", font=font_bold_14, fill=(244, 63, 94))
    draw.text((fx + 70, fy + 39), "8-K Offerings · F-3 / S-3 / 424B Radar", font=font_mono_11, fill=(148, 163, 184))

    # 10. Overlaid v3.4.0 Stock Info Split & Origin Intelligence Card
    dx, dy = 910, 520
    dw, dh = 324, 60
    d_shadow = Image.new("RGBA", (dw + 40, dh + 40), (0, 0, 0, 0))
    dsdraw = ImageDraw.Draw(d_shadow)
    dsdraw.rounded_rectangle([15, 15, dw + 15, dh + 15], radius=12, fill=(0, 0, 0, 210))
    d_shadow = d_shadow.filter(ImageFilter.GaussianBlur(12))
    img.paste(d_shadow, (dx - 15, dy - 15), d_shadow)

    img = _composite_rounded_rect(
        img,
        [dx, dy, dx + dw, dy + dh],
        radius=10,
        fill=(15, 23, 40, 248),
        outline=(56, 189, 248, 125),
        width=1,
    )
    img = _composite_rounded_rect(
        img,
        [dx, dy + 4, dx + 4, dy + dh - 4],
        radius=2,
        fill=(56, 189, 248, 255),
    )
    draw = ImageDraw.Draw(img)
    draw.text((dx + 16, dy + 11), "Wire + Stock Info Split · Origin", font=font_bold_14, fill=(255, 255, 255))
    draw.text((dx + 16, dy + 34), "Resizable Split · Foreign Risk · Updates", font=font_mono_11, fill=(125, 211, 252))

    # Save PNG and JPG versions
    output_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(output_path, "PNG", optimize=True)
    print(f"Successfully generated {output_path} ({W}x{H})")

    hero_jpg_path = base_dir / "assets" / "hero.jpg"
    img_rgb = img.convert("RGB")
    img_rgb.save(hero_jpg_path, "JPEG", quality=95, optimize=True)
    print(f"Successfully generated {hero_jpg_path}")

    web_hero_path = base_dir / "web" / "img" / "hero.jpg"
    web_hero_path.parent.mkdir(parents=True, exist_ok=True)
    img_rgb.save(web_hero_path, "JPEG", quality=95, optimize=True)
    print(f"Successfully generated {web_hero_path}")


if __name__ == "__main__":
    out_file = Path(__file__).resolve().parent.parent / "assets" / "social_preview.png"
    create_social_preview(out_file)
