"""Procedural sound effects + background music (no external files).

Generates laser pews, explosions, hits, and a cool looping chiptune track at runtime.
Works with dummy driver (silent but no crash).
"""

from __future__ import annotations

import array
import math
import random

import pygame


SAMPLE_RATE = 22050


def _tone(freq: float, duration: float, volume: float = 0.5, wave: str = "sine", decay: bool = True) -> pygame.mixer.Sound:
    n = int(SAMPLE_RATE * duration)
    buf = array.array("h")
    amp = int(volume * 32767)
    for i in range(n):
        t = i / SAMPLE_RATE
        phase = 2 * math.pi * freq * t
        if wave == "square":
            s = 1.0 if math.sin(phase) > 0 else -1.0
        elif wave == "saw":
            s = 2 * (phase / (2 * math.pi) - math.floor(phase / (2 * math.pi) + 0.5))
        else:
            s = math.sin(phase)
        env = (1.0 - t / duration * 1.1) if decay else 1.0
        env = max(0.0, env)
        buf.append(int(s * amp * env))
    return pygame.mixer.Sound(buffer=buf.tobytes())


def _explosion(duration: float = 0.6, volume: float = 0.65) -> pygame.mixer.Sound:
    n = int(SAMPLE_RATE * duration)
    buf = array.array("h")
    amp = int(volume * 32767)
    for i in range(n):
        t = i / SAMPLE_RATE
        # Deep rumble + crackle
        low = math.sin(2 * math.pi * 70 * t) * 0.55
        noise = random.uniform(-1.0, 1.0) * 0.45
        s = low + noise
        env = max(0.0, 1.0 - (t * 1.7 / duration))
        buf.append(int(s * env * amp))
    snd = pygame.mixer.Sound(buffer=buf.tobytes())
    return snd


def _build_music(theme: str = "coast") -> pygame.mixer.Sound | None:
    """Creative theme-specific background music. No files needed."""
    dur = 9.0
    n = int(SAMPLE_RATE * dur)
    buf = array.array("h")
    base_amp = int(0.18 * 32767)

    if theme == "city":
        # Dark urban synthwave: tense, mechanical, heavy
        tempo = 1.7
        bass_notes = [98, 98, 110, 110, 123, 123, 98, 98, 87, 87]
        mid_notes = [196, 233, 262, 311, 349, 311, 262, 233, 196]
        lead_notes = [523, 587, 659, 784, 880, 784, 659, 587]
        drum_t = 0.18
        wave_type = "square"
    elif theme == "space":
        # Ethereal deep space: slow, ambient, twinkling highs, low drones
        tempo = 0.9
        bass_notes = [65, 65, 73, 73, 82, 82, 65, 65]
        mid_notes = [130, 146, 164, 174, 195, 174, 164, 146]
        lead_notes = [523, 587, 659, 698, 784, 698, 659, 587]
        drum_t = 0.05
        wave_type = "sine"
    elif theme == "water":
        # Aqua / water planet: bubbly water drops, calm flowing arpeggios
        tempo = 1.4
        bass_notes = [110, 110, 123, 123, 138, 138, 110, 110]
        mid_notes = [220, 246, 277, 311, 349, 311, 277, 246]
        lead_notes = [440, 494, 523, 587, 659, 587, 523, 494]
        drum_t = 0.08
        wave_type = "sine"
    elif theme == "asteroid":
        # Rocky asteroid fields: gritty, clanging, tense metallic
        tempo = 1.8
        bass_notes = [82, 82, 92, 92, 103, 103, 82, 82]
        mid_notes = [164, 184, 207, 233, 261, 233, 207, 184]
        lead_notes = [415, 466, 523, 587, 659, 587, 523, 466]
        drum_t = 0.22
        wave_type = "saw"
    elif theme == "sun":
        # Hot sun orbit: intense, excessive, fiery aggressive synths
        tempo = 2.4
        bass_notes = [55, 55, 62, 62, 69, 69, 55, 55]
        mid_notes = [110, 123, 139, 155, 174, 155, 139, 123]
        lead_notes = [698, 784, 880, 988, 1109, 988, 880, 784]
        drum_t = 0.15
        wave_type = "square"
    elif theme == "gun":
        # Gun field: industrial, pounding, mechanical war drums
        tempo = 2.0
        bass_notes = [73, 73, 82, 82, 92, 92, 73, 73]
        mid_notes = [146, 164, 184, 207, 233, 207, 184, 164]
        lead_notes = [466, 523, 587, 659, 740, 659, 587, 523]
        drum_t = 0.25
        wave_type = "saw"
    else:
        # Default coast: bright action
        tempo = 2.1
        bass_notes = [110, 110, 147, 147, 165, 165, 147, 147]
        mid_notes = [220, 277, 330, 370, 415, 370, 330, 277]
        lead_notes = [659, 784, 880, 988, 1047, 988, 880, 784]
        drum_t = 0.12
        wave_type = "sine"

    for i in range(n):
        t = i / SAMPLE_RATE
        beat = (t * tempo) % len(bass_notes)
        idx = int(beat)

        f_b = bass_notes[idx]
        f_m = mid_notes[idx % len(mid_notes)]
        f_l = lead_notes[idx % len(lead_notes)]

        # Bass with theme wave
        if wave_type == "square":
            s_b = 0.7 * (1 if math.sin(2 * math.pi * f_b * t) > 0 else -1)
        elif wave_type == "saw":
            s_b = 0.6 * (2 * ((2 * math.pi * f_b * t / (2 * math.pi)) % 1) - 1)
        else:
            s_b = 0.65 * math.sin(2 * math.pi * f_b * t)

        # Mid chords
        s_m = 0.32 * (math.sin(2 * math.pi * f_m * t) + 0.5 * math.sin(2 * math.pi * (f_m * 1.005) * t))

        # Lead with effects
        vib = math.sin(t * 6) * 0.012 if theme != "water" else math.sin(t * 3) * 0.008
        if wave_type == "square":
            s_l = 0.25 * (1 if math.sin(2 * math.pi * (f_l * (1 + vib)) * t) > 0 else -1)
        else:
            s_l = 0.26 * math.sin(2 * math.pi * (f_l * (1 + vib)) * t)

        # Drums / percussion tailored
        kick = 0.0
        if (beat % 1) < drum_t:
            kick = (1 - (beat % 1) / drum_t) * 0.45 * math.sin(2 * math.pi * 48 * t)
        if theme == "water":
            # Water drop like high clicks
            if (beat % 0.33) < 0.02:
                kick += 0.25 * math.sin(2 * math.pi * 1200 * t) * (1 - (beat % 0.33)/0.02)
        if theme == "sun":
            # Hot distorted kicks
            kick *= 1.3

        # Theme hats / extras
        hat = 0.0
        if (beat % 0.5) < 0.03:
            hat = random.uniform(-0.5, 0.5) * 0.1
        if theme == "asteroid":
            # Extra metallic clicks
            if (beat % 0.25) < 0.01:
                hat += random.uniform(-0.4, 0.4) * 0.15

        env = 0.65 + 0.35 * math.sin(t * 0.35)
        if theme == "sun":
            env *= (0.8 + 0.2 * math.sin(t * 8))  # pulsing heat
        val = (s_b + s_m + s_l + kick + hat) * base_amp * env
        buf.append(int(max(-32767, min(32767, val))))

    return pygame.mixer.Sound(buffer=buf.tobytes())


class SoundManager:
    def __init__(self) -> None:
        self.enabled = False
        self.shoot: pygame.mixer.Sound | None = None
        self.explode: pygame.mixer.Sound | None = None
        self.hit: pygame.mixer.Sound | None = None
        self.pickup: pygame.mixer.Sound | None = None
        self.powerup: pygame.mixer.Sound | None = None
        self.warning: pygame.mixer.Sound | None = None
        self.shield: pygame.mixer.Sound | None = None
        self.boss_explode: pygame.mixer.Sound | None = None
        self.missile: pygame.mixer.Sound | None = None
        self.music: pygame.mixer.Sound | None = None

        try:
            pygame.mixer.init(frequency=SAMPLE_RATE, size=-16, channels=1, buffer=512)
            pygame.mixer.set_num_channels(16)
            self.enabled = True
            self._build()
        except Exception:
            # No audio device or mixer fail (dummy/headless etc). Silent is fine.
            self.enabled = False

    def _build(self) -> None:
        # Pew pew laser (short square zap, SkyForce-ish)
        self.shoot = _tone(920, 0.055, volume=0.32, wave="square")
        if self.shoot:
            self.shoot.set_volume(0.38)

        # Big satisfying boom
        self.explode = _explosion(0.58, volume=0.72)
        if self.explode:
            self.explode.set_volume(0.75)

        # Oof / hit thunk
        self.hit = _tone(185, 0.09, volume=0.48, wave="sine")
        if self.hit:
            self.hit.set_volume(0.55)

        self.pickup = _tone(1320, 0.07, volume=0.28, wave="sine")
        if self.pickup:
            self.pickup.set_volume(0.42)

        self.powerup = _tone(660, 0.16, volume=0.38, wave="saw", decay=True)
        if self.powerup:
            self.powerup.set_volume(0.55)

        self.warning = _tone(320, 0.18, volume=0.35, wave="square", decay=False)
        if self.warning:
            self.warning.set_volume(0.42)

        self.shield = _tone(520, 0.2, volume=0.32, wave="sine", decay=True)
        if self.shield:
            self.shield.set_volume(0.48)

        self.boss_explode = _explosion(0.95, volume=0.9)
        if self.boss_explode:
            self.boss_explode.set_volume(0.82)

        self.missile = _tone(220, 0.08, volume=0.25, wave="saw")
        if self.missile:
            self.missile.set_volume(0.35)

        # Pre-generate different musics per theme - creative and fitting
        self.music_coast = _build_music("coast")
        self.music_city = _build_music("city")
        self.music_space = _build_music("space")
        self.music_water = _build_music("water")
        self.music_asteroid = _build_music("asteroid")
        self.music_sun = _build_music("sun")
        self.music_gun = _build_music("gun")

        vols = {"coast": 0.16, "city": 0.15, "space": 0.12, "water": 0.14, "asteroid": 0.17, "sun": 0.18, "gun": 0.16}
        for mname in ["coast", "city", "space", "water", "asteroid", "sun", "gun"]:
            m = getattr(self, f"music_{mname}")
            if m:
                m.set_volume(vols[mname])

        # default
        self.music = self.music_coast

    def play_shoot(self) -> None:
        if self.enabled and self.shoot:
            self.shoot.play()

    def play_explode(self) -> None:
        if self.enabled and self.explode:
            self.explode.play()

    def play_hit(self) -> None:
        if self.enabled and self.hit:
            self.hit.play()

    def play_pickup(self) -> None:
        if self.enabled and self.pickup:
            self.pickup.play()

    def play_powerup(self) -> None:
        if self.enabled and self.powerup:
            self.powerup.play()

    def play_warning(self) -> None:
        if self.enabled and self.warning:
            self.warning.play()

    def play_shield(self) -> None:
        if self.enabled and self.shield:
            self.shield.play()

    def play_boss_explode(self) -> None:
        if self.enabled and self.boss_explode:
            self.boss_explode.play()

    def play_missile(self) -> None:
        if self.enabled and self.missile:
            self.missile.play()

    def start_music(self, theme: str = "coast") -> None:
        if not self.enabled:
            return
        music_map = {
            "city": self.music_city,
            "space": self.music_space,
            "water": self.music_water,
            "asteroid": self.music_asteroid,
            "sun": self.music_sun,
            "gun": self.music_gun,
        }
        selected = music_map.get(theme, self.music_coast)
        if selected:
            self.music = selected
        elif self.music_coast:
            self.music = self.music_coast
        if self.music:
            self.music.stop()
            self.music.play(loops=-1)

    def stop_music(self) -> None:
        if self.enabled and self.music:
            self.music.stop()

    def pause(self) -> None:
        if self.enabled:
            pygame.mixer.pause()

    def unpause(self) -> None:
        if self.enabled:
            pygame.mixer.unpause()


# Global-ish for convenience
_manager: SoundManager | None = None

def get_sound_manager() -> SoundManager:
    global _manager
    if _manager is None:
        _manager = SoundManager()
    return _manager
