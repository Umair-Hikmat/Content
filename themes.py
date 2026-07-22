"""
themes.py
Visual theme definitions for the trivia video generator.

Each theme is a self-contained design token set: background treatment,
palette, and font choices. Adding a new theme = adding one dict entry;
the renderer (video_builder.py) reads these tokens and never hardcodes
colors itself.
"""

from typing import Dict, List, Tuple

# ---------------------------------------------------------------------------
# Font resolution
# ---------------------------------------------------------------------------
# We look for real font files under assets/fonts/<name>.ttf. If a font isn't
# present (e.g. you haven't dropped the .ttf in yet), the renderer falls back
# to PIL's built-in font so the app never crashes on a missing file.
FONT_DIR = "assets/fonts"

FONT_FILES = {
    "bebas": f"{FONT_DIR}/BebasNeue-Regular.ttf",       # bold condensed display
    "poppins_bold": f"{FONT_DIR}/Poppins-Bold.ttf",
    "poppins_regular": f"{FONT_DIR}/Poppins-Regular.ttf",
    "montserrat_black": f"{FONT_DIR}/Montserrat-Black.ttf",
    "montserrat_regular": f"{FONT_DIR}/Montserrat-Regular.ttf",
    "dejavu_bold": None,   # signals "use PIL default bold" (always available)
    "dejavu_regular": None,
}

# ---------------------------------------------------------------------------
# Themes
# ---------------------------------------------------------------------------
# gradient: (top_rgb, bottom_rgb) for a vertical gradient background
# accent:   highlight color used for the correct-answer reveal / progress bar
# wrong:    color used to visually "grey out" incorrect options on reveal
# text / text_dim: primary and secondary text colors
# option_bg: fill color for the option pill/card behind each answer choice
# display_font / body_font: keys into FONT_FILES
# card_style: "pill" | "square" | "underline" -> shape of option chips

THEMES: Dict[str, Dict] = {
    "Neon Arcade": {
        "description": "Electric purple-to-blue gradient, bold condensed type — built for fast-paced pop quizzes.",
        "gradient": ((20, 8, 48), (6, 20, 60)),
        "accent": (0, 255, 170),
        "wrong": (90, 40, 110),
        "text": (255, 255, 255),
        "text_dim": (200, 190, 255),
        "option_bg": (40, 20, 80),
        "option_border": (140, 90, 255),
        "display_font": "bebas",
        "body_font": "poppins_regular",
        "card_style": "pill",
    },
    "Classic Gameshow": {
        "description": "Deep navy with gold accents — timeless TV quiz-show energy.",
        "gradient": ((10, 20, 45), (5, 10, 25)),
        "accent": (255, 200, 60),
        "wrong": (70, 70, 80),
        "text": (255, 255, 255),
        "text_dim": (190, 195, 210),
        "option_bg": (20, 35, 70),
        "option_border": (255, 200, 60),
        "display_font": "montserrat_black",
        "body_font": "montserrat_regular",
        "card_style": "square",
    },
    "Pastel Pop": {
        "description": "Soft blush-and-mint gradient with rounded, friendly type — great for casual/social quizzes.",
        "gradient": ((255, 214, 224), (200, 236, 232)),
        "accent": (255, 111, 145),
        "wrong": (220, 220, 220),
        "text": (50, 40, 55),
        "text_dim": (110, 100, 115),
        "option_bg": (255, 255, 255),
        "option_border": (255, 179, 198),
        "display_font": "poppins_bold",
        "body_font": "poppins_regular",
        "card_style": "pill",
    },
    "Dark Mode Minimal": {
        "description": "Near-black canvas, single acid accent, lots of negative space — modern and clean.",
        "gradient": ((14, 14, 16), (8, 8, 10)),
        "accent": (198, 255, 71),
        "wrong": (50, 50, 54),
        "text": (245, 245, 245),
        "text_dim": (150, 150, 155),
        "option_bg": (26, 26, 30),
        "option_border": (60, 60, 66),
        "display_font": "montserrat_black",
        "body_font": "montserrat_regular",
        "card_style": "underline",
    },
    "Sunset Trivia": {
        "description": "Warm orange-to-magenta gradient — energetic, great for entertainment/pop-culture quizzes.",
        "gradient": ((255, 140, 66), (172, 40, 110)),
        "accent": (255, 235, 59),
        "wrong": (150, 90, 100),
        "text": (255, 255, 255),
        "text_dim": (255, 224, 200),
        "option_bg": (120, 40, 70),
        "option_border": (255, 200, 100),
        "display_font": "bebas",
        "body_font": "poppins_regular",
        "card_style": "pill",
    },
}

THEME_NAMES: List[str] = list(THEMES.keys())


def get_theme(name: str) -> Dict:
    return THEMES.get(name, THEMES[THEME_NAMES[0]])


# ---------------------------------------------------------------------------
# Voice presets (mapped to edge-tts voice IDs — natural neural voices, free)
# ---------------------------------------------------------------------------
VOICE_PRESETS: Dict[str, str] = {
    "Aria (US, female, upbeat)": "en-US-AriaNeural",
    "Guy (US, male, energetic)": "en-US-GuyNeural",
    "Jenny (US, female, warm)": "en-US-JennyNeural",
    "Sonia (UK, female, crisp)": "en-GB-SoniaNeural",
    "Ryan (UK, male, formal)": "en-GB-RyanNeural",
    "Natasha (AU, female, friendly)": "en-AU-NatashaNeural",
    "William (AU, male, relaxed)": "en-AU-WilliamNeural",
}

# Fallback gTTS language/accent options (used if edge-tts is unavailable,
# e.g. no outbound network access in the deployment environment)
GTTS_PRESETS: Dict[str, Tuple[str, str]] = {
    "English (US)": ("en", "us"),
    "English (UK)": ("en", "co.uk"),
    "English (Australia)": ("en", "com.au"),
    "English (India)": ("en", "co.in"),
}

# ---------------------------------------------------------------------------
# Bundled royalty-free-style music slots.
# We do not ship actual audio (licensing), but define named "slots" the user
# drops their own royalty-free tracks into under assets/music/<file>.
# ---------------------------------------------------------------------------
MUSIC_LIBRARY: Dict[str, str] = {
    "Upbeat Corporate": "assets/music/upbeat_corporate.mp3",
    "Chill Lounge": "assets/music/chill_lounge.mp3",
    "Epic Cinematic": "assets/music/epic_cinematic.mp3",
    "8-Bit Arcade": "assets/music/8bit_arcade.mp3",
    "None (voiceover only)": "",
}
