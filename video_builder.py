"""
video_builder.py
Renders each quiz slide as a themed image (via Pillow — no ImageMagick
dependency), synthesizes voiceover per slide, then assembles everything
into a single mp4 with moviepy, mixing in optional background music.
"""

import os
import textwrap
from typing import Dict, List, Optional, Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from themes import get_theme, FONT_FILES
from tts_engine import synthesize_speech, get_audio_duration

# ---------------------------------------------------------------------------
# Resolution presets
# ---------------------------------------------------------------------------
RESOLUTIONS = {
    "Vertical (1080x1920 — Reels/TikTok/Shorts)": (1080, 1920),
    "Horizontal (1920x1080 — YouTube/Desktop)": (1920, 1080),
    "Square (1080x1080 — Instagram feed)": (1080, 1080),
}


# ---------------------------------------------------------------------------
# Font loading with graceful fallback
# ---------------------------------------------------------------------------
def _load_font(font_key: str, size: int) -> ImageFont.FreeTypeFont:
    path = FONT_FILES.get(font_key)
    if path and os.path.exists(path):
        try:
            return ImageFont.truetype(path, size)
        except Exception:
            pass
    try:
        # PIL ships DejaVuSans-Bold/Regular internally on most systems
        fallback = "DejaVuSans-Bold.ttf" if "bold" in font_key or font_key in (
            "bebas", "montserrat_black", "poppins_bold") else "DejaVuSans.ttf"
        return ImageFont.truetype(fallback, size)
    except Exception:
        return ImageFont.load_default()


def _vertical_gradient(size: Tuple[int, int], top_rgb, bottom_rgb) -> Image.Image:
    w, h = size
    base = Image.new("RGB", (w, h), top_rgb)
    top = np.array(top_rgb, dtype=float)
    bottom = np.array(bottom_rgb, dtype=float)
    gradient = np.linspace(0, 1, h)[:, None] * (bottom - top) + top
    gradient = np.repeat(gradient[:, None, :], w, axis=1).astype(np.uint8)
    return Image.fromarray(gradient, mode="RGB")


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
def render_intro(theme: Dict, title: str, subtitle: str, size: Tuple[int, int]) -> Image.Image:
    w, h = size
    img = _vertical_gradient(size, *theme["gradient"])
    draw = ImageDraw.Draw(img)
    title_font = _load_font(theme["display_font"], int(h * 0.07))
    sub_font = _load_font(theme["body_font"], int(h * 0.028))

    _draw_centered_text(draw, title.upper(), title_font, w // 2, int(h * 0.42),
                         theme["text"], max_width=int(w * 0.85))
    _draw_centered_text(draw, subtitle, sub_font, w // 2, int(h * 0.55),
                         theme["text_dim"], max_width=int(w * 0.75))

    # accent underline as a "signature" element
    bar_w = int(w * 0.18)
    draw.rectangle(
        [w // 2 - bar_w // 2, int(h * 0.47), w // 2 + bar_w // 2, int(h * 0.47) + 6],
        fill=theme["accent"],
    )
    return img


def render_question(
    theme: Dict,
    q_index: int,
    q_total: int,
    question: str,
    options: List[str],
    size: Tuple[int, int],
    revealed_index: Optional[int] = None,
    correct_index: Optional[int] = None,
) -> Image.Image:
    w, h = size
    img = _vertical_gradient(size, *theme["gradient"])
    draw = ImageDraw.Draw(img)

    label_font = _load_font(theme["body_font"], int(h * 0.024))
    q_font = _load_font(theme["display_font"], int(h * 0.042))
    opt_font = _load_font(theme["body_font"], int(h * 0.028))

    # progress label
    draw.text((int(w * 0.06), int(h * 0.05)), f"QUESTION {q_index} / {q_total}",
               font=label_font, fill=theme["text_dim"])

    # progress bar
    bar_x0, bar_y0 = int(w * 0.06), int(h * 0.08)
    bar_x1 = int(w * 0.94)
    bar_h = 8
    draw.rounded_rectangle([bar_x0, bar_y0, bar_x1, bar_y0 + bar_h], radius=4,
                            fill=theme["option_bg"])
    progress_x1 = bar_x0 + int((bar_x1 - bar_x0) * (q_index / max(q_total, 1)))
    draw.rounded_rectangle([bar_x0, bar_y0, progress_x1, bar_y0 + bar_h], radius=4,
                            fill=theme["accent"])

    # question text
    _draw_centered_text(draw, question, q_font, w // 2, int(h * 0.22),
                         theme["text"], max_width=int(w * 0.86))

    # options as stacked cards
    n = len(options)
    card_w = int(w * 0.86)
    card_h = int(h * 0.09)
    gap = int(h * 0.025)
    total_h = n * card_h + (n - 1) * gap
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
                # dim non-selected, non-correct options
                text_fill = theme["text_dim"]

        radius = card_h // 2 if theme["card_style"] == "pill" else (10 if theme["card_style"] == "square" else 0)
        if theme["card_style"] == "underline":
            draw.line([x0, y1, x0 + card_w, y1], fill=border, width=3)
        else:
            _rounded_rect(draw, box, radius, fill=fill, outline=border, width=3)

        # letter badge
        badge_cx = x0 + int(card_h * 0.5)
        badge_cy = (y0 + y1) // 2
        draw.ellipse(
            [badge_cx - card_h // 3, badge_cy - card_h // 3,
             badge_cx + card_h // 3, badge_cy + card_h // 3],
            outline=text_fill, width=2,
        )
        _draw_centered_text(draw, letters[i], opt_font, badge_cx, badge_cy, text_fill)

        # option text
        text_cx = x0 + card_h + int(card_w * 0.06)
        bbox = draw.textbbox((0, 0), opt, font=opt_font)
        text_w = bbox[2] - bbox[0]
        draw.text((text_cx, badge_cy - (bbox[3] - bbox[1]) // 2), opt, font=opt_font, fill=text_fill)

    return img


def render_reveal_banner(theme, size, correct_option_text, fun_fact=""):
    """A short banner reused under the reveal slide to state the answer + fun fact."""
    w, h = size
    label_font = _load_font(theme["display_font"], int(h * 0.032))
    fact_font = _load_font(theme["body_font"], int(h * 0.022))
    img = Image.new("RGBA", (w, int(h * 0.18)), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    _draw_centered_text(draw, f"CORRECT: {correct_option_text}", label_font, w // 2, int(h * 0.05),
                         theme["accent"], max_width=int(w * 0.85))
    if fun_fact:
        _draw_centered_text(draw, fun_fact, fact_font, w // 2, int(h * 0.11),
                             theme["text_dim"], max_width=int(w * 0.8))
    return img


def render_outro(theme: Dict, text: str, size: Tuple[int, int]) -> Image.Image:
    w, h = size
    img = _vertical_gradient(size, *theme["gradient"])
    draw = ImageDraw.Draw(img)
    font = _load_font(theme["display_font"], int(h * 0.06))
    _draw_centered_text(draw, text.upper(), font, w // 2, h // 2, theme["text"], max_width=int(w * 0.85))
    return img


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
        ImageClip, AudioFileClip, concatenate_videoclips,
        CompositeAudioClip, CompositeVideoClip, afx,
    )

    os.makedirs(work_dir, exist_ok=True)
    theme = get_theme(theme_name)
    size = RESOLUTIONS.get(resolution_label, (1080, 1920))

    clips = []
    step = 0
    total_steps = 2 + len(quiz["questions"]) * 2  # intro + outro + (question+reveal) per Q

    def tick(msg):
        nonlocal step
        step += 1
        if progress_callback:
            progress_callback(step / total_steps, msg)

    # --- Intro ---
    intro_audio_path = os.path.join(work_dir, "intro.mp3")
    synthesize_speech(quiz.get("intro_text", quiz["title"]), voice_label, intro_audio_path,
                       engine_preference=engine_preference)
    intro_dur = max(get_audio_duration(intro_audio_path) + 0.6, 2.0)
    intro_img = render_intro(theme, quiz["title"], quiz.get("intro_text", ""), size)
    intro_img_path = os.path.join(work_dir, "intro.png")
    intro_img.save(intro_img_path)
    intro_clip = ImageClip(intro_img_path).set_duration(intro_dur).set_audio(
        AudioFileClip(intro_audio_path).set_duration(intro_dur)
    )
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
        # add a short thinking pause after the voiceover finishes
        q_dur = get_audio_duration(q_audio_path) + 3.0
        q_img = render_question(theme, idx, q_total, q["question"], options, size)
        q_img_path = os.path.join(work_dir, f"q{idx}.png")
        q_img.save(q_img_path)
        q_clip = ImageClip(q_img_path).set_duration(q_dur).set_audio(
            AudioFileClip(q_audio_path).set_start(0).set_duration(min(get_audio_duration(q_audio_path), q_dur))
        )
        clips.append(q_clip)
        tick(f"Rendered question {idx}")

        # Reveal slide (voiceover states the correct answer + fun fact)
        fun_fact = q.get("fun_fact", "")
        reveal_text = f"The correct answer is {chr(65+correct_idx)}: {options[correct_idx]}."
        if fun_fact:
            reveal_text += " " + fun_fact
        reveal_audio_path = os.path.join(work_dir, f"reveal{idx}.mp3")
        synthesize_speech(reveal_text, voice_label, reveal_audio_path, engine_preference=engine_preference)
        reveal_dur = max(get_audio_duration(reveal_audio_path) + 0.8, 2.0)
        reveal_img = render_question(theme, idx, q_total, q["question"], options, size,
                                      revealed_index=correct_idx, correct_index=correct_idx)
        reveal_img_path = os.path.join(work_dir, f"reveal{idx}.png")
        reveal_img.save(reveal_img_path)
        reveal_clip = ImageClip(reveal_img_path).set_duration(reveal_dur).set_audio(
            AudioFileClip(reveal_audio_path).set_duration(reveal_dur)
        )
        clips.append(reveal_clip)
        tick(f"Rendered answer reveal {idx}")

    # --- Outro ---
    outro_text = quiz.get("outro_text", "Thanks for playing!")
    outro_audio_path = os.path.join(work_dir, "outro.mp3")
    synthesize_speech(outro_text, voice_label, outro_audio_path, engine_preference=engine_preference)
    outro_dur = max(get_audio_duration(outro_audio_path) + 0.6, 2.0)
    outro_img = render_outro(theme, outro_text, size)
    outro_img_path = os.path.join(work_dir, "outro.png")
    outro_img.save(outro_img_path)
    outro_clip = ImageClip(outro_img_path).set_duration(outro_dur).set_audio(
        AudioFileClip(outro_audio_path).set_duration(outro_dur)
    )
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
