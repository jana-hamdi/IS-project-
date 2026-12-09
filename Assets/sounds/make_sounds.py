"""Generates all Bomb Maze sound effects + music (8-bit style). Run: python make_sounds.py"""
import numpy as np, wave, os
SR = 22050
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sounds")
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(7)

def save(name, x, vol=0.8):
    x = np.clip(x / (np.max(np.abs(x)) + 1e-9) * vol, -1, 1)
    with wave.open(os.path.join(OUT, name + ".wav"), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((x * 32767).astype(np.int16).tobytes())

def t(d): return np.linspace(0, d, int(SR * d), endpoint=False)
def square(f, d, duty=0.5):
    ph = (np.cumsum(np.broadcast_to(f, t(d).shape)) / SR) % 1.0
    return np.where(ph < duty, 1.0, -1.0)
def tri(f, d):
    ph = (np.cumsum(np.broadcast_to(f, t(d).shape)) / SR) % 1.0
    return 4 * np.abs(ph - 0.5) - 1
def noise(d): return rng.uniform(-1, 1, int(SR * d))
def env(x, a=0.005, r=0.1, curve=1.0):
    n = len(x); e = np.ones(n)
    ai, ri = int(a * SR), int(r * SR)
    if ai: e[:ai] = np.linspace(0, 1, ai)
    if ri: e[-ri:] = np.linspace(1, 0, ri) ** curve
    return x * e
def lowpass(x, k):
    return np.convolve(x, np.ones(k) / k, mode="same")
def note(m): return 440 * 2 ** ((m - 69) / 12)

# --- Effects ---
d = 0.18; f = np.linspace(500, 180, int(SR*d))
save("bomb_place", env(square(f, d, 0.25), r=0.12))

d = 1.1; n = noise(d); n = lowpass(n, 12) * 3
boom = np.sin(2*np.pi*np.cumsum(np.linspace(90, 30, int(SR*d)))/SR)
x = (n * np.exp(-t(d) * 3.5)) + boom * np.exp(-t(d) * 4) * 1.2
save("explosion", env(x, a=0.002, r=0.2))

d = 0.3; x = lowpass(noise(d), 4) * np.exp(-t(d) * 14)
x += square(np.linspace(220, 90, int(SR*d)), d, 0.5) * np.exp(-t(d) * 12) * 0.5
save("box_break", env(x, r=0.05))

d = 0.35; f = np.linspace(400, 90, int(SR*d))
save("hurt", env(square(f, d, 0.5) * 0.7 + noise(d) * 0.2, r=0.15))

def arp(notes, dur, wave_fn=square, gap=0.0):
    return np.concatenate([env(wave_fn(note(m), dur), a=0.005, r=dur*0.5) for m in notes] )
save("win", np.concatenate([arp([72, 76, 79, 84], 0.12), env(square(note(84), 0.45, 0.25), r=0.4)]))
save("lose", np.concatenate([arp([67, 64, 60], 0.2, tri), env(tri(note(55), 0.6), r=0.55)]))
d = 0.06; save("click", env(square(900, d, 0.25), r=0.04), vol=0.6)

# --- Music (looping chiptune) ---
def music(bpm, melody, bass, bars_wave=square, name="music"):
    beat = 60 / bpm; step = beat / 2
    mel, bs = [], []
    for m in melody:
        mel.append(env(bars_wave(note(m), step, 0.25) * 0.5, a=0.005, r=step*0.4) if m else np.zeros(int(SR*step)))
    for m in bass:
        bs.append(env(tri(note(m), step * 2) * 0.9, a=0.005, r=step*0.6) if m else np.zeros(int(SR*step*2)))
    mel = np.concatenate(mel); bs = np.concatenate(bs)
    L = min(len(mel), len(bs)); return mel[:L] + bs[:L]

# Menu: calm, A minor
menu_mel = [69,0,72,0,76,0,72,0, 74,0,77,0,81,0,77,0, 72,0,76,0,79,0,76,0, 71,0,74,0,77,0,74,0]*2
menu_bass = [45,45,50,50, 43,43,47,47]*2
save("menu_music", music(96, menu_mel, menu_bass), vol=0.5)

# Game: faster, tense
g_mel = [64,67,69,67, 64,67,71,67, 62,65,69,65, 62,65,70,65,
         60,64,67,64, 60,64,69,64, 59,62,66,62, 59,62,67,71]*2
g_bass = [40,40,43,43, 38,38,41,41, 36,36,40,40, 35,35,38,38]*2
save("game_music", music(140, g_mel, g_bass), vol=0.5)
print("done:", sorted(os.listdir(OUT)))
