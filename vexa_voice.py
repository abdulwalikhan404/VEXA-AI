import os
import tempfile
import threading
import time
from collections import deque
import numpy as np
import sounddevice as sd
from scipy.io.wavfile import write
import speech_recognition as sr


class VexaVoiceListener:
    def __init__(self, on_command_callback, sample_rate=16000, silence_threshold=300, require_wake_word=False):
        self.on_command = on_command_callback
        self.sample_rate = sample_rate
        self.silence_threshold = silence_threshold
        self.require_wake_word = require_wake_word
        self.recognizer = sr.Recognizer()
        self.listening = False
        self.paused = False

    def start(self):
        if not self.listening:
            self.listening = True
            thread = threading.Thread(target=self._listen_loop, daemon=True)
            thread.start()

    def stop(self):
        self.listening = False

    def record_phrase(self):
        chunk_samples = int(self.sample_rate * 0.2)  # 0.2s chunks
        pre_roll = deque(maxlen=3)  # Keep 0.6s BEFORE speech triggers
        frames = []
        started = False
        silent_chunks = 0

        with sd.InputStream(samplerate=self.sample_rate, channels=1, dtype="int16") as stream:
            while self.listening:
                if self.paused:
                    time.sleep(0.1)
                    continue

                chunk, _ = stream.read(chunk_samples)
                rms = float(np.sqrt(np.mean(chunk.astype(np.float32) ** 2)))

                if not started:
                    pre_roll.append(chunk.copy())
                    if rms >= self.silence_threshold:
                        started = True
                        frames.extend(pre_roll)
                else:
                    frames.append(chunk.copy())
                    if rms < self.silence_threshold:
                        silent_chunks += 1
                        if silent_chunks >= 4:  # 0.8s pause ends phrase
                            break
                    else:
                        silent_chunks = 0

                    if len(frames) >= 45:  # Max 9 seconds
                        break

        if not frames:
            return None

        recording = np.concatenate(frames, axis=0).astype(np.float32)

        # Normalize volume so close-mic shouting doesn't clip and quiet speech is clear
        peak = np.max(np.abs(recording))
        if peak > 0:
            recording = (recording / peak) * 24000.0
        recording = recording.astype(np.int16)

        temp_path = os.path.join(tempfile.gettempdir(), "vexa_mic_input.wav")
        write(temp_path, self.sample_rate, recording)

        with sr.AudioFile(temp_path) as source:
            audio_data = self.recognizer.record(source)

        try:
            text = self.recognizer.recognize_google(audio_data, language="en-US")
            print(f"[HEARD]: {text}")
            return text.strip()
        except sr.UnknownValueError:
            return None
        except sr.RequestError as e:
            print(f"[Speech API Error]: {e}")
            return None

    def _listen_loop(self):
        print("[VOICE] Ready! Speak normally at arm's length (no need to lean into the mic).")
        while self.listening:
            try:
                text = self.record_phrase()
                if not text:
                    continue

                if self.require_wake_word:
                    lower = text.lower()
                    for wake in ("vexa", "bexa", "hexa", "vixa", "veksa", "exit"):
                        if wake in lower:
                            cmd = lower.split(wake, 1)[1].strip(" ,.!?")
                            if cmd:
                                self.on_command(cmd)
                            break
                else:
                    # Direct mode: sends whatever you say straight to VEXA
                    if len(text.split()) >= 2:
                        self.on_command(text)
            except Exception as e:
                print(f"[Voice Listener Warning]: {e}")