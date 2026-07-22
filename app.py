"""
app.py — Trivia Quiz Video Studio
A Streamlit clone of the trivia.typito.com workflow: build a quiz (intro,
questions, options, answers), pick a visual theme + voice + background music
+ background style + logo watermark, and render an mp4 with voiceover baked in.
"""

import json
import os
import tempfile

import streamlit as st
from PIL import Image

from themes import THEME_NAMES, get_theme, customize_theme, VOICE_PRESETS, MUSIC_LIBRARY
from video_builder import (
    RESOLUTIONS, WATERMARK_POSITIONS,
    render_intro, render_question, render_countdown, render_outro,
    build_quiz_video,
)
from quiz_io import parse_quiz_csv, sample_csv_template

st.set_page_config(page_title="Trivia Video Studio", page_icon="🎬", layout="wide")

# ---------------------------------------------------------------------------
# Session state init
# ---------------------------------------------------------------------------
if "questions" not in st.session_state:
    st.session_state.questions = [
        {
            "question": "Which planet is known as the Red Planet?",
            "options": ["Venus", "Mars", "Jupiter", "Saturn"],
            "answer_index": 1,
            "fun_fact": "Mars gets its color from iron oxide (rust) on its surface.",
        }
    ]

if "video_path" not in st.session_state:
    st.session_state.video_path = None

if "preview_nonce" not in st.session_state:
    st.session_state.preview_nonce = 0

# ---------------------------------------------------------------------------
# Sidebar — theme, voice, music, resolution, background, watermark
# ---------------------------------------------------------------------------
st.sidebar.title("🎨 Style your video")

theme_name = st.sidebar.selectbox("Theme", THEME_NAMES, index=0)
st.sidebar.caption(get_theme(theme_name)["description"])

voice_label = st.sidebar.selectbox("Voiceover voice", list(VOICE_PRESETS.keys()), index=0)
tts_engine_choice = st.sidebar.radio(
    "TTS engine", ["edge-tts (natural, needs internet)", "gTTS (simpler, needs internet)"],
    index=0,
)
engine_preference = "edge-tts" if tts_engine_choice.startswith("edge") else "gtts"

resolution_label = st.sidebar.selectbox("Video format", list(RESOLUTIONS.keys()), index=0)

st.sidebar.markdown("---")
st.sidebar.subheader("🖼️ Background")
bg_mode_label = st.sidebar.selectbox(
    "Background style",
    ["Theme default (gradient)", "Solid color", "Custom image", "Animated (soft moving color blobs)"],
    index=0,
)
bg_mode_map = {
    "Theme default (gradient)": "gradient",
    "Solid color": "solid",
    "Custom image": "image",
    "Animated (soft moving color blobs)": "animated",
}
bg_mode = bg_mode_map[bg_mode_label]

bg_color_rgb = None
bg_image_pil = None
if bg_mode == "solid":
    bg_color_hex = st.sidebar.color_picker("Background color", "#141414")
    bg_color_rgb = tuple(int(bg_color_hex.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4))
elif bg_mode == "image":
    bg_upload = st.sidebar.file_uploader("Upload background image", type=["png", "jpg", "jpeg"], key="bg_upload")
    if bg_upload is not None:
        bg_image_pil = Image.open(bg_upload)
        st.sidebar.image(bg_image_pil, caption="Background preview", use_container_width=True)
    else:
        st.sidebar.caption("Upload an image above — it'll be cropped to fill the frame with a slight darken overlay for text legibility.")
elif bg_mode == "animated":
    st.sidebar.caption("Soft drifting color blobs over the theme gradient — adds motion without needing a video file. Rendering animated backgrounds takes longer.")

font_scale = st.sidebar.slider("Text size", 0.8, 1.3, 1.0, 0.05)

st.sidebar.markdown("---")
st.sidebar.subheader("🏷️ Logo watermark")
logo_upload = st.sidebar.file_uploader("Upload logo (PNG with transparency works best)", type=["png", "jpg", "jpeg"], key="logo_upload")
watermark_image_pil = None
watermark_position = "bottom-right"
watermark_opacity = 0.85
watermark_scale = 0.15
if logo_upload is not None:
    watermark_image_pil = Image.open(logo_upload)
    st.sidebar.image(watermark_image_pil, caption="Logo preview", width=120)
    watermark_position = st.sidebar.selectbox("Position", WATERMARK_POSITIONS, index=3)
    watermark_opacity = st.sidebar.slider("Opacity", 0.1, 1.0, 0.85, 0.05)
    watermark_scale = st.sidebar.slider("Size (% of frame width)", 0.05, 0.35, 0.15, 0.01)

st.sidebar.markdown("---")
st.sidebar.subheader("🎵 Background music")
music_choice = st.sidebar.selectbox("Preset track (add your own .mp3 files to assets/music/)",
                                     list(MUSIC_LIBRARY.keys()), index=len(MUSIC_LIBRARY) - 1)
uploaded_music = st.sidebar.file_uploader("...or upload your own track", type=["mp3", "wav", "m4a"])
music_volume = st.sidebar.slider("Music volume (relative to voiceover)", 0.0, 1.0, 0.15, 0.05)

st.sidebar.markdown("---")
countdown_seconds = st.sidebar.slider("Countdown length before each reveal (seconds)", 1.0, 6.0, 3.0, 0.5)

st.sidebar.markdown("---")
st.sidebar.caption(
    "Tip: royalty-free music can be sourced from YouTube Audio Library, "
    "Pixabay Music, or Free Music Archive, then dropped into assets/music/."
)

# Build the single "customized theme" used everywhere (preview + render)
active_theme = customize_theme(
    get_theme(theme_name),
    font_scale=font_scale,
    bg_mode=bg_mode,
    bg_color=bg_color_rgb,
    bg_image=bg_image_pil,
    watermark_image=watermark_image_pil,
    watermark_position=watermark_position,
    watermark_opacity=watermark_opacity,
    watermark_scale=watermark_scale,
)

# ---------------------------------------------------------------------------
# Main — quiz builder
# ---------------------------------------------------------------------------
st.title("🎬 Trivia Quiz Video Studio")
st.write(
    "Build a trivia quiz below, pick a visual theme, voice, background, watermark, and music "
    "in the sidebar, then render a narrated mp4 — no video editor required."
)

tab_build, tab_preview, tab_render = st.tabs(["1️⃣ Build quiz", "2️⃣ Preview slides", "3️⃣ Render video"])

# --- Tab 1: Build ---
with tab_build:
    col_a, col_b = st.columns([2, 1])

    with col_a:
        quiz_title = st.text_input("Quiz title", value="How Well Do You Know Space?")
        intro_text = st.text_area(
            "Intro line (spoken over the opening slide)",
            value="Welcome to the ultimate space trivia challenge! Let's see how much you really know.",
            height=80,
        )
        outro_text = st.text_input("Outro line", value="Thanks for playing — see you in the next quiz!")

    with col_b:
        st.markdown("**Load / save quiz as JSON**")
        uploaded_json = st.file_uploader("Upload a quiz JSON", type=["json"], key="quiz_json_upload")
        if uploaded_json is not None:
            try:
                data = json.load(uploaded_json)
                st.session_state.questions = data.get("questions", st.session_state.questions)
                quiz_title = data.get("title", quiz_title)
                intro_text = data.get("intro_text", intro_text)
                outro_text = data.get("outro_text", outro_text)
                st.success(f"Loaded {len(st.session_state.questions)} questions.")
            except Exception as e:
                st.error(f"Couldn't read that file: {e}")

        current_quiz_for_export = {
            "title": quiz_title,
            "intro_text": intro_text,
            "outro_text": outro_text,
            "questions": st.session_state.questions,
        }
        st.download_button(
            "⬇️ Download current quiz as JSON",
            data=json.dumps(current_quiz_for_export, indent=2),
            file_name="quiz.json",
            mime="application/json",
        )

        st.markdown("---")
        st.markdown("**Bulk import questions from CSV**")
        st.caption("Columns: question, option_a, option_b, option_c, option_d, answer, fun_fact (optional). "
                    "`answer` can be A/B/C/D, a number 1-4, or the exact option text.")
        uploaded_csv = st.file_uploader("Upload a quiz CSV", type=["csv"], key="quiz_csv_upload")
        csv_import_mode = st.radio("On import:", ["Replace all questions", "Append to existing questions"],
                                    horizontal=True, key="csv_import_mode")
        if uploaded_csv is not None:
            try:
                new_questions, meta = parse_quiz_csv(uploaded_csv.getvalue())
                if st.button("✅ Import CSV now"):
                    if csv_import_mode == "Replace all questions":
                        st.session_state.questions = new_questions
                    else:
                        st.session_state.questions.extend(new_questions)
                    msg = f"Imported {len(new_questions)} question(s)."
                    if meta["skipped_rows"]:
                        msg += f" Skipped {meta['skipped_rows']} incomplete row(s)."
                    if meta["ambiguous_answers"]:
                        msg += f" {meta['ambiguous_answers']} row(s) had an answer value we couldn't match confidently (defaulted to option A) — please double-check those."
                    st.success(msg)
                    st.rerun()
            except Exception as e:
                st.error(f"Couldn't read that CSV: {e}")
        st.download_button(
            "⬇️ Download CSV template",
            data=sample_csv_template(),
            file_name="quiz_template.csv",
            mime="text/csv",
        )

    st.markdown("---")
    st.subheader("Questions")

    for i, q in enumerate(st.session_state.questions):
        with st.expander(f"Question {i + 1}: {q['question'][:60]}", expanded=False):
            q["question"] = st.text_input("Question text", value=q["question"], key=f"q_{i}_text")
            new_options = []
            opt_cols = st.columns(4)
            for j in range(4):
                default_val = q["options"][j] if j < len(q["options"]) else ""
                new_options.append(
                    opt_cols[j].text_input(f"Option {chr(65+j)}", value=default_val, key=f"q_{i}_opt_{j}")
                )
            q["options"] = new_options
            q["answer_index"] = st.radio(
                "Correct answer",
                options=list(range(4)),
                format_func=lambda x: f"{chr(65+x)}: {new_options[x] or '(empty)'}",
                index=min(q.get("answer_index", 0), 3),
                key=f"q_{i}_answer",
                horizontal=True,
            )
            q["fun_fact"] = st.text_input(
                "Optional fun fact (spoken right after the reveal)",
                value=q.get("fun_fact", ""), key=f"q_{i}_fact",
            )
            if st.button("🗑️ Remove this question", key=f"q_{i}_remove"):
                st.session_state.questions.pop(i)
                st.rerun()

    col_add, col_clear = st.columns([1, 1])
    with col_add:
        if st.button("➕ Add another question"):
            st.session_state.questions.append(
                {"question": "", "options": ["", "", "", ""], "answer_index": 0, "fun_fact": ""}
            )
            st.rerun()
    with col_clear:
        if st.button("🧹 Clear all questions"):
            st.session_state.questions = []
            st.rerun()

# --- Tab 2: Preview ---
with tab_preview:
    top_col1, top_col2 = st.columns([3, 1])
    with top_col1:
        st.write("Every slide the final video will contain, rendered with your current theme/background/watermark settings.")
    with top_col2:
        if st.button("🔄 Refresh previews"):
            st.session_state.preview_nonce += 1
            st.rerun()

    size = RESOLUTIONS[resolution_label]
    preview_w = min(size[0], 380)
    preview_size = (preview_w, int(preview_w * size[1] / size[0]))

    if active_theme.get("_bg_mode") == "animated":
        st.info("Animated background selected — previews below show a single frame; the exported video will have soft moving color blobs.")

    valid_questions = [q for q in st.session_state.questions if q["question"] and all(q["options"])]

    st.image(render_intro(active_theme, quiz_title, intro_text, size).resize(preview_size), caption="Intro slide")

    if valid_questions:
        cols = st.columns(3)
        q_total = len(valid_questions)
        for idx, q in enumerate(valid_questions, start=1):
            q_img = render_question(active_theme, idx, q_total, q["question"], q["options"], size).resize(preview_size)
            cd_img = render_countdown(active_theme, size, 0.3, max(countdown_seconds, 1.0)).resize(preview_size)
            reveal_img = render_question(
                active_theme, idx, q_total, q["question"], q["options"], size,
                revealed_index=q["answer_index"], correct_index=q["answer_index"],
            ).resize(preview_size)

            cols = st.columns(3)
            cols[0].image(q_img, caption=f"Q{idx}: question slide")
            cols[1].image(cd_img, caption=f"Q{idx}: countdown before reveal")
            cols[2].image(reveal_img, caption=f"Q{idx}: answer reveal")
    else:
        st.info("Fill in at least one question with all 4 options to preview question slides.")

    st.image(render_outro(active_theme, outro_text, size).resize(preview_size), caption="Outro slide")

# --- Tab 3: Render ---
with tab_render:
    st.write("Once your quiz looks right, render the final narrated video.")

    valid_questions = [q for q in st.session_state.questions if q["question"] and all(q["options"])]
    n_invalid = len(st.session_state.questions) - len(valid_questions)
    if n_invalid:
        st.warning(f"{n_invalid} question(s) are missing text/options and will be skipped when rendering.")

    est_seconds = 8 + len(valid_questions) * (10 + countdown_seconds)
    st.caption(f"Estimated video length: ~{int(est_seconds)} seconds ({len(valid_questions)} questions). "
               f"Animated backgrounds take noticeably longer to render than static ones.")

    if st.button("🎬 Render video", type="primary", disabled=(len(valid_questions) == 0)):
        work_dir = tempfile.mkdtemp(prefix="trivia_render_")

        music_path = None
        if uploaded_music is not None:
            music_path = os.path.join(work_dir, "bg_music" + os.path.splitext(uploaded_music.name)[1])
            with open(music_path, "wb") as f:
                f.write(uploaded_music.getbuffer())
        elif music_choice and MUSIC_LIBRARY.get(music_choice):
            candidate = MUSIC_LIBRARY[music_choice]
            if os.path.exists(candidate):
                music_path = candidate
            else:
                st.info(
                    f"Preset track '{music_choice}' isn't bundled in this repo yet "
                    f"(drop an mp3 at `{candidate}` to enable it). Rendering with voiceover only."
                )

        quiz = {
            "title": quiz_title,
            "intro_text": intro_text,
            "outro_text": outro_text,
            "questions": valid_questions,
        }

        progress_bar = st.progress(0.0)
        status_text = st.empty()

        def on_progress(frac, msg):
            progress_bar.progress(min(frac, 1.0))
            status_text.text(msg)

        try:
            with st.spinner("Rendering... this can take a minute or two (longer with an animated background)."):
                out_path = build_quiz_video(
                    quiz=quiz,
                    theme_name=theme_name,
                    voice_label=voice_label,
                    music_path=music_path,
                    resolution_label=resolution_label,
                    music_volume=music_volume,
                    engine_preference=engine_preference,
                    work_dir=work_dir,
                    progress_callback=on_progress,
                    font_scale=font_scale,
                    bg_mode=bg_mode,
                    bg_color=bg_color_rgb,
                    bg_image=bg_image_pil,
                    watermark_image=watermark_image_pil,
                    watermark_position=watermark_position,
                    watermark_opacity=watermark_opacity,
                    watermark_scale=watermark_scale,
                    countdown_seconds=countdown_seconds,
                )
            st.session_state.video_path = out_path
            st.success("Done! Your video is ready below.")
        except Exception as e:
            st.error(f"Rendering failed: {e}")
            st.exception(e)

    if st.session_state.video_path and os.path.exists(st.session_state.video_path):
        st.video(st.session_state.video_path)
        with open(st.session_state.video_path, "rb") as f:
            st.download_button("⬇️ Download mp4", data=f, file_name="trivia_quiz.mp4", mime="video/mp4")
