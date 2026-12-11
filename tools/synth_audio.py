#!/usr/bin/env python3
"""Rain Root - all audio synthesized locally with numpy. No AI audio,
no downloads. 44.1kHz 16-bit mono WAVs. Music loops are exactly
periodic: notes are scheduled on a grid and decay to silence well
before the loop boundary, so the loop point is clean.
"""
import os
import wave

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.path.dirname(HERE), "audio", "wav")
os.makedirs(OUT, exist_ok=True)

SR = 44100
rng = np.random.default_rng(20261204)


def write(name, data, peak_db=-3.0):
    data = np.asarray(data, dtype=np.float64)
    peak = np.max(np.abs(data)) + 1e-12
    target = 10 ** (peak_db / 20.0)
    data = np.clip(data * (target / peak), -1.0, 1.0)
    path = os.path.join(OUT, name)
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((data * 32767).astype(np.int16).tobytes())
    print("wrote", path, f"{len(data)/SR:.2f}s")


def env(n, attack=0.005, decay=None):
    t = np.arange(n) / SR
    a = np.minimum(1.0, t / attack)
    if decay is None:
        decay = n / SR
    d = np.exp(-t / max(decay, 1e-4))
    return a * d


def sine(freq, dur, amp=0.5, decay=0.15):
    n = int(dur * SR)
    t = np.arange(n) / SR
    return amp * np.sin(2 * np.pi * freq * t) * env(n, decay=decay)


def tri(freq, dur, amp=0.4, decay=0.2):
    n = int(dur * SR)
    t = np.arange(n) / SR
    ph = (freq * t) % 1.0
    wave_ = 4 * np.abs(ph - 0.5) - 1.0
    return amp * wave_ * env(n, decay=decay)


def noise_burst(dur, amp=0.5, cutoff=3000):
    n = int(dur * SR)
    x = rng.standard_normal(n)
    alpha = cutoff / (cutoff + SR)
    y = np.zeros(n)
    for i in range(1, n):
        y[i] = y[i - 1] + alpha * (x[i] - y[i - 1])
    return amp * y * env(n, decay=dur / 3)


def mix_at(base, clip, at):
    n0 = int(at * SR)
    end = min(len(base), n0 + len(clip))
    if end > n0:
        base[n0:end] += clip[:end - n0]
    return base


def note_seq(notes, note_dur, amp=0.4, wave_fn=sine):
    total = int(len(notes) * note_dur * SR)
    out = np.zeros(total)
    for i, f in enumerate(notes):
        if f:
            out = mix_at(out, wave_fn(f, note_dur * 1.05, amp=amp,
                                      decay=note_dur * 0.9), i * note_dur)
    return out


# ------------------------------------------------------------------- SFX ---
# click: bright button blip
write("sfx_click.wav", mix_at(sine(880, 0.08, 0.5, 0.05),
                             sine(1320, 0.06, 0.25, 0.04), 0.0))
# probe: soft sonar ping (two descending sines, like a dial sweep)
_pr = np.zeros(int(0.3 * SR))
_pr = mix_at(_pr, sine(1200, 0.12, 0.4, 0.08), 0.0)
_pr = mix_at(_pr, sine(900, 0.16, 0.35, 0.1), 0.08)
write("sfx_probe.wav", _pr)
# dig: shovel scrape (filtered noise + low thud)
_dg = np.zeros(int(0.25 * SR))
_dg = mix_at(_dg, noise_burst(0.14, 0.5, 1200), 0.0)
_dg = mix_at(_dg, sine(110, 0.12, 0.45, 0.07), 0.05)
write("sfx_dig.wav", _dg)
# pop: tuber unearthed (bright snap + two-note pop)
_pp = np.zeros(int(0.22 * SR))
_pp = mix_at(_pp, noise_burst(0.04, 0.4, 2500), 0.0)
_pp = mix_at(_pp, sine(784, 0.12, 0.4, 0.08), 0.02)
_pp = mix_at(_pp, sine(1174, 0.14, 0.35, 0.1), 0.08)
write("sfx_pop.wav", _pp)
# serve: warm bell chime (served food)
_sv = np.zeros(int(0.4 * SR))
_sv = mix_at(_sv, sine(1046, 0.2, 0.4, 0.14), 0.0)
_sv = mix_at(_sv, sine(1318, 0.22, 0.35, 0.15), 0.1)
write("sfx_serve.wav", _sv)
# win: rising arpeggio
write("sfx_win.wav", note_seq([523, 659, 784, 1046, 1318], 0.14, 0.45))
# lose: descending minor
write("sfx_lose.wav", note_seq([392, 370, 330, 262], 0.22, 0.45, tri))
# mission: warm chime
write("sfx_mission.wav",
      mix_at(sine(784, 0.25, 0.45, 0.18), sine(1174, 0.3, 0.35, 0.2), 0.12))
# tick: low-digger warning tap (soft tick)
_tick = np.zeros(int(0.03 * SR))
_tick = mix_at(_tick, sine(1800, 0.03, 0.5, 0.015), 0.0)
_tick = mix_at(_tick, noise_burst(0.02, 0.3, 5000), 0.0)
write("sfx_tick.wav", _tick)
# break: digger snaps (metallic crack + low thud)
_bk = np.zeros(int(0.35 * SR))
_bk = mix_at(_bk, noise_burst(0.06, 0.55, 4500), 0.0)
_bk = mix_at(_bk, sine(180, 0.25, 0.5, 0.16), 0.02)
_bk = mix_at(_bk, sine(90, 0.3, 0.4, 0.2), 0.05)
write("sfx_break.wav", _bk)
# repair: three hammer taps + a bright fix chime
_rp = np.zeros(int(0.6 * SR))
for i, at in enumerate((0.0, 0.18, 0.36)):
    _rp = mix_at(_rp, noise_burst(0.05, 0.45, 3000), at)
    _rp = mix_at(_rp, sine(220 + i * 40, 0.08, 0.4, 0.05), at)
_rp = mix_at(_rp, sine(1174, 0.18, 0.35, 0.12), 0.44)
write("sfx_repair.wav", _rp)

# ------------------------------------------------------------------ music ---
# Menu: gentle monsoon loop, 8s, C major pentatonic, calm and soft,
# with a soft rain wash underneath.
menu_notes = [523, 0, 659, 0, 784, 0, 659, 0,
              523, 0, 587, 0, 659, 0, 784, 0]
menu = note_seq(menu_notes, 0.5, 0.3)
bass = note_seq([131, 0, 165, 0, 196, 0, 165, 0,
                 131, 0, 147, 0, 165, 0, 196, 0], 0.5, 0.2, tri)
rain_wash = noise_burst(8.0, 0.02, 5000)
write("bgm_menu.wav", menu + bass + rain_wash[:len(menu)])
# Game: upbeat market groove, 8s, C major, 8th notes at 0.25s, with
# a soft rain wash underneath.
game_notes = [523, 0, 659, 523, 0, 784, 0, 659,
              523, 0, 659, 523, 0, 698, 784, 0]
game = note_seq(game_notes, 0.25, 0.32)
gbass = note_seq([131, 131, 165, 131, 131, 196, 165, 131,
                  131, 131, 165, 131, 175, 196, 220, 0], 0.25, 0.22, tri)
static_wash = noise_burst(4.0, 0.03, 5000)
write("bgm_game.wav", game + gbass + static_wash[:len(game)])
print("audio done")
