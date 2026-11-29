import pygame
import math
import random
import time

# ============================================================================
# VEXA v1.0 - Milestone 1: Expressive Cyber-AI Face & Emotion State Machine
# Author: Abdul Wali Khan
# ============================================================================

pygame.init()

# Window Configuration
WIDTH, HEIGHT = 460, 280
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("VEXA // Cyber-AI Companion v1.0")
clock = pygame.time.Clock()

# Cyberpunk Color Palette
BG_COLOR = (10, 14, 24)
FRAME_COLOR = (22, 30, 48)
CYAN_EYE = (0, 245, 255)
HAPPY_GREEN = (0, 255, 170)
ALERT_RED = (255, 45, 85)
SLEEPY_PURPLE = (165, 110, 255)
TEXT_DIM = (120, 140, 170)

font_hud = pygame.font.SysFont("consolas", 13, bold=True)
font_status = pygame.font.SysFont("consolas", 15, bold=True)


class EmotionEngine:
    """Manages VEXA's internal mood, energy decay, and interactive reactions."""
    def __init__(self):
        self.mood = "CURIOUS"       # CURIOUS, HAPPY, SLEEPY, ALERT
        self.energy = 100.0
        self.affection = 50.0
        self.last_interaction = time.time()
        self.mood_override_until = 0.0
        self.status_line = "SYSTEM ONLINE // MONITORING WORKSPACE"

    def trigger_mood(self, mood, duration, status_text):
        self.mood = mood
        self.mood_override_until = time.time() + duration
        self.status_line = status_text
        self.last_interaction = time.time()

    def pet(self):
        self.affection = min(100.0, self.affection + 8.0)
        self.energy = min(100.0, self.energy + 5.0)
        self.trigger_mood("HAPPY", 2.5, "AFFECTION +8 // NEURAL CORE WARM")

    def toggle_cyber_alert(self):
        if self.mood == "ALERT":
            self.trigger_mood("CURIOUS", 1.5, "THREAT CLEARED // PERIMETER SECURE")
        else:
            self.trigger_mood("ALERT", 6.0, "INTRUSION SCAN ACTIVE // ZERO-TRUST ON")

    def update(self, dt):
        now = time.time()
        idle_seconds = now - self.last_interaction
        self.energy = max(10.0, self.energy - dt * 0.8)

        if now < self.mood_override_until:
            return

        if idle_seconds > 12.0 or self.energy < 25.0:
            self.mood = "SLEEPY"
            self.status_line = "IDLE MODE // LOW POWER STANDBY..."
        else:
            self.mood = "CURIOUS"
            self.status_line = "VEXA ACTIVE // TRACKING USER INPUT"


class VexaFace:
    """Renders animated procedural eyes with blinking, gaze tracking, and mood shapes."""
    def __init__(self):
        self.blink_timer = 0.0
        self.next_blink = random.uniform(2.0, 4.5)
        self.blink_progress = 0.0
        self.is_blinking = False
        self.look_x = 0.0
        self.look_y = 0.0
        self.pulse = 0.0

    def update(self, dt, mouse_pos, engine):
        self.pulse += dt * 4.0
        target_x = ((mouse_pos[0] - WIDTH / 2) / (WIDTH / 2)) * 22
        target_y = ((mouse_pos[1] - HEIGHT / 2) / (HEIGHT / 2)) * 14
        if engine.mood == "SLEEPY":
            target_x *= 0.2
            target_y = 8.0

        self.look_x += (target_x - self.look_x) * 8 * dt
        self.look_y += (target_y - self.look_y) * 8 * dt

        self.blink_timer += dt
        if not self.is_blinking and self.blink_timer >= self.next_blink:
            self.is_blinking = True
            self.blink_timer = 0.0
            self.next_blink = random.uniform(2.2, 5.0)

        if self.is_blinking:
            self.blink_progress += dt * 9.0
            if self.blink_progress >= 2.0:
                self.blink_progress = 0.0
                self.is_blinking = False

    def get_eye_color(self, mood):
        return {
            "HAPPY": HAPPY_GREEN,
            "ALERT": ALERT_RED,
            "SLEEPY": SLEEPY_PURPLE
        }.get(mood, CYAN_EYE)

    def draw_single_eye(self, surface, cx, cy, mood, color, is_left):
        eye_w, eye_h = 88, 96
        blink_factor = max(0.08, abs(1.0 - self.blink_progress)) if self.is_blinking else 1.0
        if mood == "SLEEPY":
            blink_factor = min(blink_factor, 0.35)

        cur_h = int(eye_h * blink_factor)
        rect = pygame.Rect(cx - eye_w // 2, cy - cur_h // 2, eye_w, cur_h)

        # Neon outer glow
        glow_surf = pygame.Surface((eye_w + 30, cur_h + 30), pygame.SRCALPHA)
        glow_alpha = int(45 + 15 * math.sin(self.pulse))
        pygame.draw.rect(
            glow_surf,
            (color[0], color[1], color[2], glow_alpha),
            (15, 15, eye_w, cur_h),
            border_radius=26
        )
        surface.blit(glow_surf, (rect.x - 15, rect.y - 15))

        # Happy curved eyes
        if mood == "HAPPY" and not self.is_blinking:
            arc_rect = pygame.Rect(cx - 44, cy - 22, 88, 70)
            pygame.draw.arc(surface, color, arc_rect, 0.2, math.pi - 0.2, 11)
            return

        pygame.draw.rect(surface, color, rect, border_radius=24)

        # Cyber inner pupil
        if cur_h > 35:
            pupil_rect = pygame.Rect(cx - 18, cy - 16, 36, 32)
            pygame.draw.rect(surface, BG_COLOR, pupil_rect, border_radius=10)
            pygame.draw.circle(surface, (255, 255, 255), (cx - 8, cy - 7), 4)

        # Angled cyber-brow in ALERT mode
        if mood == "ALERT":
            if is_left:
                pts = [(cx - 50, cy - 55), (cx + 50, cy - 22), (cx + 50, cy - 55)]
            else:
                pts = [(cx - 50, cy - 22), (cx + 50, cy - 55), (cx - 50, cy - 55)]
            pygame.draw.polygon(surface, BG_COLOR, pts)

    def draw(self, surface, engine):
        color = self.get_eye_color(engine.mood)
        left_x = int(WIDTH * 0.33 + self.look_x)
        right_x = int(WIDTH * 0.67 + self.look_x)
        eye_y = int(HEIGHT * 0.47 + self.look_y)

        self.draw_single_eye(surface, left_x, eye_y, engine.mood, color, True)
        self.draw_single_eye(surface, right_x, eye_y, engine.mood, color, False)


def draw_hud(surface, engine):
    pygame.draw.rect(surface, FRAME_COLOR, (8, 8, WIDTH - 16, HEIGHT - 16), width=2, border_radius=18)

    top_text = font_hud.render(
        f"VEXA // MOOD: {engine.mood}   ENERGY: {int(engine.energy)}%   BOND: {int(engine.affection)}%",
        True, TEXT_DIM
    )
    surface.blit(top_text, (22, 18))

    status_color = ALERT_RED if engine.mood == "ALERT" else CYAN_EYE
    status_surf = font_status.render(f"> {engine.status_line}", True, status_color)
    surface.blit(status_surf, (22, HEIGHT - 48))

    hint_surf = font_hud.render("[CLICK] Pet VEXA   [SPACE] Cyber-Alert   [W] Wake", True, TEXT_DIM)
    surface.blit(hint_surf, (22, HEIGHT - 28))


def main():
    engine = EmotionEngine()
    face = VexaFace()
    running = True

    while running:
        dt = clock.tick(60) / 1000.0
        mouse_pos = pygame.mouse.get_pos()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.MOUSEBUTTONDOWN:
                engine.pet()
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_SPACE:
                    engine.toggle_cyber_alert()
                elif event.key == pygame.K_w:
                    engine.energy = 100.0
                    engine.trigger_mood("CURIOUS", 2.0, "NEURAL CORE RECHARGED // READY")

        engine.update(dt)
        face.update(dt, mouse_pos, engine)

        screen.fill(BG_COLOR)
        face.draw(screen, engine)
        draw_hud(screen, engine)
        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()