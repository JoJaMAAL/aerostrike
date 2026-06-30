"""Visual feedback: particles, screen shake, floating text."""

from __future__ import annotations

import random

import pygame

from game.ui.rendering import draw_glow_circle


class Particle:
    __slots__ = ("x", "y", "vx", "vy", "life", "max_life", "color", "size")

    def __init__(self, x, y, vx, vy, life, color, size=3):
        self.x, self.y, self.vx, self.vy = x, y, vx, vy
        self.life = self.max_life = life
        self.color = color
        self.size = size


class Shockwave:
    __slots__ = ("x", "y", "radius", "max_radius", "life", "max_life", "color")

    def __init__(self, x, y, max_radius, life, color):
        self.x = x
        self.y = y
        self.radius = 4
        self.max_radius = max_radius
        self.life = self.max_life = life
        self.color = color


class FloatingText:
    __slots__ = ("x", "y", "text", "color", "life", "vy")

    def __init__(self, x, y, text, color=(255, 255, 255)):
        self.x, self.y, self.text, self.color = x, y, text, color
        self.life = 1.2
        self.vy = -40


class EffectsSystem:
    def __init__(self) -> None:
        self.particles: list[Particle] = []
        self.shockwaves: list[Shockwave] = []
        self.floating_texts: list[FloatingText] = []
        self.shake_timer = 0.0
        self.shake_intensity = 0.0
        self.hit_stop = 0.0
        self.flash_alpha = 0

    def add_explosion(self, x: float, y: float, color=(255, 140, 60), count: int = 22) -> None:
        # Core flash - white hot center
        for _ in range(count // 2):
            self.particles.append(
                Particle(
                    x + random.uniform(-3, 3),
                    y + random.uniform(-3, 3),
                    random.uniform(-50, 50),
                    random.uniform(-50, 50),
                    random.uniform(0.12, 0.3),
                    (255, 255, 220),
                    random.randint(4, 8),
                )
            )
        # Orange / red debris (SkyForce style big boom) - varied
        for _ in range(count):
            vx = random.uniform(-180, 180)
            vy = random.uniform(-180, 180)
            c = random.choice([color, (255, 100, 30), (220, 60, 20), (255, 180, 50), (255, 220, 100)])
            life = random.uniform(0.3, 1.0)
            sz = random.randint(2, 7)
            self.particles.append(Particle(x, y, vx, vy, life, c, sz))
        # Slow dark smoke + sparks
        for _ in range(7):
            self.particles.append(
                Particle(
                    x, y,
                    random.uniform(-40, 40), random.uniform(-30, 15),
                    random.uniform(0.5, 1.2),
                    (50, 45, 40),
                    random.randint(5, 9),
                )
            )
        # Bright sparks
        for _ in range(6):
            self.particles.append(
                Particle(
                    x + random.uniform(-10, 10), y + random.uniform(-10, 10),
                    random.uniform(-120, 120), random.uniform(-120, 120),
                    random.uniform(0.2, 0.5),
                    (255, 255, 255),
                    random.randint(1, 3),
                )
            )
        self.shockwaves.append(Shockwave(x, y, 42 + count, 0.34, (255, 220, 140)))
        self.flash_alpha = max(self.flash_alpha, 42)
        self.shake(0.25, 8)

    def shake(self, duration: float, intensity: float) -> None:
        self.shake_timer = max(self.shake_timer, duration)
        self.shake_intensity = max(self.shake_intensity, intensity)

    def add_text(self, x: float, y: float, text: str, color=(255, 255, 100)) -> None:
        self.floating_texts.append(FloatingText(x, y, text, color))

    def add_muzzle_flash(self, x: float, y: float, count: int = 3) -> None:
        for _ in range(count):
            self.particles.append(
                Particle(
                    x + random.uniform(-4, 4),
                    y + random.uniform(-1, 1),
                    random.uniform(-25, 25),
                    random.uniform(-90, -15),
                    random.uniform(0.08, 0.16),
                    (255, 255, 210),
                    random.randint(2, 3),
                )
            )

    def trigger_hit_stop(self, duration: float = 0.05) -> None:
        self.hit_stop = max(self.hit_stop, duration)

    def get_offset(self) -> tuple[int, int]:
        if self.shake_timer <= 0:
            return 0, 0
        return (
            int(random.uniform(-self.shake_intensity, self.shake_intensity)),
            int(random.uniform(-self.shake_intensity, self.shake_intensity)),
        )

    def update(self, dt: float) -> float:
        if self.hit_stop > 0:
            self.hit_stop -= dt
            return 0.0
        if self.shake_timer > 0:
            self.shake_timer -= dt
            if self.shake_timer <= 0:
                self.shake_intensity = 0
        for p in self.particles:
            p.x += p.vx * dt
            p.y += p.vy * dt
            p.life -= dt
        self.particles = [p for p in self.particles if p.life > 0]
        for wave in self.shockwaves:
            wave.life -= dt
            wave.radius = wave.max_radius * (1 - max(0.0, wave.life / wave.max_life))
        self.shockwaves = [w for w in self.shockwaves if w.life > 0]
        self.flash_alpha = max(0, self.flash_alpha - int(240 * dt))
        for t in self.floating_texts:
            t.y += t.vy * dt
            t.life -= dt
        self.floating_texts = [t for t in self.floating_texts if t.life > 0]
        return dt

    def draw(self, surface: pygame.Surface, font: pygame.font.Font | None = None) -> None:
        for p in self.particles:
            life_ratio = max(0.05, p.life / p.max_life)
            c = p.color[:3] if len(p.color) >= 3 else p.color
            # Bright core + fade rim for more impact
            sz = max(1, int(p.size * (0.6 + 0.6 * life_ratio)))
            pygame.draw.circle(surface, c, (int(p.x), int(p.y)), sz)
            if p.size > 3 and life_ratio > 0.4:
                pygame.draw.circle(surface, (min(255, c[0]+40), min(255, c[1]+30), min(255, c[2]+20)), (int(p.x), int(p.y)), max(1, sz-2))
        for wave in self.shockwaves:
            ratio = max(0.0, wave.life / wave.max_life)
            alpha = int(130 * ratio)
            center = (int(wave.x), int(wave.y))
            draw_glow_circle(surface, wave.color, center, int(wave.radius), alpha, 1)
            pygame.draw.circle(surface, wave.color, center, int(wave.radius), 1)
        if self.flash_alpha > 0:
            flash = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
            flash.fill((255, 245, 210, min(70, self.flash_alpha)))
            surface.blit(flash, (0, 0))
        if font:
            for t in self.floating_texts:
                txt = font.render(t.text, True, t.color)
                surface.blit(txt, (int(t.x), int(t.y)))
