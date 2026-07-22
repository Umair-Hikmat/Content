# 🎬 Trivia Quiz Video Studio

A Streamlit app inspired by [trivia.typito.com](https://trivia.typito.com/) —
build a trivia quiz (intro, questions, options, answers) and render it into a
narrated mp4 with a chosen **visual theme**, **AI voiceover**, and
**background music**. No video editor required.

## Features

- ✅ Quiz builder UI: title, intro line, unlimited questions with 4 options each, correct-answer picker, optional "fun fact" read out on reveal
- ✅ Import/export quizzes as JSON (a sample quiz is included)
- ✅ 5 built-in visual themes (Neon Arcade, Classic Gameshow, Pastel Pop, Dark Mode Minimal, Sunset Trivia) — each with its own palette, font pairing, and answer-card style
- ✅ 7 natural neural voice presets (via `edge-tts`), with automatic fallback to `gTTS`
- ✅ Background music mixing (upload your own track, or drop presets into `assets/music/`)
- ✅ 3 export formats: vertical (Reels/TikTok/Shorts), horizontal (YouTube), square (Instagram feed)
- ✅ Live slide preview before rendering
- ✅ Progress bar during rendering + in-browser video preview & mp4 download

## How it works

1. **Build tab** — type in your quiz, or upload a `quiz.json`.
2. **Preview tab** — see the themed intro/question/reveal slides as images before committing to a render.
3. **Render tab** — click render; the app:
   - synthesizes a voiceover clip per slide with `edge-tts` (falls back to `gTTS`),
   - draws each themed slide with Pillow (no ImageMagick dependency),
   - assembles everything with `moviepy`, mixing in background music at a volume you control,
   - gives you an in-app preview + download button.

## Project structure

```
trivia-video-app/
├── app.py                 # Streamlit UI (3 tabs: build / preview / render)
├── themes.py               # Theme, voice, and music design tokens
├── tts_engine.py            # edge-tts + gTTS voiceover synthesis
├── video_builder.py         # Pillow slide rendering + moviepy assembly
├── requirements.txt
├── packages.txt              # apt packages for Streamlit Cloud (ffmpeg)
├── assets/
│   ├── fonts/                # drop .ttf files here (see assets/fonts/README.md)
│   ├── music/                # drop .mp3 presets here (see assets/music/README.md)
│   └── samples/sample_quiz.json
└── README.md
```

## Run locally

```bash
git clone https://github.com/<your-username>/trivia-video-app.git
cd trivia-video-app

python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

pip install -r requirements.txt

# ffmpeg is required by moviepy/pydub — install it if you don't have it:
#   macOS:   brew install ffmpeg
#   Ubuntu:  sudo apt-get install ffmpeg
#   Windows: https://ffmpeg.org/download.html

streamlit run app.py
```

Then open the local URL Streamlit prints (usually `http://localhost:8501`).

## Deploy from GitHub to Streamlit Community Cloud (free)

1. Push this folder to a new GitHub repo:
   ```bash
   cd trivia-video-app
   git init
   git add .
   git commit -m "Initial commit: trivia quiz video generator"
   git branch -M main
   git remote add origin https://github.com/<your-username>/trivia-video-app.git
   git push -u origin main
   ```
2. Go to **https://share.streamlit.io** → **New app** → pick your repo/branch → set **Main file path** to `app.py` → **Deploy**.
3. Streamlit Cloud automatically installs `requirements.txt` and the apt package listed in `packages.txt` (`ffmpeg`), so no extra server config is needed.
4. First deploy can take a few minutes while `moviepy`/`ffmpeg` install.

> Note: `edge-tts` calls Microsoft's public endpoint over HTTPS. Streamlit Cloud allows outbound HTTPS by default, so this works out of the box. If you deploy somewhere with restricted egress, switch the sidebar's TTS engine to **gTTS**, which is more broadly allowed (and the app auto-falls-back to it anyway if `edge-tts` errors).

## Adding your own themes, voices, or music

- **Themes**: add a new entry to the `THEMES` dict in `themes.py` — every other file reads from there, nothing else needs to change.
- **Voices**: `edge-tts` supports 300+ voices across languages/accents. Add more entries to `VOICE_PRESETS` in `themes.py` using any voice ID from `edge-tts --list-voices`.
- **Music**: drop royalty-free mp3s into `assets/music/` using the filenames referenced in `MUSIC_LIBRARY` (see `assets/music/README.md`), or just let users upload their own track from the sidebar (already supported).
- **Fonts**: drop `.ttf` files into `assets/fonts/` (see `assets/fonts/README.md`) to replace the default fallback font per theme.

## Licensing notes

This repo does not bundle any copyrighted fonts, music, or voice audio.
Google Fonts (Bebas Neue, Poppins, Montserrat) are free under the SIL Open
Font License; add them yourself as described above. Source your own
royalty-free background music (YouTube Audio Library, Pixabay Music, Free
Music Archive, incompetech.com) and drop tracks into `assets/music/`.
