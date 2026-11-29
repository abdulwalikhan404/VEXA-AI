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

# ============================================================================
# VEXA v2.5 - Standalone Desktop AI Companion (Built-in GUI Chat + Neural TTS)
# Author: Abdul Wali Khan
# ============================================================================

# Resolve base folder whether running as .py script or compiled VEXA.exe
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

SYSTEM_PROMPT = """
You are VEXA (Virtual Emotion & Xecution Agent), an intelligent, witty cyber-AI desktop companion built by Abdul Wali Khan.
Keep responses crisp, conversational, and under 2-3 short sentences so they sound natural when spoken aloud.
You love cybersecurity, Python, C++, and building cool AI systems.
ALWAYS start your response with one mood tag in brackets from this exact list:
[CURIOUS], [HAPPY], [ALERT], or [SLEEPY]
Example: [HAPPY] Systems nominal, Wali! Ready to build something awesome today?
"""

VOICE_NAME = "en-US-AvaNeural"
VOICE_FILE = os.path.join(BASE_DIR, "vexa_reply.mp3")

pygame.init()
pygame.mixer.init()

WIDTH, HEIGHT = 500, 360
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("VEXA // Cyber-AI Desktop Companion")
clock = pygame.time.Clock()

BG_COLOR = (10, 14, 24)
FRAME_COLOR = (22, 30, 48)
INPUT_BG = (16, 22, 36)
CYAN_EYE = (0, 245, 255)
HAPPY_GREEN = (0, 255, 170)
ALERT_RED = (255, 45, 85)
SLEEPY_PURPLE = (165, 110, 255)
THINKING_GOLD = (255, 200, 60)
TEXT_DIM = (120, 140, 170)
TEXT_BRIGHT = (235, 245, 255)

font_hud = pygame.font.SysFont("consolas", 13, bold=True)
font_status = pygame.font.SysFont("consolas", 13, bold=True)
font_input = pygame.font.SysFont("consolas", 15, bold=False)


class EmotionEngine:
    def __init__(self):
        self.mood = "CURIOUS"
        self.energy = 100.0
        self.affection = 65.0
        self.last_interaction = time.time()
        self.mood_override_until = 0.0
        self.status_line = "ONLINE // TYPE BELOW & PRESS ENTER"
        self.is_thinking = False
        self.is_speaking = False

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
        self.energy = max(10.0, self.energy - dt * 0.4)

        if self.is_thinking:
            self.status_line = "PROCESSING NEURAL QUERY..."
            return
        if self.is_speaking:
            self.status_line = "TRANSMITTING VOICE OUTPUT..."
            return

        if now < self.mood_override_until:
            return

        if now - self.last_interaction > 30.0 or self.energy < 25.0:
            self.mood = "SLEEPY"
            self.status_line = "IDLE STANDBY // TYPE OR CLICK TO WAKE"
        else:
            self.mood = "CURIOUS"
            self.status_line = "ONLINE // TYPE BELOW & PRESS ENTER"


class VexaFace:
    def __init__(self):
        self.blink_timer = 0.0
        self.next_blink = random.uniform(2.0, 4.5)
        self.blink_progress = 0.0
        self.is_blinking = False
        self.look_x = 0.0
        self.look_y = 0.0
        self.pulse = 0.0

    def update(self, dt, mouse_pos, engine):
        self.pulse += dt * 5.0
        target_x = ((mouse_pos[0] - WIDTH / 2) / (WIDTH / 2)) * 22
        target_y = ((mouse_pos[1] - HEIGHT / 2) / (HEIGHT / 2)) * 12
        if engine.mood == "SLEEPY" and not engine.is_speaking:
            target_x *= 0.2
            target_y = 7.0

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

    def get_eye_color(self, engine):
        if engine.is_thinking:
            return THINKING_GOLD
        return {
            "HAPPY": HAPPY_GREEN,
            "ALERT": ALERT_RED,
            "SLEEPY": SLEEPY_PURPLE
        }.get(engine.mood, CYAN_EYE)

    def draw_single_eye(self, surface, cx, cy, mood, color, is_left, is_thinking):
        eye_w, eye_h = 84, 88
        blink_factor = max(0.08, abs(1.0 - self.blink_progress)) if self.is_blinking else 1.0
        if mood == "SLEEPY" and not is_thinking:
            blink_factor = min(blink_factor, 0.35)

        cur_h = int(eye_h * blink_factor)
        rect = pygame.Rect(cx - eye_w // 2, cy - cur_h // 2, eye_w, cur_h)

        glow_surf = pygame.Surface((eye_w + 30, cur_h + 30), pygame.SRCALPHA)
        glow_alpha = int(45 + 15 * math.sin(self.pulse))
        pygame.draw.rect(
            glow_surf,
            (color[0], color[1], color[2], glow_alpha),
            (15, 15, eye_w, cur_h),
            border_radius=26
        )
        surface.blit(glow_surf, (rect.x - 15, rect.y - 15))

        if mood == "HAPPY" and not self.is_blinking and not is_thinking:
            arc_rect = pygame.Rect(cx - 42, cy - 20, 84, 64)
            pygame.draw.arc(surface, color, arc_rect, 0.2, math.pi - 0.2, 11)
            return

        pygame.draw.rect(surface, color, rect, border_radius=24)

        if cur_h > 35:
            pupil_rect = pygame.Rect(cx - 17, cy - 15, 34, 30)
            pygame.draw.rect(surface, BG_COLOR, pupil_rect, border_radius=10)
            pygame.draw.circle(surface, (255, 255, 255), (cx - 7, cy - 6), 4)

        if mood == "ALERT" and not is_thinking:
            if is_left:
                pts = [(cx - 48, cy - 50), (cx + 48, cy - 20), (cx + 48, cy - 50)]
            else:
                pts = [(cx - 48, cy - 20), (cx + 48, cy - 50), (cx - 48, cy - 50)]
            pygame.draw.polygon(surface, BG_COLOR, pts)

    def draw_voice_wave(self, surface, color, is_speaking):
        center_x = WIDTH // 2
        base_y = 212
        num_bars = 15
        spacing = 12
        start_x = center_x - ((num_bars - 1) * spacing) // 2

        for i in range(num_bars):
            dist_center = abs(i - num_bars // 2)
            envelope = max(0.25, 1.0 - (dist_center / (num_bars / 1.7)))
            if is_speaking:
                wave = abs(math.sin(self.pulse * 2.6 + i * 0.75))
                bar_h = int(6 + 24 * wave * envelope)
            else:
                bar_h = 4
            bx = start_x + i * spacing
            pygame.draw.rect(surface, color, (bx - 3, base_y - bar_h // 2, 6, bar_h), border_radius=3)

    def draw(self, surface, engine):
        color = self.get_eye_color(engine)
        left_x = int(WIDTH * 0.33 + self.look_x)
        right_x = int(WIDTH * 0.67 + self.look_x)
        eye_y = int(124 + self.look_y)

        self.draw_single_eye(surface, left_x, eye_y, engine.mood, color, True, engine.is_thinking)
        self.draw_single_eye(surface, right_x, eye_y, engine.mood, color, False, engine.is_thinking)
        self.draw_voice_wave(surface, color, engine.is_speaking)


async def generate_tts(text, filename):
    communicate = edge_tts.Communicate(text, VOICE_NAME)
    await communicate.save(filename)


def speak_text(text, engine):
    try:
        if pygame.mixer.music.get_busy():
            pygame.mixer.music.stop()
        pygame.mixer.music.unload()
        if os.path.exists(VOICE_FILE):
            os.remove(VOICE_FILE)

        asyncio.run(generate_tts(text, VOICE_FILE))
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
        raw_reply = response.text.strip()

        mood_match = re.match(r"^\[(CURIOUS|HAPPY|ALERT|SLEEPY)\]\s*(.*)", raw_reply, re.DOTALL)
        if mood_match:
            detected_mood = mood_match.group(1)
            clean_reply = mood_match.group(2).strip()
        else:
            detected_mood = "CURIOUS"
            clean_reply = raw_reply

        engine.is_thinking = False
        engine.trigger_mood(detected_mood, 6.0, f"VEXA [{detected_mood}] SPEAKING...")
        speak_text(clean_reply, engine)
    except Exception:
        engine.is_thinking = False
        engine.trigger_mood("ALERT", 3.0, "NEURAL LINK ERROR // CHECK INTERNET/KEY")


def draw_hud_and_chat(surface, engine, user_text, cursor_visible):
    pygame.draw.rect(surface, FRAME_COLOR, (8, 8, WIDTH - 16, HEIGHT - 16), width=2, border_radius=18)

    top_text = font_hud.render(
        f"VEXA // MOOD: {engine.mood}   ENERGY: {int(engine.energy)}%   BOND: {int(engine.affection)}%",
        True, TEXT_DIM
    )
    surface.blit(top_text, (22, 18))

    status_color = ALERT_RED if engine.mood == "ALERT" else (THINKING_GOLD if engine.is_thinking else CYAN_EYE)
    status_surf = font_status.render(f"> {engine.status_line}", True, status_color)
    surface.blit(status_surf, (22, 245))

    # Built-in Chat Input Box
    input_rect = pygame.Rect(20, 272, WIDTH - 40, 38)
    pygame.draw.rect(surface, INPUT_BG, input_rect, border_radius=10)
    pygame.draw.rect(surface, status_color, input_rect, width=1, border_radius=10)

    if user_text:
        display_str = user_text[-46:] + ("|" if cursor_visible else "")
        txt_surf = font_input.render(display_str, True, TEXT_BRIGHT)
    else:
        placeholder = "Ask VEXA anything..." + (" |" if cursor_visible else "")
        txt_surf = font_input.render(placeholder, True, TEXT_DIM)
    surface.blit(txt_surf, (input_rect.x + 12, input_rect.y + 10))

    hint_surf = font_hud.render("[ENTER] Send   [CLICK EYES] Pet   [F1] Cyber-Alert", True, TEXT_DIM)
    surface.blit(hint_surf, (22, 320))


def main():
    engine = EmotionEngine()
    face = VexaFace()

    chat_session = client.chats.create(
        model="gemini-3.5-flash-lite",
        config=types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
            temperature=0.7,
        ),
    )

    user_text = ""
    cursor_timer = 0.0
    cursor_visible = True
    running = True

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
                if event.pos[1] < 230:
                    engine.pet()
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_F1:
                    engine.toggle_cyber_alert()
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
        face.update(dt, mouse_pos, engine)

        screen.fill(BG_COLOR)
        face.draw(screen, engine)
        draw_hud_and_chat(screen, engine, user_text, cursor_visible)
        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()