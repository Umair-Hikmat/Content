"""
video_builder.py
Renders each quiz slide as a themed image (via Pillow — no ImageMagick
dependency), synthesizes voiceover per slide, then assembles everything
into a single mp4 with moviepy, mixing in optional background music.

Supports:
- Static gradient / solid color / custom image backgrounds
- Animated backgrounds (soft drifting color blobs) rendered frame-by-frame
- Logo watermark with position/opacity/size controls
- A countdown-timer slide (animated ring) inserted before each answer reveal
"""

import math
import os
from typing import Dict, List, Optional, Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

from themes import get_theme, customize_theme, FONT_FILES
from tts_engine import synthesize_speech, get_audio_duration

# ---------------------------------------------------------------------------
# Resolution presets
# ---------------------------------------------------------------------------
RESOLUTIONS = {
    "Vertical (1080x1920 — Reels/TikTok/Shorts)": (1080, 1920),
    "Horizontal (1920x1080 — YouTube/Desktop)": (1920, 1080),
    "Square (1080x1080 — Instagram feed)": (1080, 1080),
}

WATERMARK_POSITIONS = ["top-left", "top-right", "bottom-left", "bottom-right", "center"]


# ---------------------------------------------------------------------------
# Font loading with graceful fallback
# ---------------------------------------------------------------------------
def _load_font(font_key: str, size: int) -> ImageFont.FreeTypeFont:
    size = max(int(size), 8)
    path = FONT_FILES.get(font_key)
    if path and os.path.exists(path):
        try:
            return ImageFont.truetype(path, size)
        except Exception:
            pass
    try:
        fallback = "DejaVuSans-Bold.ttf" if "bold" in font_key or font_key in (
            "bebas", "montserrat_black", "poppins_bold") else "DejaVuSans.ttf"
        return ImageFont.truetype(fallback, size)
    except Exception:
        return ImageFont.load_default()


def _font_size(theme: Dict, base_px: float) -> int:
    return max(int(base_px * theme.get("_font_scale", 1.0)), 8)


# ---------------------------------------------------------------------------
# Backgrounds: gradient / solid / image / animated
# ---------------------------------------------------------------------------
def _vertical_gradient(size: Tuple[int, int], top_rgb, bottom_rgb) -> Image.Image:
    w, h = size
    top = np.array(top_rgb, dtype=float)
    bottom = np.array(bottom_rgb, dtype=float)
    gradient = np.linspace(0, 1, h)[:, None] * (bottom - top) + top
    gradient = np.repeat(gradient[:, None, :], w, axis=1).astype(np.uint8)
    return Image.fromarray(gradient, mode="RGB")


def _cover_resize(img: Image.Image, size: Tuple[int, int]) -> Image.Image:
    """Resize + center-crop an image to fully cover the target size (like CSS background-size: cover)."""
    target_w, target_h = size
    src_w, src_h = img.size
    scale = max(target_w / src_w, target_h / src_h)
    new_w, new_h = int(math.ceil(src_w * scale)), int(math.ceil(src_h * scale))
    img = img.resize((new_w, new_h), Image.LANCZOS)
    left = (new_w - target_w) // 2
    top = (new_h - target_h) // 2
    return img.crop((left, top, left + target_w, top + target_h))


def _static_background(theme: Dict, size: Tuple[int, int]) -> Image.Image:
    mode = theme.get("_bg_mode", "gradient")
    if mode == "solid" and theme.get("_bg_color"):
        return Image.new("RGB", size, tuple(theme["_bg_color"]))
    if mode == "image" and theme.get("_bg_image") is not None:
        img = _cover_resize(theme["_bg_image"].convert("RGB"), size)
        # darken slightly so text stays legible over arbitrary photos
        overlay = Image.new("RGB", size, (0, 0, 0))
        return Image.blend(img, overlay, 0.38)
    return _vertical_gradient(size, *theme["gradient"])


def _animated_background_frame(theme: Dict, size: Tuple[int, int], t: float) -> Image.Image:
    """Soft drifting color blobs over the theme gradient — a subtle 'motion graphics'
    backdrop rather than a literal video, so it renders fast with plain Pillow."""
    w, h = size
    base = _vertical_gradient(size, *theme["gradient"]).convert("RGBA")
    accent = tuple(theme["accent"])
    speed = 0.5  # radians/sec — slow, calm drift
    blob_specs = [(0.25, 0.30, 0.24), (0.78, 0.62, 0.30), (0.48, 0.88, 0.20)]

    for i, (bx, by, br) in enumerate(blob_specs):
        phase = t * speed + i * 2.1
        dx = math.sin(phase) * 0.06 * w
        dy = math.cos(phase * 0.85) * 0.06 * h
        cx, cy = bx * w + dx, by * h + dy
        r = br * min(w, h)
        blob_layer = Image.new("RGBA", size, (0, 0, 0, 0))
        bd = ImageDraw.Draw(blob_layer)
        bd.ellipse([cx - r, cy - r, cx + r, cy + r], fill=accent + (34,))
        blob_layer = blob_layer.filter(ImageFilter.GaussianBlur(int(r * 0.45)))
        base = Image.alpha_composite(base, blob_layer)

    return base.convert("RGB")


def _background_for_frame(theme: Dict, size: Tuple[int, int], t: Optional[float]) -> Image.Image:
    if theme.get("_bg_mode") == "animated":
        return _animated_background_frame(theme, size, t or 0.0)
    return _static_background(theme, size)


# ---------------------------------------------------------------------------
# Watermark
# ---------------------------------------------------------------------------
def _apply_watermark(img: Image.Image, theme: Dict) -> Image.Image:
    logo = theme.get("_watermark_image")
    if logo is None:
        return img
    w, h = img.size
    scale = theme.get("_watermark_scale", 0.15)
    opacity = theme.get("_watermark_opacity", 0.85)
    position = theme.get("_watermark_position", "bottom-right")

    logo = logo.convert("RGBA")
    target_w = max(1, int(w * scale))
    ratio = target_w / logo.width
    target_h = max(1, int(logo.height * ratio))
    logo_resized = logo.resize((target_w, target_h), Image.LANCZOS)

    if opacity < 1.0:
        alpha = logo_resized.split()[3].point(lambda p: int(p * opacity))
        logo_resized.putalpha(alpha)

    margin = int(min(w, h) * 0.03)
    positions = {
        "top-left": (margin, margin),
        "top-right": (w - target_w - margin, margin),
        "bottom-left": (margin, h - target_h - margin),
        "bottom-right": (w - target_w - margin, h - target_h - margin),
        "center": ((w - target_w) // 2, (h - target_h) // 2),
    }
    x, y = positions.get(position, positions["bottom-right"])

    base = img.convert("RGBA")
    base.alpha_composite(logo_resized, (x, y))
    return base.convert("RGB")


# ---------------------------------------------------------------------------
# Text helpers
# ---------------------------------------------------------------------------
def _wrap_text(text: str, font: ImageFont.FreeTypeFont, max_width: int, draw: ImageDraw.ImageDraw) -> List[str]:
    words = text.split()
    lines, current = [], ""
    for word in words:
        trial = (current + " " + word).strip()
        bbox = draw.textbbox((0, 0), trial, font=font)
        if bbox[2] - bbox[0] <= max_width or not current:
            current = trial
        else:
            lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def _draw_centered_text(draw, text, font, cx, cy, fill, max_width=None, line_spacing=1.25):
    lines = _wrap_text(text, font, max_width, draw) if max_width else [text]
    heights = [draw.textbbox((0, 0), l, font=font)[3] for l in lines]
    line_h = int(max(heights) * line_spacing) if heights else font.size
    total_h = line_h * len(lines)
    y = cy - total_h // 2
    for line in lines:
        bbox = draw.textbbox((0, 0), line, font=font)
        w = bbox[2] - bbox[0]
        draw.text((cx - w // 2, y), line, font=font, fill=fill)
        y += line_h


def _rounded_rect(draw, box, radius, fill=None, outline=None, width=1):
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)


# ---------------------------------------------------------------------------
# Slide renderers
# ---------------------------------------------------------------------------
def render_intro(theme: Dict, title: str, subtitle: str, size: Tuple[int, int], t: Optional[float] = None) -> Image.Image:
    w, h = size
    img = _background_for_frame(theme, size, t)
    draw = ImageDraw.Draw(img)

    title_size = _font_size(theme, h * 0.065)
    sub_size = _font_size(theme, h * 0.026)
    title_font = _load_font(theme["display_font"], title_size)
    sub_font = _load_font(theme["body_font"], sub_size)

    # Fit-to-frame: shrink fonts if the title+subtitle would overflow the frame.
    for _ in range(4):
        title_lines = _wrap_text(title.upper(), title_font, int(w * 0.85), draw)
        sub_lines = _wrap_text(subtitle, sub_font, int(w * 0.75), draw) if subtitle else []
        line_h_title = int(draw.textbbox((0, 0), "Ag", font=title_font)[3] * 1.15)
        line_h_sub = int(draw.textbbox((0, 0), "Ag", font=sub_font)[3] * 1.35) if sub_lines else 0
        accent_gap = int(h * 0.03)
        total_h = line_h_title * len(title_lines) + accent_gap + 6 + line_h_sub * len(sub_lines)
        if total_h <= h * 0.78 or title_font.size <= 20:
            break
        title_font = _load_font(theme["display_font"], int(title_font.size * 0.85))
        sub_font = _load_font(theme["body_font"], int(sub_font.size * 0.9))

    start_y = max(int(h * 0.10), (h - total_h) // 2)
    y = start_y
    for line in title_lines:
        bbox = draw.textbbox((0, 0), line, font=title_font)
        lw = bbox[2] - bbox[0]
        draw.text((w // 2 - lw // 2, y), line, font=title_font, fill=theme["text"])
        y += line_h_title

    bar_w = int(w * 0.16)
    y += accent_gap // 2
    draw.rectangle([w // 2 - bar_w // 2, y, w // 2 + bar_w // 2, y + 6], fill=theme["accent"])
    y += accent_gap - (accent_gap // 2) + 6

    for line in sub_lines:
        bbox = draw.textbbox((0, 0), line, font=sub_font)
        lw = bbox[2] - bbox[0]
        draw.text((w // 2 - lw // 2, y), line, font=sub_font, fill=theme["text_dim"])
        y += line_h_sub

    return _apply_watermark(img, theme)


def render_question(
    theme: Dict,
    q_index: int,
    q_total: int,
    question: str,
    options: List[str],
    size: Tuple[int, int],
    revealed_index: Optional[int] = None,
    correct_index: Optional[int] = None,
    t: Optional[float] = None,
) -> Image.Image:
    w, h = size
    img = _background_for_frame(theme, size, t)
    draw = ImageDraw.Draw(img)

    label_font = _load_font(theme["body_font"], _font_size(theme, h * 0.024))
    q_font = _load_font(theme["display_font"], _font_size(theme, h * 0.042))
    opt_font = _load_font(theme["body_font"], _font_size(theme, h * 0.028))

    draw.text((int(w * 0.06), int(h * 0.05)), f"QUESTION {q_index} / {q_total}",
              font=label_font, fill=theme["text_dim"])

    bar_x0, bar_y0 = int(w * 0.06), int(h * 0.08)
    bar_x1 = int(w * 0.94)
    bar_h = 8
    draw.rounded_rectangle([bar_x0, bar_y0, bar_x1, bar_y0 + bar_h], radius=4, fill=theme["option_bg"])
    progress_x1 = bar_x0 + int((bar_x1 - bar_x0) * (q_index / max(q_total, 1)))
    draw.rounded_rectangle([bar_x0, bar_y0, progress_x1, bar_y0 + bar_h], radius=4, fill=theme["accent"])

    _draw_centered_text(draw, question, q_font, w // 2, int(h * 0.22), theme["text"], max_width=int(w * 0.86))

    n = len(options)
    card_w = int(w * 0.86)
    card_h = int(h * 0.09)
    gap = int(h * 0.025)
    start_y = int(h * 0.40)
    x0 = (w - card_w) // 2
    letters = ["A", "B", "C", "D", "E", "F"]

    for i, opt in enumerate(options):
        y0 = start_y + i * (card_h + gap)
        y1 = y0 + card_h
        box = [x0, y0, x0 + card_w, y1]

        fill = theme["option_bg"]
        border = theme["option_border"]
        text_fill = theme["text"]

        if revealed_index is not None:
            if correct_index is not None and i == correct_index:
                fill = theme["accent"]
                border = theme["accent"]
                text_fill = (10, 10, 10)
            elif i == revealed_index and revealed_index != correct_index:
                fill = theme["wrong"]
                border = theme["wrong"]
            else:
                text_fill = theme["text_dim"]

        radius = card_h // 2 if theme["card_style"] == "pill" else (10 if theme["card_style"] == "square" else 0)
        if theme["card_style"] == "underline":
            draw.line([x0, y1, x0 + card_w, y1], fill=border, width=3)
        else:
            _rounded_rect(draw, box, radius, fill=fill, outline=border, width=3)

        badge_cx = x0 + int(card_h * 0.5)
        badge_cy = (y0 + y1) // 2
        draw.ellipse(
            [badge_cx - card_h // 3, badge_cy - card_h // 3, badge_cx + card_h // 3, badge_cy + card_h // 3],
            outline=text_fill, width=2,
        )
        _draw_centered_text(draw, letters[i], opt_font, badge_cx, badge_cy, text_fill)

        text_cx = x0 + card_h + int(card_w * 0.06)
        bbox = draw.textbbox((0, 0), opt, font=opt_font)
        draw.text((text_cx, badge_cy - (bbox[3] - bbox[1]) // 2), opt, font=opt_font, fill=text_fill)

    return _apply_watermark(img, theme)


def render_outro(theme: Dict, text: str, size: Tuple[int, int], t: Optional[float] = None) -> Image.Image:
    w, h = size
    img = _background_for_frame(theme, size, t)
    draw = ImageDraw.Draw(img)
    font = _load_font(theme["display_font"], _font_size(theme, h * 0.06))
    _draw_centered_text(draw, text.upper(), font, w // 2, h // 2, theme["text"], max_width=int(w * 0.85))
    return _apply_watermark(img, theme)


def render_countdown(theme: Dict, size: Tuple[int, int], t: float, duration: float) -> Image.Image:
    """One frame of the animated countdown-ring shown before each answer reveal."""
    w, h = size
    img = _background_for_frame(theme, size, t)
    draw = ImageDraw.Draw(img)

    remaining = max(duration - t, 0.0)
    frac_left = remaining / duration if duration > 0 else 0
    number = max(1, math.ceil(remaining))

    label_font = _load_font(theme["body_font"], _font_size(theme, h * 0.026))
    num_font = _load_font(theme["display_font"], _font_size(theme, h * 0.11))

    cx, cy = w // 2, int(h * 0.48)
    radius = int(min(w, h) * 0.14)
    ring_w = max(int(radius * 0.12), 6)
    bbox = [cx - radius, cy - radius, cx + radius, cy + radius]

    draw.ellipse(bbox, outline=theme["option_bg"], width=ring_w)
    end_angle = -90 + 360 * frac_left
    draw.arc(bbox, start=-90, end=end_angle, fill=theme["accent"], width=ring_w)

    _draw_centered_text(draw, str(number), num_font, cx, cy, theme["text"])
    _draw_centered_text(draw, "ANSWER REVEALED IN...", label_font, cx, cy - radius - int(h * 0.05),
                         theme["text_dim"], max_width=int(w * 0.7))

    return _apply_watermark(img, theme)


# ---------------------------------------------------------------------------
# Full assembly
# ---------------------------------------------------------------------------
def build_quiz_video(
    quiz: Dict,
    theme_name: str,
    voice_label: str,
    music_path: Optional[str],
    resolution_label: str,
    music_volume: float,
    engine_preference: str,
    work_dir: str,
    progress_callback=None,
    font_scale: float = 1.0,
    bg_mode: str = "gradient",
    bg_color: Optional[Tuple[int, int, int]] = None,
    bg_image=None,
    watermark_image=None,
    watermark_position: str = "bottom-right",
    watermark_opacity: float = 0.85,
    watermark_scale: float = 0.15,
    countdown_seconds: float = 3.0,
) -> str:
    """
    quiz = {
        "title": str, "intro_text": str,
        "questions": [{"question": str, "options": [str,...], "answer_index": int, "fun_fact": str}, ...],
        "outro_text": str,
    }
    Returns path to the rendered mp4.
    """
    from moviepy.editor import (
        ImageClip, AudioFileClip, VideoClip, concatenate_videoclips,
        CompositeAudioClip, afx,
    )

    os.makedirs(work_dir, exist_ok=True)
    base_theme = get_theme(theme_name)
    theme = customize_theme(
        base_theme, font_scale=font_scale, bg_mode=bg_mode, bg_color=bg_color, bg_image=bg_image,
        watermark_image=watermark_image, watermark_position=watermark_position,
        watermark_opacity=watermark_opacity, watermark_scale=watermark_scale,
    )
    size = RESOLUTIONS.get(resolution_label, (1080, 1920))
    animated = bg_mode == "animated"

    clips = []
    step = 0
    total_steps = 2 + len(quiz["questions"]) * 3  # intro + outro + (question+countdown+reveal) per Q

    def tick(msg):
        nonlocal step
        step += 1
        if progress_callback:
            progress_callback(step / total_steps, msg)

    def _image_or_video_clip(render_fn, duration, *args, **kwargs):
        """Return an ImageClip (fast, static bg) or a VideoClip (animated bg) for one slide."""
        if animated:
            def make_frame(tt):
                return np.array(render_fn(*args, **kwargs, t=tt))
            return VideoClip(make_frame, duration=duration)
        else:
            img = render_fn(*args, **kwargs)
            return ImageClip(np.array(img)).set_duration(duration)

    # --- Intro ---
    intro_audio_path = os.path.join(work_dir, "intro.mp3")
    synthesize_speech(quiz.get("intro_text", quiz["title"]), voice_label, intro_audio_path,
                       engine_preference=engine_preference)
    intro_audio_clip = AudioFileClip(intro_audio_path)
    intro_dur = max(intro_audio_clip.duration + 0.6, 2.0)
    intro_clip = _image_or_video_clip(
        render_intro, intro_dur, theme, quiz["title"], quiz.get("intro_text", ""), size
    ).set_audio(intro_audio_clip)
    clips.append(intro_clip)
    tick("Rendered intro")

    q_total = len(quiz["questions"])
    for idx, q in enumerate(quiz["questions"], start=1):
        options = q["options"]
        correct_idx = q.get("answer_index", 0)

        # Question slide (voiceover reads question + options)
        q_text_for_voice = q["question"] + ". " + " ".join(
            f"Option {chr(65+i)}: {opt}." for i, opt in enumerate(options)
        )
        q_audio_path = os.path.join(work_dir, f"q{idx}.mp3")
        synthesize_speech(q_text_for_voice, voice_label, q_audio_path, engine_preference=engine_preference)
        q_audio_clip = AudioFileClip(q_audio_path)
        q_dur = q_audio_clip.duration + 0.4
        q_clip = _image_or_video_clip(
            render_question, q_dur, theme, idx, q_total, q["question"], options, size
        ).set_audio(q_audio_clip)
        clips.append(q_clip)
        tick(f"Rendered question {idx}")

        # Countdown-timer slide (silent, animated ring) — builds suspense before the reveal
        cd_dur = max(countdown_seconds, 1.0)

        def cd_make_frame(tt, _theme=theme, _size=size, _dur=cd_dur):
            return np.array(render_countdown(_theme, _size, tt, _dur))

        countdown_clip = VideoClip(cd_make_frame, duration=cd_dur)
        clips.append(countdown_clip)
        tick(f"Rendered countdown {idx}")

        # Reveal slide (voiceover states the correct answer + fun fact)
        fun_fact = q.get("fun_fact", "")
        reveal_text = f"The correct answer is {chr(65+correct_idx)}: {options[correct_idx]}."
        if fun_fact:
            reveal_text += " " + fun_fact
        reveal_audio_path = os.path.join(work_dir, f"reveal{idx}.mp3")
        synthesize_speech(reveal_text, voice_label, reveal_audio_path, engine_preference=engine_preference)
        reveal_audio_clip = AudioFileClip(reveal_audio_path)
        reveal_dur = max(reveal_audio_clip.duration + 0.8, 2.0)
        reveal_clip = _image_or_video_clip(
            render_question, reveal_dur, theme, idx, q_total, q["question"], options, size,
            revealed_index=correct_idx, correct_index=correct_idx,
        ).set_audio(reveal_audio_clip)
        clips.append(reveal_clip)
        tick(f"Rendered answer reveal {idx}")

    # --- Outro ---
    outro_text = quiz.get("outro_text", "Thanks for playing!")
    outro_audio_path = os.path.join(work_dir, "outro.mp3")
    synthesize_speech(outro_text, voice_label, outro_audio_path, engine_preference=engine_preference)
    outro_audio_clip = AudioFileClip(outro_audio_path)
    outro_dur = max(outro_audio_clip.duration + 0.6, 2.0)
    outro_clip = _image_or_video_clip(
        render_outro, outro_dur, theme, outro_text, size
    ).set_audio(outro_audio_clip)
    clips.append(outro_clip)
    tick("Rendered outro")

    final = concatenate_videoclips(clips, method="compose")

    # --- Background music (mixed under the voiceover track) ---
    if music_path and os.path.exists(music_path):
        try:
            music = AudioFileClip(music_path).fx(afx.audio_loop, duration=final.duration)
            music = music.volumex(music_volume)
            mixed = CompositeAudioClip([music, final.audio])
            final = final.set_audio(mixed)
        except Exception:
            pass  # if music fails to load, ship voiceover-only rather than crash

    out_path = os.path.join(work_dir, "quiz_video.mp4")
    final.write_videofile(
        out_path, fps=24, codec="libx264", audio_codec="aac",
        threads=2, preset="medium", logger=None,
    )
    return out_path
