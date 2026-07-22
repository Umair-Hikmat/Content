"""
app.py — Trivia Quiz Video Generator
A Streamlit clone of the trivia.typito.com workflow: build a quiz (intro,
questions, options, answers), pick a visual theme + voice + background
music, and render an mp4 with voiceover baked in.
"""

import json
import os
import tempfile
import shutil

import streamlit as st

from themes import THEME_NAMES, get_theme, VOICE_PRESETS, MUSIC_LIBRARY
from video_builder import RESOLUTIONS, render_intro, render_question, build_quiz_video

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

# ---------------------------------------------------------------------------
# Sidebar — theme, voice, music, resolution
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
st.sidebar.subheader("🎵 Background music")
music_choice = st.sidebar.selectbox("Preset track (add your own .mp3 files to assets/music/)",
                                     list(MUSIC_LIBRARY.keys()), index=len(MUSIC_LIBRARY) - 1)
uploaded_music = st.sidebar.file_uploader("...or upload your own track", type=["mp3", "wav", "m4a"])
music_volume = st.sidebar.slider("Music volume (relative to voiceover)", 0.0, 1.0, 0.15, 0.05)

st.sidebar.markdown("---")
st.sidebar.caption(
    "Tip: royalty-free music can be sourced from YouTube Audio Library, "
    "Pixabay Music, or Free Music Archive, then dropped into assets/music/."
)

# ---------------------------------------------------------------------------
# Main — quiz builder
# ---------------------------------------------------------------------------
st.title("🎬 Trivia Quiz Video Studio")
st.write(
    "Build a trivia quiz below, pick a visual theme, voice, and music in the sidebar, "
    "then render a narrated mp4 — no video editor required."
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
    st.write("A rendered preview of how each slide will look with the current theme.")
    size = RESOLUTIONS[resolution_label]
    preview_size = (min(size[0], 400), int(min(size[0], 400) * size[1] / size[0]))
    theme = get_theme(theme_name)

    intro_preview = render_intro(theme, quiz_title, intro_text, size).resize(preview_size)
    st.image(intro_preview, caption="Intro slide")

    valid_questions = [q for q in st.session_state.questions if q["question"] and all(q["options"])]
    if valid_questions:
        q0 = valid_questions[0]
        q_preview = render_question(theme, 1, len(valid_questions), q0["question"], q0["options"], size).resize(preview_size)
        st.image(q_preview, caption="Question slide (example: question 1)")

        reveal_preview = render_question(
            theme, 1, len(valid_questions), q0["question"], q0["options"], size,
            revealed_index=q0["answer_index"], correct_index=q0["answer_index"],
        ).resize(preview_size)
        st.image(reveal_preview, caption="Answer reveal slide (example: question 1)")
    else:
        st.info("Fill in at least one question with all 4 options to preview question slides.")

# --- Tab 3: Render ---
with tab_render:
    st.write("Once your quiz looks right, render the final narrated video.")

    valid_questions = [q for q in st.session_state.questions if q["question"] and all(q["options"])]
    n_invalid = len(st.session_state.questions) - len(valid_questions)
    if n_invalid:
        st.warning(f"{n_invalid} question(s) are missing text/options and will be skipped when rendering.")

    est_seconds = 6 + len(valid_questions) * 12
    st.caption(f"Estimated video length: ~{est_seconds} seconds ({len(valid_questions)} questions).")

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
            with st.spinner("Rendering... this can take a minute or two."):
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
