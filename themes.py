"""
themes.py
Visual theme definitions for the trivia video generator.

Each theme is a self-contained design token set: background treatment,
palette, and font choices. Adding a new theme = adding one dict entry;
the renderer (video_builder.py) reads these tokens and never hardcodes
colors itself.
"""

from typing import Dict, List, Optional, Tuple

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
    "Ocean Breeze": {
        "description": "Cool teal-to-blue gradient with crisp white cards — calm, modern, and easy to read.",
        "gradient": ((10, 60, 90), (5, 110, 130)),
        "accent": (0, 220, 200),
        "wrong": (60, 90, 100),
        "text": (255, 255, 255),
        "text_dim": (190, 225, 230),
        "option_bg": (15, 80, 105),
        "option_border": (0, 220, 200),
        "display_font": "montserrat_black",
        "body_font": "montserrat_regular",
        "card_style": "pill",
    },
    "Retro Game Show": {
        "description": "Hot pink and electric blue on black — 80s arcade marquee energy.",
        "gradient": ((25, 5, 35), (10, 5, 20)),
        "accent": (255, 0, 128),
        "wrong": (60, 60, 70),
        "text": (0, 240, 255),
        "text_dim": (200, 180, 255),
        "option_bg": (35, 10, 50),
        "option_border": (0, 240, 255),
        "display_font": "bebas",
        "body_font": "poppins_regular",
        "card_style": "square",
    },
    "Corporate Clean": {
        "description": "Light grey with a single blue accent — safe, professional, presentation-friendly.",
        "gradient": ((246, 247, 250), (230, 233, 240)),
        "accent": (37, 99, 235),
        "wrong": (210, 210, 215),
        "text": (25, 30, 40),
        "text_dim": (90, 95, 110),
        "option_bg": (255, 255, 255),
        "option_border": (210, 214, 225),
        "display_font": "montserrat_black",
        "body_font": "montserrat_regular",
        "card_style": "square",
    },
    "Halloween Spooky": {
        "description": "Black-to-deep-purple with pumpkin orange accents — seasonal horror-trivia mood.",
        "gradient": ((10, 6, 14), (35, 10, 45)),
        "accent": (255, 140, 0),
        "wrong": (60, 40, 70),
        "text": (240, 230, 255),
        "text_dim": (170, 140, 200),
        "option_bg": (28, 12, 38),
        "option_border": (255, 140, 0),
        "display_font": "bebas",
        "body_font": "poppins_regular",
        "card_style": "pill",
    },
    "Christmas Sparkle": {
        "description": "Deep evergreen with festive red and gold accents.",
        "gradient": ((6, 40, 24), (10, 60, 36)),
        "accent": (220, 40, 50),
        "wrong": (70, 80, 75),
        "text": (255, 255, 255),
        "text_dim": (210, 230, 215),
        "option_bg": (12, 55, 34),
        "option_border": (240, 200, 90),
        "display_font": "montserrat_black",
        "body_font": "poppins_regular",
        "card_style": "pill",
    },
    "Cyberpunk Grid": {
        "description": "Near-black with acid yellow-green and magenta duotone accents — high-energy tech vibe.",
        "gradient": ((8, 8, 12), (18, 8, 24)),
        "accent": (215, 255, 0),
        "wrong": (55, 45, 65),
        "text": (255, 255, 255),
        "text_dim": (255, 120, 220),
        "option_bg": (24, 16, 32),
        "option_border": (255, 0, 200),
        "display_font": "bebas",
        "body_font": "montserrat_regular",
        "card_style": "underline",
    },
    "Golden Hour": {
        "description": "Warm cream-to-amber gradient with deep brown text — elegant, editorial feel.",
        "gradient": ((250, 230, 200), (235, 170, 110)),
        "accent": (180, 90, 30),
        "wrong": (210, 195, 175),
        "text": (60, 35, 20),
        "text_dim": (110, 80, 55),
        "option_bg": (255, 246, 235),
        "option_border": (200, 150, 100),
        "display_font": "poppins_bold",
        "body_font": "poppins_regular",
        "card_style": "underline",
    },
    "Forest Adventure": {
        "description": "Mossy greens and earthy browns — nature, geography, and outdoors quizzes.",
        "gradient": ((20, 45, 30), (45, 65, 35)),
        "accent": (200, 220, 60),
        "wrong": (75, 85, 65),
        "text": (245, 250, 235),
        "text_dim": (195, 210, 175),
        "option_bg": (30, 55, 38),
        "option_border": (200, 220, 60),
        "display_font": "montserrat_black",
        "body_font": "montserrat_regular",
        "card_style": "square",
    },
    "Cotton Candy": {
        "description": "Playful lilac-to-pink gradient with bubbly rounded cards — kid- and family-friendly.",
        "gradient": ((225, 210, 250), (255, 200, 230)),
        "accent": (150, 90, 230),
        "wrong": (225, 220, 230),
        "text": (60, 40, 80),
        "text_dim": (120, 100, 140),
        "option_bg": (255, 255, 255),
        "option_border": (200, 170, 240),
        "display_font": "poppins_bold",
        "body_font": "poppins_regular",
        "card_style": "pill",
    },
    "Midnight Gold": {
        "description": "Black with metallic gold accents — premium, awards-show feel.",
        "gradient": ((12, 12, 14), (24, 20, 10)),
        "accent": (212, 175, 55),
        "wrong": (55, 55, 58),
        "text": (245, 240, 225),
        "text_dim": (170, 160, 140),
        "option_bg": (26, 24, 20),
        "option_border": (212, 175, 55),
        "display_font": "montserrat_black",
        "body_font": "montserrat_regular",
        "card_style": "underline",
    },
    "Tropical Vibes": {
        "description": "Vivid turquoise-to-lime gradient — summer, travel, and pop trivia.",
        "gradient": ((0, 150, 160), (120, 200, 60)),
        "accent": (255, 90, 90),
        "wrong": (90, 130, 110),
        "text": (255, 255, 255),
        "text_dim": (225, 250, 220),
        "option_bg": (0, 110, 120),
        "option_border": (255, 90, 90),
        "display_font": "bebas",
        "body_font": "poppins_regular",
        "card_style": "pill",
    },
}

THEME_NAMES: List[str] = list(THEMES.keys())


def get_theme(name: str) -> Dict:
    return THEMES.get(name, THEMES[THEME_NAMES[0]])


def customize_theme(
    base_theme: Dict,
    font_scale: float = 1.0,
    bg_mode: str = "gradient",
    bg_color: Optional[Tuple[int, int, int]] = None,
    bg_image=None,
    watermark_image=None,
    watermark_position: str = "bottom-right",
    watermark_opacity: float = 0.85,
    watermark_scale: float = 0.15,
) -> Dict:
    """
    Return a copy of base_theme with rendering overrides applied.
    bg_mode: "gradient" (theme default) | "solid" | "image" | "animated"
    bg_color: RGB tuple, used when bg_mode == "solid"
    bg_image: a PIL.Image, used when bg_mode == "image"
    watermark_image: a PIL.Image (ideally RGBA with transparency) or None
    watermark_position: "top-left" | "top-right" | "bottom-left" | "bottom-right" | "center"
    watermark_opacity: 0.0-1.0
    watermark_scale: watermark width as a fraction of frame width (e.g. 0.15 = 15%)
    """
    theme = dict(base_theme)  # shallow copy is enough; we only add/replace keys
    theme["_font_scale"] = font_scale
    theme["_bg_mode"] = bg_mode
    theme["_bg_color"] = bg_color
    theme["_bg_image"] = bg_image
    theme["_watermark_image"] = watermark_image
    theme["_watermark_position"] = watermark_position
    theme["_watermark_opacity"] = watermark_opacity
    theme["_watermark_scale"] = watermark_scale
    return theme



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
