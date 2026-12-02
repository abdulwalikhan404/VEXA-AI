import os
import sys
import re
import time
import math
import random
import asyncio
import threading
import pygame
import edge_tts
from dotenv import load_dotenv
from google import genai
from google.genai import types
from vexa_voice import VexaVoiceListener

# ============================================================================
# VEXA v3.0 - Advanced Neural HUD & 8-Emotion Cyber-Visor
# Author: Abdul Wali Khan
# ============================================================================

if getattr(sys, "frozen", False):
    BASE_DIR = os.path.dirname(sys.executable)
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
os.chdir(BASE_DIR)

load_dotenv(os.path.join(BASE_DIR, ".env"))
API_KEY = os.getenv("GEMINI_API_KEY")

if not API_KEY or API_KEY == "paste_your_AIza_key_here":
    raise SystemExit("Missing GEMINI_API_KEY in .env file!")

client = genai.Client(api_key=API_KEY)

MOOD_LIST = ["CURIOUS", "HAPPY", "EXCITED", "SASSY", "ALERT", "SAD", "SLEEPY", "THINKING"]

SYSTEM_PROMPT = """
You are VEXA (Virtual Emotion & Xecution Agent), an expressive, witty cyber-AI desktop companion built by Abdul Wali Khan.
Keep responses crisp, conversational, and under 2-3 short sentences so they sound natural when spoken aloud.
You love cybersecurity, Python, C++, and building cool AI systems.
ALWAYS start your response with ONE emotion tag in brackets from this exact list:
[CURIOUS], [HAPPY], [EXCITED], [SASSY], [ALERT], [SAD], or [SLEEPY]
Match your emotion tag genuinely to the tone of your reply!
Example: [EXCITED] Whoa, compiling straight to a native executable?! Let's push those limits, Wali!
"""

VOICE_NAME = "en-US-AvaNeural"
VOICE_FILE = os.path.join(BASE_DIR, "vexa_reply.mp3")

# Emotion-driven edge-tts prosody (rate & pitch)
MOOD_VOICE_PROSODY = {
    "CURIOUS":  {"rate": "+3%",  "pitch": "+2Hz"},
    "HAPPY":    {"rate": "+8%",  "pitch": "+4Hz"},
    "EXCITED":  {"rate": "+12%", "pitch": "+6Hz"},
    "SASSY":    {"rate": "+4%",  "pitch": "+3Hz"},
    "ALERT":    {"rate": "+10%", "pitch": "+2Hz"},
    "SAD":      {"rate": "-8%",  "pitch": "-4Hz"},
    "SLEEPY":   {"rate": "-12%", "pitch": "-5Hz"},
    "THINKING": {"rate": "-4%",  "pitch": "-2Hz"},
}

pygame.init()
pygame.mixer.init()

WIDTH, HEIGHT = 560, 430
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("VEXA v3.0 // Neural Visor & Emotion Core")
clock = pygame.time.Clock()

BG_COLOR = (8, 12, 22)
GRID_COLOR = (16, 26, 44)
PANEL_BG = (14, 20, 34)
FRAME_COLOR = (28, 42, 68)
TEXT_DIM = (125, 145, 175)
TEXT_BRIGHT = (238, 246, 255)

MOOD_THEMES = {
    "CURIOUS":  (0, 240, 255),    # Electric Cyan
    "HAPPY":    (0, 255, 165),    # Neon Mint
    "EXCITED":  (255, 225, 50),   # Solar Gold
    "SASSY":    (255, 70, 210),   # Cyber Magenta
    "ALERT":    (255, 45, 80),    # Crimson Threat
    "SAD":      (80, 150, 255),   # Deep Cobalt
    "SLEEPY":   (165, 115, 255),  # Dream Violet
    "THINKING": (255, 175, 45),   # Neural Amber
}

font_hud = pygame.font.SysFont("consolas", 12, bold=True)
font_status = pygame.font.SysFont("consolas", 13, bold=True)
font_subtitle = pygame.font.SysFont("consolas", 13, bold=False)
font_input = pygame.font.SysFont("consolas", 15, bold=False)
font_zzz = pygame.font.SysFont("consolas", 16, bold=True)


def sanitize_for_speech(text):
    cleaned = re.sub(r"[*_`#>-]+", " ", text)
    cleaned = re.sub(r"[^\x20-\x7E]+", " ", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned


class Particle:
    def __init__(self, x, y, vx, vy, color, kind="spark", life=1.4):
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.color = color
        self.kind = kind
        self.life = life
        self.max_life = life

    def update(self, dt):
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.life -= dt

    def draw(self, surface):
        if self.life <= 0:
            return
        alpha = max(0, min(255, int(255 * (self.life / self.max_life))))
        if self.kind == "zzz":
            txt = font_zzz.render("z", True, self.color)
            txt.set_alpha(alpha)
            surface.blit(txt, (int(self.x), int(self.y)))
        elif self.kind == "heart":
            surf = pygame.Surface((14, 14), pygame.SRCALPHA)
            c = (*self.color, alpha)
            pygame.draw.circle(surf, c, (4, 5), 4)
            pygame.draw.circle(surf, c, (10, 5), 4)
            pygame.draw.polygon(surf, c, [(0, 6), (14, 6), (7, 13)])
            surface.blit(surf, (int(self.x), int(self.y)))
        else:
            surf = pygame.Surface((8, 8), pygame.SRCALPHA)
            pygame.draw.circle(surf, (*self.color, alpha), (4, 4), 3)
            surface.blit(surf, (int(self.x), int(self.y)))


class EmotionEngine:
    def __init__(self):
        self.mood = "CURIOUS"
        self.energy = 100.0
        self.affection = 70.0
        self.last_interaction = time.time()
        self.mood_override_until = 0.0
        self.status_line = "NEURAL VISOR ONLINE // READY"
        self.subtitle = "Systems nominal, Wali. What are we building today?"
        self.is_thinking = False
        self.is_speaking = False
        self.cycle_idx = 0

    def trigger_mood(self, mood, duration, status_text):
        self.mood = mood if mood in MOOD_THEMES else "CURIOUS"
        self.mood_override_until = time.time() + duration
        self.status_line = status_text
        self.last_interaction = time.time()

    def pet(self):
        self.affection = min(100.0, self.affection + 8.0)
        self.energy = min(100.0, self.energy + 5.0)
        self.trigger_mood("HAPPY", 3.0, "AFFECTION +8 // NEURAL CORE WARM")
        self.subtitle = "*happy cyber-purr* Neural sync boosted!"

    def cycle_mood_demo(self):
        self.cycle_idx = (self.cycle_idx + 1) % len(MOOD_LIST)
        m = MOOD_LIST[self.cycle_idx]
        self.trigger_mood(m, 5.0, f"EMOTION PREVIEW -> [{m}]")

    def update(self, dt):
        now = time.time()
        self.energy = max(10.0, self.energy - dt * 0.35)

        if self.is_thinking:
            self.mood = "THINKING"
            self.status_line = "SYNTHESIZING NEURAL RESPONSE..."
            return
        if self.is_speaking:
            self.status_line = f"VOICE STREAM ACTIVE // [{self.mood}]"
            return

        if now < self.mood_override_until:
            return

        if now - self.last_interaction > 35.0 or self.energy < 25.0:
            self.mood = "SLEEPY"
            self.status_line = "LOW-POWER STANDBY // TYPE OR CLICK TO WAKE"
        else:
            self.mood = "CURIOUS"
            self.status_line = "ONLINE // TYPE BELOW OR SAY 'VEXA'"


class VexaVisor:
    def __init__(self):
        self.blink_timer = 0.0
        self.next_blink = random.uniform(2.0, 4.2)
        self.blink_progress = 0.0
        self.is_blinking = False
        self.look_x = 0.0
        self.look_y = 0.0
        self.pulse = 0.0
        self.scan_y = 0.0
        self.particles = []
        self.particle_timer = 0.0

    def spawn_mood_particles(self, dt, mood, color):
        self.particle_timer += dt
        if mood == "SLEEPY" and self.particle_timer > 0.75:
            self.particle_timer = 0.0
            self.particles.append(Particle(WIDTH * 0.73, 95, 14, -26, color, "zzz", 1.8))
        elif mood in ("HAPPY", "EXCITED") and self.particle_timer > 0.35:
            self.particle_timer = 0.0
            px = random.randint(110, WIDTH - 110)
            kind = "heart" if mood == "HAPPY" else "spark"
            self.particles.append(Particle(px, 185, random.uniform(-15, 15), -38, color, kind, 1.3))
        elif mood == "ALERT" and self.particle_timer > 0.25:
            self.particle_timer = 0.0
            px = random.choice([45, WIDTH - 45])
            self.particles.append(Particle(px, random.randint(60, 210), 0, -25, color, "spark", 0.9))

    def update(self, dt, mouse_pos, engine):
        self.pulse += dt * 5.0
        self.scan_y = (self.scan_y + dt * 55) % 190

        target_x = ((mouse_pos[0] - WIDTH / 2) / (WIDTH / 2)) * 24
        target_y = ((mouse_pos[1] - HEIGHT / 2) / (HEIGHT / 2)) * 13
        if engine.mood == "SLEEPY":
            target_x *= 0.15
            target_y = 9.0
        elif engine.mood == "SAD":
            target_y = 11.0

        self.look_x += (target_x - self.look_x) * 8 * dt
        self.look_y += (target_y - self.look_y) * 8 * dt

        self.blink_timer += dt
        if not self.is_blinking and self.blink_timer >= self.next_blink:
            self.is_blinking = True
            self.blink_timer = 0.0
            self.next_blink = random.uniform(2.2, 4.8)

        if self.is_blinking:
            self.blink_progress += dt * 10.0
            if self.blink_progress >= 2.0:
                self.blink_progress = 0.0
                self.is_blinking = False

        color = MOOD_THEMES.get(engine.mood, (0, 240, 255))
        self.spawn_mood_particles(dt, engine.mood, color)
        for p in self.particles:
            p.update(dt)
        self.particles = [p for p in self.particles if p.life > 0]

    def draw_cyber_grid(self, surface, color):
        visor_rect = pygame.Rect(22, 42, WIDTH - 44, 195)
        pygame.draw.rect(surface, PANEL_BG, visor_rect, border_radius=16)

        for gx in range(visor_rect.left + 20, visor_rect.right, 28):
            pygame.draw.line(surface, GRID_COLOR, (gx, visor_rect.top + 4), (gx, visor_rect.bottom - 4), 1)
        for gy in range(visor_rect.top + 20, visor_rect.bottom, 28):
            pygame.draw.line(surface, GRID_COLOR, (visor_rect.left + 4, gy), (visor_rect.right - 4, gy), 1)

        sy = int(visor_rect.top + 4 + self.scan_y)
        scan_surf = pygame.Surface((visor_rect.width - 8, 2), pygame.SRCALPHA)
        scan_surf.fill((*color, 38))
        surface.blit(scan_surf, (visor_rect.left + 4, sy))

        b_len = 16
        l, t, r, b = visor_rect.left, visor_rect.top, visor_rect.right, visor_rect.bottom
        corners = [
            [(l, t + b_len), (l, t), (l + b_len, t)],
            [(r - b_len, t), (r, t), (r, t + b_len)],
            [(l, b - b_len), (l, b), (l + b_len, b)],
            [(r - b_len, b), (r, b), (r, b - b_len)],
        ]
        for pts in corners:
            pygame.draw.lines(surface, color, False, pts, 2)

    def draw_eye(self, surface, cx, cy, mood, color, is_left):
        eye_w, eye_h = 88, 92
        blink_factor = max(0.08, abs(1.0 - self.blink_progress)) if self.is_blinking else 1.0

        if mood == "SLEEPY":
            blink_factor = min(blink_factor, 0.28)
        elif mood == "SASSY" and not is_left:
            blink_factor = min(blink_factor, 0.48)
        elif mood == "EXCITED":
            eye_w, eye_h = 94, 98

        cur_h = int(eye_h * blink_factor)
        rect = pygame.Rect(cx - eye_w // 2, cy - cur_h // 2, eye_w, cur_h)

        glow = pygame.Surface((eye_w + 34, cur_h + 34), pygame.SRCALPHA)
        alpha = int(42 + 18 * math.sin(self.pulse))
        pygame.draw.rect(glow, (*color, alpha), (17, 17, eye_w, cur_h), border_radius=28)
        surface.blit(glow, (rect.x - 17, rect.y - 17))

        if mood == "HAPPY" and not self.is_blinking:
            arc_rect = pygame.Rect(cx - 44, cy - 18, 88, 66)
            pygame.draw.arc(surface, color, arc_rect, 0.18, math.pi - 0.18, 11)
            blush = pygame.Surface((34, 14), pygame.SRCALPHA)
            pygame.draw.ellipse(blush, (255, 95, 165, 110), (0, 0, 34, 14))
            surface.blit(blush, (cx - 17, cy + 28))
            return

        pygame.draw.rect(surface, color, rect, border_radius=25)

        if cur_h > 34:
            if mood == "THINKING":
                pygame.draw.circle(surface, BG_COLOR, (cx, cy), 26)
                for k in range(6):
                    ang = self.pulse * 1.4 + k * (math.pi / 3)
                    dx = int(cx + math.cos(ang) * 15)
                    dy = int(cy + math.sin(ang) * 15)
                    pygame.draw.circle(surface, color, (dx, dy), 4)
            elif mood == "EXCITED":
                pygame.draw.circle(surface, BG_COLOR, (cx, cy), 24)
                pts = []
                for k in range(8):
                    r_len = 18 if k % 2 == 0 else 7
                    ang = self.pulse * 0.8 + k * (math.pi / 4)
                    pts.append((cx + math.cos(ang) * r_len, cy + math.sin(ang) * r_len))
                pygame.draw.polygon(surface, color, pts)
            else:
                pupil_rect = pygame.Rect(cx - 18, cy - 16, 36, 32)
                pygame.draw.rect(surface, BG_COLOR, pupil_rect, border_radius=11)
                pygame.draw.circle(surface, (255, 255, 255), (cx - 7, cy - 7), 4)
                pygame.draw.circle(surface, (255, 255, 255), (cx + 7, cy + 6), 2)

        if mood == "ALERT":
            pts = [(cx - 50, cy - 54), (cx + 50, cy - 18), (cx + 50, cy - 54)] if is_left else [
                  (cx - 50, cy - 18), (cx + 50, cy - 54), (cx - 50, cy - 54)]
            pygame.draw.polygon(surface, PANEL_BG, pts)
        elif mood == "SAD":
            pts = [(cx - 50, cy - 16), (cx + 50, cy - 52), (cx - 50, cy - 52)] if is_left else [
                  (cx - 50, cy - 52), (cx + 50, cy - 16), (cx + 50, cy - 52)]
            pygame.draw.polygon(surface, PANEL_BG, pts)
        elif mood == "SASSY" and is_left:
            pygame.draw.line(surface, color, (cx - 38, cy - 56), (cx + 36, cy - 46), 4)

    def draw_voice_wave(self, surface, color, is_speaking):
        center_x = WIDTH // 2
        base_y = 212
        num_bars = 19
        spacing = 11
        start_x = center_x - ((num_bars - 1) * spacing) // 2

        for i in range(num_bars):
            dist_center = abs(i - num_bars // 2)
            envelope = max(0.2, 1.0 - (dist_center / (num_bars / 1.7)))
            if is_speaking:
                wave = abs(math.sin(self.pulse * 2.8 + i * 0.7))
                bar_h = int(5 + 24 * wave * envelope)
            else:
                idle_wave = abs(math.sin(self.pulse * 0.8 + i * 0.4))
                bar_h = int(3 + 3 * idle_wave)
            bx = start_x + i * spacing
            pygame.draw.rect(surface, color, (bx - 2, base_y - bar_h // 2, 5, bar_h), border_radius=2)

    def draw(self, surface, engine):
        color = MOOD_THEMES.get(engine.mood, (0, 240, 255))
        self.draw_cyber_grid(surface, color)

        left_x = int(WIDTH * 0.34 + self.look_x)
        right_x = int(WIDTH * 0.66 + self.look_x)
        eye_y = int(126 + self.look_y)

        self.draw_eye(surface, left_x, eye_y, engine.mood, color, True)
        self.draw_eye(surface, right_x, eye_y, engine.mood, color, False)
        self.draw_voice_wave(surface, color, engine.is_speaking)

        for p in self.particles:
            p.draw(surface)


async def generate_tts(text, filename, mood="CURIOUS"):
    prosody = MOOD_VOICE_PROSODY.get(mood, {"rate": "+0%", "pitch": "+0Hz"})
    communicate = edge_tts.Communicate(
        text,
        VOICE_NAME,
        rate=prosody["rate"],
        pitch=prosody["pitch"],
    )
    await communicate.save(filename)


def speak_text(text, engine, mood="CURIOUS"):
    spoken_text = sanitize_for_speech(text)
    if not spoken_text:
        return
    try:
        if pygame.mixer.music.get_busy():
            pygame.mixer.music.stop()
        pygame.mixer.music.unload()
        if os.path.exists(VOICE_FILE):
            os.remove(VOICE_FILE)

        asyncio.run(generate_tts(spoken_text, VOICE_FILE, mood=mood))
        pygame.mixer.music.load(VOICE_FILE)
        engine.is_speaking = True
        pygame.mixer.music.play()

        while pygame.mixer.music.get_busy():
            time.sleep(0.05)
    except Exception:
        pass
    finally:
        engine.is_speaking = False
        engine.last_interaction = time.time()


def process_user_message(user_msg, engine, chat_session):
    engine.is_thinking = True
    engine.last_interaction = time.time()
    try:
        response = chat_session.send_message(user_msg)
        raw_reply = (response.text or "").strip()

        mood_match = re.match(
            r"^\[(CURIOUS|HAPPY|EXCITED|SASSY|ALERT|SAD|SLEEPY|THINKING)\]\s*(.*)",
            raw_reply,
            re.DOTALL | re.IGNORECASE,
        )
        if mood_match:
            detected_mood = mood_match.group(1).upper()
            clean_reply = mood_match.group(2).strip()
        else:
            detected_mood = "CURIOUS"
            clean_reply = raw_reply

        engine.is_thinking = False
        engine.subtitle = clean_reply
        engine.trigger_mood(detected_mood, 7.0, f"EMOTION SHIFT -> [{detected_mood}]")
        speak_text(clean_reply, engine, mood=detected_mood)
    except Exception:
        engine.is_thinking = False
        engine.subtitle = "Connection glitch—check internet or API key in .env."
        engine.trigger_mood("ALERT", 3.5, "NEURAL LINK ERROR")


def wrap_text(text, max_chars=64):
    words = text.split()
    lines, cur = [], ""
    for w in words:
        if len(cur) + len(w) + 1 <= max_chars:
            cur = f"{cur} {w}".strip()
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines[:2]


def draw_interface(surface, engine, user_text, cursor_visible):
    color = MOOD_THEMES.get(engine.mood, (0, 240, 255))
    pygame.draw.rect(surface, FRAME_COLOR, (8, 8, WIDTH - 16, HEIGHT - 16), width=2, border_radius=18)

    top_text = font_hud.render(
        f"VEXA v3.0 // MOOD: [{engine.mood}]   ENERGY: {int(engine.energy)}%   BOND: {int(engine.affection)}%",
        True, color
    )
    surface.blit(top_text, (24, 18))

    sub_rect = pygame.Rect(22, 246, WIDTH - 44, 52)
    pygame.draw.rect(surface, PANEL_BG, sub_rect, border_radius=10)
    pygame.draw.rect(surface, FRAME_COLOR, sub_rect, width=1, border_radius=10)

    lines = wrap_text(f"VEXA > {engine.subtitle}", 66)
    for idx, line in enumerate(lines):
        sub_surf = font_subtitle.render(line, True, TEXT_BRIGHT if idx == 0 else TEXT_DIM)
        surface.blit(sub_surf, (sub_rect.x + 12, sub_rect.y + 8 + idx * 19))

    status_surf = font_status.render(f"> {engine.status_line}", True, color)
    surface.blit(status_surf, (24, 307))

    input_rect = pygame.Rect(22, 330, WIDTH - 44, 42)
    pygame.draw.rect(surface, PANEL_BG, input_rect, border_radius=11)
    pygame.draw.rect(surface, color, input_rect, width=1, border_radius=11)

    if user_text:
        display_str = user_text[-52:] + ("|" if cursor_visible else "")
        txt_surf = font_input.render(display_str, True, TEXT_BRIGHT)
    else:
        placeholder = "Talk to VEXA or say 'Vexa...'..." + (" |" if cursor_visible else "")
        txt_surf = font_input.render(placeholder, True, TEXT_DIM)
    surface.blit(txt_surf, (input_rect.x + 14, input_rect.y + 11))

    hint_surf = font_hud.render("[ENTER] Send   [CLICK EYES] Pet   [F1] Cycle All 8 Emotions", True, TEXT_DIM)
    surface.blit(hint_surf, (24, 384))


def handle_voice_command(cmd, engine, chat_session):
    if cmd and not engine.is_thinking:
        threading.Thread(
            target=process_user_message,
            args=(cmd, engine, chat_session),
            daemon=True,
        ).start()


def main():
    engine = EmotionEngine()
    visor = VexaVisor()

    chat_session = client.chats.create(
        model="gemini-3.5-flash-lite",
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
            temperature=0.75,
        ),
    )

    user_text = ""
    cursor_timer = 0.0
    cursor_visible = True
    running = True

    voice_listener = VexaVoiceListener(
        on_command_callback=lambda cmd: handle_voice_command(cmd, engine, chat_session)
    )
    voice_listener.start()

    try:
        while running:
            dt = clock.tick(60) / 1000.0
            cursor_timer += dt
            if cursor_timer >= 0.5:
                cursor_timer = 0.0
                cursor_visible = not cursor_visible

            mouse_pos = pygame.mouse.get_pos()

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.MOUSEBUTTONDOWN:
                    if event.pos[1] < 235:
                        engine.pet()
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_F1:
                        engine.cycle_mood_demo()
                    elif event.key == pygame.K_RETURN:
                        msg = user_text.strip()
                        if msg and not engine.is_thinking:
                            user_text = ""
                            threading.Thread(
                                target=process_user_message,
                                args=(msg, engine, chat_session),
                                daemon=True
                            ).start()
                    elif event.key == pygame.K_BACKSPACE:
                        user_text = user_text[:-1]
                    else:
                        if event.unicode and event.unicode.isprintable():
                            user_text += event.unicode

            engine.update(dt)
            visor.update(dt, mouse_pos, engine)

            screen.fill(BG_COLOR)
            visor.draw(screen, engine)
            draw_interface(screen, engine, user_text, cursor_visible)
            pygame.display.flip()
    finally:
        voice_listener.stop()
        pygame.quit()


if __name__ == "__main__":
    main()