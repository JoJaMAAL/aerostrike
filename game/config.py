"""Global game configuration."""

GAME_TITLE = "AeroStrike"
SCREEN_WIDTH = 480
SCREEN_HEIGHT = 800
FPS = 60
DATA_DIR = "game/data"
SAVE_PATH = "save/profile.json"
PROFILE_VERSION = 1

COLORS = {
    "bg_dark": (12, 18, 32),
    "bg_mid": (24, 36, 58),
    "accent": (64, 196, 255),
    "accent2": (255, 180, 64),
    "danger": (255, 72, 96),
    "success": (72, 220, 140),
    "text": (230, 240, 255),
    "text_dim": (140, 160, 190),
    "player": (80, 200, 255),
    "enemy": (255, 90, 70),
    "boss": (200, 60, 220),
    "pickup_star": (255, 220, 80),
    "pickup_health": (80, 255, 120),
    "pickup_shield": (100, 180, 255),
    "hud_bar": (40, 60, 90),
}

DIFFICULTY_PROFILES = {
    "normal": {"hp": 1.0, "damage": 1.0, "bullet_speed": 1.0, "spawn_density": 1.0},
    "hard": {"hp": 1.5, "damage": 1.4, "bullet_speed": 1.2, "spawn_density": 1.25},
    "insane": {"hp": 2.5, "damage": 2.2, "bullet_speed": 1.5, "spawn_density": 1.5},
}