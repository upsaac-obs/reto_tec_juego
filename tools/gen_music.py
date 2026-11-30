#!/usr/bin/env python3
# Creación y desarrollo: Dylan Isaac Mancilla López
"""Genera la música de RutaKids y la convierte a .ogg con ffmpeg.

Ya no se usa para la música de los niveles (ahora son canciones CC0 de
OpenGameArt, ver AudioManager.MUSIC_LEVELS); main() solo genera menu_jingle.ogg.
render_level_loop() queda por si se quiere volver a probar:
- nivel.ogg (ya no está en el juego): rock de juego de carreras, alegre y con ritmo,
  en Do mayor a 132 BPM y 64 compases (unos 116 s, para que no se sienta
  repetitivo). Guitarras y bajo de cuerda pulsada (Karplus-Strong): guitarra
  rítmica con acordes de quinta y un poco de distorsión, guitarra que lleva la
  melodía y bajo con dedo; batería de rock. Secciones A, A', B, puente sin
  bombo y A final. Las colas se "envuelven" al inicio: el bucle no tiene costura.
  Versiones anteriores en el código: render_level_loop_8bits() y
  render_level_loop_calmo().
- assets/audio/musica/menu_jingle.ogg: jingle corto (unos 4 s, sin bucle).

Solo usa numpy y ffmpeg (sin internet). Determinista: misma partitura, mismo audio.

Uso:
    python3 tools/gen_music.py
"""

from __future__ import annotations

import subprocess
import sys
import tempfile
import wave
from pathlib import Path

import numpy as np

SR = 32000
BPM = 100
BEAT = 60 / BPM
OUT_DIR = Path(__file__).resolve().parent.parent / "assets" / "audio" / "musica"
# Calidad Vorbis (0 a 10). 2 ≈ 64 kb/s en mono: suficiente para chiptune.
OGG_QUALITY = "2"

NOTE_NAMES = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def midi(name: str) -> int:
    """'C5', 'F#4', 'Bb3' → número MIDI."""
    base = NOTE_NAMES[name[0]]
    rest = name[1:]
    if rest.startswith("#"):
        base, rest = base + 1, rest[1:]
    elif rest.startswith("b"):
        base, rest = base - 1, rest[1:]
    return 12 * (int(rest) + 1) + base


def hz(m: float) -> float:
    return 440.0 * 2 ** ((m - 69) / 12)


# --- Instrumentos (síntesis aditiva, sin aliasing) ---------------------------

def pulse(f: float, t: np.ndarray, duty: float = 0.25, max_h: int = 12) -> np.ndarray:
    """Onda de pulso con armónicos limitados y atenuados: suena a 8 bits pero suave."""
    out = np.zeros_like(t)
    for k in range(1, max_h + 1):
        if k * f > SR * 0.45:
            break
        amp = np.sin(np.pi * k * duty) / k * (1 / (1 + (k * f / 3500) ** 2))
        out += amp * np.sin(2 * np.pi * k * f * t)
    return out


def triangle(f: float, t: np.ndarray) -> np.ndarray:
    out = np.zeros_like(t)
    for i, k in enumerate((1, 3, 5, 7, 9)):
        out += ((-1) ** i) / k**2 * np.sin(2 * np.pi * k * f * t)
    return out * 8 / np.pi**2


def adsr(n: int, a=0.01, d=0.08, s=0.6, r=0.08, hold: float | None = None) -> np.ndarray:
    t = np.arange(n) / SR
    hold = hold if hold is not None else n / SR - r
    e = np.where(t < a, t / a, np.where(t < a + d, 1 - (1 - s) * (t - a) / d, s))
    rel = np.clip(1 - (t - hold) / r, 0, 1)
    return e * np.where(t > hold, rel, 1)


def lead_note(m: int, beats: float) -> np.ndarray:
    dur = beats * BEAT
    n = int((dur + 0.15) * SR)
    t = np.arange(n) / SR
    vib = 1 + 0.004 * np.sin(2 * np.pi * 5.5 * t) * np.clip((t - 0.25) / 0.2, 0, 1)
    f = hz(m)
    phase_t = np.cumsum(vib) / SR
    return pulse(f, phase_t, 0.25) * adsr(n, 0.008, 0.1, 0.55, 0.12, hold=dur * 0.9)


def arp_note(m: int, dur: float) -> np.ndarray:
    n = int((dur + 0.1) * SR)
    t = np.arange(n) / SR
    return pulse(hz(m), t, 0.5, 6) * np.exp(-t * 9) * np.clip(t / 0.003, 0, 1)


def bass_note(m: int, dur: float) -> np.ndarray:
    n = int((dur + 0.08) * SR)
    t = np.arange(n) / SR
    return triangle(hz(m), t) * adsr(n, 0.005, 0.15, 0.7, 0.08, hold=dur * 0.85)


def hat(seed: int) -> np.ndarray:
    n = int(0.05 * SR)
    r = np.random.default_rng([7, seed])
    x = r.standard_normal(n)
    x = np.diff(x, prepend=0)  # quita graves: suena a "tss" chiquito
    return x * np.exp(-np.arange(n) / SR * 90)


def kick() -> np.ndarray:
    n = int(0.18 * SR)
    t = np.arange(n) / SR
    f = 110 * np.exp(-t * 25) + 45
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 18)


# --- Partitura ----------------------------------------------------------------

CHORDS = {
    "C": ("C3", ("C4", "E4", "G4")),
    "Am": ("A2", ("A3", "C4", "E4")),
    "F": ("F2", ("F3", "A3", "C4")),
    "G": ("G2", ("G3", "B3", "D4")),
    "Em": ("E2", ("E3", "G3", "B3")),
    "Dm": ("D3", ("D4", "F4", "A4")),
}

# Cada compás: acordes (uno o dos por compás) y melodía [(nota|None, tiempos)].
A_CHORDS = [["C"], ["Am"], ["F"], ["G"], ["C"], ["Am"], ["F", "G"], ["C"]]
B_CHORDS = [["F"], ["G"], ["Em"], ["Am"], ["F"], ["G"], ["Dm"], ["G"]]

A_MELODY = [
    [("E5", 1), ("G5", 1), ("E5", 1), ("C5", 1)],
    [("A4", 1), ("C5", 1), ("E5", 2)],
    [("F5", 1), ("E5", 1), ("D5", 1), ("C5", 1)],
    [("D5", 3), (None, 1)],
    [("E5", 1), ("G5", 1), ("C6", 1), ("G5", 1)],
    [("A5", 1), ("G5", 1), ("E5", 2)],
    [("F5", 1), ("A5", 1), ("G5", 1), ("B4", 1)],
    [("C5", 3), (None, 1)],
]
# Segunda vuelta de A: cambia dos compases para que no sea idéntica.
A2_MELODY = A_MELODY[:3] + [[("D5", 1), ("E5", 0.5), ("D5", 0.5), ("B4", 2)]] + A_MELODY[4:7] + [[("C5", 2), ("E5", 1), ("G5", 1)]]
B_MELODY = [
    [("A5", 1.5), ("G5", 0.5), ("F5", 2)],
    [("G5", 1.5), ("F5", 0.5), ("D5", 2)],
    [("E5", 1), ("G5", 1), ("B5", 1), ("G5", 1)],
    [("A5", 3), (None, 1)],
    [("F5", 1), ("A5", 1), ("C6", 1), ("A5", 1)],
    [("B5", 1), ("G5", 1), ("D5", 2)],
    [("F5", 1), ("E5", 1), ("D5", 1), ("F5", 1)],
    [("G5", 2), ("B4", 1), ("D5", 1)],
]
# Última A: termina con un "respiro" para volver al inicio del bucle.
A3_MELODY = A_MELODY[:7] + [[("C5", 2), (None, 2)]]

SECTIONS = [
    (A_CHORDS, A_MELODY, False),
    (A_CHORDS, A2_MELODY, False),
    (B_CHORDS, B_MELODY, True),
    (A_CHORDS, A3_MELODY, True),
]


def add(buf: np.ndarray, x: np.ndarray, at: float, gain: float) -> None:
    """Suma envolviendo al inicio lo que se pase del final (bucle sin costura)."""
    start = int(round(at * SR))
    idx = (np.arange(len(x)) + start) % len(buf)
    np.add.at(buf, idx, x * gain)


def render_level_loop_calmo() -> np.ndarray:
    bars = sum(len(s[0]) for s in SECTIONS)
    total = bars * 4 * BEAT
    lead = np.zeros(int(round(total * SR)))
    back = np.zeros_like(lead)
    bar = 0
    for chords, melody, drums in SECTIONS:
        for b in range(8):
            t0 = (bar + b) * 4 * BEAT
            # Melodía
            pos = 0.0
            for name, beats in melody[b]:
                if name:
                    add(lead, lead_note(midi(name), beats), t0 + pos * BEAT, 0.30)
                pos += beats
            # Acordes: bajo en tiempos 1 y 3, arpegio en octavos.
            per = 4 // len(chords[b])
            for ci, ch in enumerate(chords[b]):
                root, tones = CHORDS[ch]
                for k in range(0, per, 2):
                    add(back, bass_note(midi(root), BEAT * 1.6), t0 + (ci * per + k) * BEAT, 0.35)
                pattern = [0, 1, 2, 1] * 2
                for k in range(per * 2):
                    add(back, arp_note(midi(tones[pattern[k]]), BEAT / 2), t0 + (ci * per + k / 2) * BEAT, 0.09)
            # Percusión muy suave: "tss" a contratiempo; bombo solo en B y A final.
            for k in range(4):
                add(back, hat(bar * 4 + k), t0 + (k + 0.5) * BEAT, 0.05)
                if drums and k % 2 == 0:
                    add(back, kick(), t0 + k * BEAT, 0.22)
        bar += 8
    # Eco circular en la melodía (octavo con puntillo), también sin costura.
    d = int(round(0.75 * BEAT * SR))
    lead = lead + 0.28 * np.roll(lead, d) + 0.08 * np.roll(lead, 2 * d)
    mix = lead + back
    # Pasa bajas suave por FFT (periódico, respeta el bucle): quita lo chillón.
    spec = np.fft.rfft(mix)
    f = np.fft.rfftfreq(len(mix), 1 / SR)
    mix = np.fft.irfft(spec / np.sqrt(1 + (f / 6000) ** 4), len(mix))
    return mix


# --- Carreras (nivel.ogg) -----------------------------------------------------

RACE_BPM = 132
RB = 60 / RACE_BPM  # un tiempo


def race_lead(m: int, beats: float) -> np.ndarray:
    """Melodía: pulso al 30 % con un poco de vibrato, brillante pero no chillón."""
    dur = beats * RB
    n = int((dur + 0.12) * SR)
    t = np.arange(n) / SR
    vib = 1 + 0.005 * np.sin(2 * np.pi * 6 * t) * np.clip((t - 0.15) / 0.15, 0, 1)
    return pulse(hz(m), np.cumsum(vib) / SR, 0.3, 10) * adsr(n, 0.005, 0.06, 0.7, 0.08, hold=dur * 0.85)


def race_bass(m: int) -> np.ndarray:
    """Bajo de octavo: pulso grave con ataque marcado (el "motor" de la canción)."""
    dur = RB / 2
    n = int((dur + 0.03) * SR)
    t = np.arange(n) / SR
    x = 0.7 * pulse(hz(m), t, 0.5, 8) + 0.6 * triangle(hz(m), t)
    return x * adsr(n, 0.003, 0.06, 0.6, 0.03, hold=dur * 0.8)


def pad_chord(ms: list[int], beats: float) -> np.ndarray:
    dur = beats * RB
    n = int((dur + 0.2) * SR)
    t = np.arange(n) / SR
    x = sum(pulse(hz(m), t, 0.5, 5) for m in ms) / len(ms)
    return x * adsr(n, 0.04, 0.2, 0.55, 0.18, hold=dur * 0.95)


def snare(seed: int) -> np.ndarray:
    n = int(0.16 * SR)
    t = np.arange(n) / SR
    r = np.random.default_rng([11, seed])
    noise = np.diff(r.standard_normal(n), prepend=0) * np.exp(-t * 28)
    tone = np.sin(2 * np.pi * 190 * t) * np.exp(-t * 35)
    return 0.6 * noise + 0.5 * tone


RACE_CHORDS = {
    "C": ("C2", ("C4", "E4", "G4")), "G": ("G1", ("B3", "D4", "G4")),
    "Am": ("A1", ("A3", "C4", "E4")), "F": ("F1", ("A3", "C4", "F4")),
    "Em": ("E2", ("G3", "B3", "E4")), "Dm": ("D2", ("A3", "D4", "F4")),
    "Bb": ("Bb1", ("Bb3", "D4", "F4")),
}
# 8 compases por sección; un acorde por compás.
RA = ["C", "G", "Am", "F", "C", "G", "F", "G"]
RB_CH = ["Am", "F", "C", "G", "Am", "F", "Dm", "G"]
RBRIDGE = ["F", "G", "Em", "Am", "F", "G", "Bb", "G"]

# Melodías: (nota|None, tiempos). 4 tiempos por compás.
R_A = [
    [("E5", .5), ("G5", .5), ("C6", 1), ("B5", .5), ("G5", .5), ("E5", 1)],
    [("D5", .5), ("G5", .5), ("B5", 1.5), ("A5", .5), ("G5", 1)],
    [("A5", .5), ("C6", .5), ("E6", 1), ("D6", .5), ("C6", .5), ("A5", 1)],
    [("F5", .5), ("A5", .5), ("C6", 2), (None, 1)],
    [("E5", .5), ("G5", .5), ("C6", 1), ("D6", .5), ("E6", .5), ("D6", 1)],
    [("B5", .5), ("G5", .5), ("D5", 1), ("G5", .5), ("B5", .5), ("D6", 1)],
    [("C6", .5), ("A5", .5), ("F5", 1), ("A5", .5), ("C6", .5), ("F6", 1)],
    [("D6", 1.5), ("B5", .5), ("G5", 2)],
]
R_A2 = R_A[:6] + [
    [("C6", .5), ("A5", .5), ("F5", .5), ("A5", .5), ("C6", 1), ("A5", 1)],
    [("B5", .5), ("D6", .5), ("G6", 2), (None, 1)],
]
R_B = [
    [("E5", 1), ("A5", 1), ("C6", 1.5), ("B5", .5)],
    [("A5", 1), ("F5", 1), ("C6", 2)],
    [("G5", 1), ("E5", .5), ("G5", .5), ("C6", 1), ("E6", 1)],
    [("D6", 1.5), ("C6", .5), ("B5", 2)],
    [("E6", .5), ("D6", .5), ("C6", .5), ("A5", .5), ("C6", 1), ("E6", 1)],
    [("F6", 1), ("E6", .5), ("C6", .5), ("A5", 2)],
    [("A5", .5), ("D6", .5), ("F6", 1), ("E6", .5), ("D6", .5), ("A5", 1)],
    [("B5", 1), ("D6", 1), ("G6", 1), (None, 1)],
]
# Puente: melodía larga y tranquila, sin bombo (respiro).
R_BRIDGE = [
    [("A5", 2), ("C6", 2)], [("B5", 2), ("D6", 2)], [("G5", 2), ("B5", 2)], [("C6", 3), (None, 1)],
    [("A5", 2), ("F6", 2)], [("D6", 2), ("B5", 2)], [("D6", 2), ("F6", 2)], [("G6", 2), (None, 2)],
]
R_A3 = R_A[:7] + [[("D6", 1), ("B5", 1), ("G5", 1), (None, 1)]]

# (acordes, melodía, batería: 0 = solo platillo, 1 = completa, 2 = sin bombo)
RACE_SECTIONS = [
    (RA, R_A, 1), (RA, R_A2, 1), (RB_CH, R_B, 1), (RBRIDGE, R_BRIDGE, 2),
    (RA, R_A, 1), (RA, R_A2, 1), (RB_CH, R_B, 1), (RA, R_A3, 1),
]


def render_level_loop_8bits() -> np.ndarray:
    bars = 8 * len(RACE_SECTIONS)
    total = bars * 4 * RB
    lead = np.zeros(int(round(total * SR)))
    back = np.zeros_like(lead)
    drums = np.zeros_like(lead)
    k_hit = kick()
    for si, (chords, melody, kit) in enumerate(RACE_SECTIONS):
        for b in range(8):
            bar = si * 8 + b
            t0 = bar * 4 * RB
            pos = 0.0
            for name, beats in melody[b]:
                if name:
                    add(lead, race_lead(midi(name), beats), t0 + pos * RB, 0.26)
                pos += beats
            root, tones = RACE_CHORDS[chords[b]]
            r = midi(root)
            for k in range(8):  # bajo en octavos, alternando octava
                add(back, race_bass(r + (12 if k % 2 else 0)), t0 + k * RB / 2, 0.30 if kit != 2 else 0.22)
            # Acordes "empujados": en el tiempo 1 y a contratiempo del 2 (síncopa de carreras).
            ms = [midi(x) for x in tones]
            add(back, pad_chord(ms, 1.4), t0, 0.10)
            add(back, pad_chord(ms, 2.4), t0 + 1.5 * RB, 0.10)
            for k in range(8):
                add(drums, hat(bar * 8 + k), t0 + k * RB / 2, 0.05 if k % 2 else 0.035)
            if kit == 1:
                for k in range(4):
                    add(drums, k_hit, t0 + k * RB, 0.30)
                for k in (1, 3):
                    add(drums, snare(bar * 4 + k), t0 + k * RB, 0.20)
                if b == 7:  # redoble al final de cada sección
                    for k in range(4):
                        add(drums, snare(bar * 16 + k), t0 + (3 + k / 4) * RB, 0.12)
            elif kit == 2 and b >= 6:  # el puente regresa con redoble
                for k in range(8):
                    add(drums, snare(bar * 16 + k), t0 + (2 + k / 4) * RB, 0.06 + 0.012 * k)
    d = int(round(0.75 * RB * SR))
    lead = lead + 0.22 * np.roll(lead, d) + 0.07 * np.roll(lead, 2 * d)
    mix = lead + back + drums
    spec = np.fft.rfft(mix)
    f = np.fft.rfftfreq(len(mix), 1 / SR)
    # Pasa bajas suave (nada chillón) y un poco menos de graves extremos.
    mix = np.fft.irfft(spec / np.sqrt(1 + (f / 5200) ** 4) / np.sqrt(1 + (35 / np.maximum(f, 1)) ** 4), len(mix))
    return mix


# --- Guitarras y bajo (Karplus-Strong) -------------------------------------------

_KS_CACHE: dict = {}


def ks_string(f: float, dur: float, decay: float = 0.996, bright: float = 0.5, seed: int = 0) -> np.ndarray:
    """Cuerda pulsada: ruido en una línea de retardo que se va filtrando.
    decay: cuánto dura (cerca de 1 = más sustain). bright: 0 opaco, 1 brillante."""
    key = (round(f, 3), round(dur, 3), decay, bright, seed)
    if key in _KS_CACHE:
        return _KS_CACHE[key]
    n = int(dur * SR)
    period = SR / f
    N = max(2, int(period))
    frac = period - N  # afinación fina con interpolación
    r = np.random.default_rng([3, seed, int(f)])
    burst = r.uniform(-1, 1, N)
    # Ataque más suave u opaco según bright (pasa bajas al ruido inicial).
    for _ in range(int((1 - bright) * 4)):
        burst = 0.5 * (burst + np.roll(burst, 1))
    y = np.zeros(n + N + 2)
    y[:N] = burst
    a = decay
    # Por bloques de N muestras (vectorizado): y[i] = a * mezcla(y[i-N], y[i-N-1]).
    i = N
    w0, w1 = 0.5, 0.5
    while i < n + N:
        j = min(i + N, n + N)
        prev = y[i - N:j - N]
        prev1 = y[i - N - 1:j - N - 1] if i - N - 1 >= 0 else np.concatenate(([0.0], y[i - N:j - N - 1]))
        y[i:j] = a * (w0 * prev + w1 * prev1)
        i = j
    out = y[N:N + n]
    out = out - np.mean(out)
    _KS_CACHE[key] = out
    return out


def drive(x: np.ndarray, amount: float) -> np.ndarray:
    """Distorsión suave tipo amplificador (tanh)."""
    return np.tanh(x * amount) / np.tanh(amount)


def guitar_power(root_m: int, dur: float, muted: bool, seed: int) -> np.ndarray:
    """Acorde de quinta (raíz, quinta, octava) con un poco de distorsión.
    muted: palm mute (corto y apagado) para el ritmo de octavos."""
    decay = 0.985 if muted else 0.9965
    x = sum(ks_string(hz(m), dur + 0.15, decay, 0.55, seed + k) for k, m in enumerate((root_m, root_m + 7, root_m + 12)))
    n = len(x)
    t = np.arange(n) / SR
    env = np.clip(1 - (t - dur) / 0.08, 0, 1)
    if muted:
        env *= np.exp(-t * 6)
    return drive(x * 0.5, 2.2) * env


def guitar_lead(m: int, beats: float, seed: int) -> np.ndarray:
    dur = beats * RB
    x = ks_string(hz(m), dur + 0.2, 0.9975, 0.75, seed)
    n = len(x)
    t = np.arange(n) / SR
    env = np.clip(1 - (t - dur) / 0.1, 0, 1)
    return drive(x * 0.9, 1.6) * env


def finger_bass(m: int, dur: float, seed: int) -> np.ndarray:
    x = ks_string(hz(m), dur + 0.06, 0.994, 0.2, seed)
    n = len(x)
    t = np.arange(n) / SR
    env = np.clip(1 - (t - dur) / 0.05, 0, 1)
    return x * env


def crash(seed: int) -> np.ndarray:
    n = int(1.4 * SR)
    t = np.arange(n) / SR
    r = np.random.default_rng([13, seed])
    x = np.diff(r.standard_normal(n), prepend=0)
    x = np.diff(x, prepend=0)
    return x * np.exp(-t * 3.2) * 0.5


def render_level_loop() -> np.ndarray:
    bars = 8 * len(RACE_SECTIONS)
    total = bars * 4 * RB
    lead = np.zeros(int(round(total * SR)))
    rhythm = np.zeros_like(lead)
    bass = np.zeros_like(lead)
    drums = np.zeros_like(lead)
    k_hit = kick()
    for si, (chords, melody, kit) in enumerate(RACE_SECTIONS):
        for b in range(8):
            bar = si * 8 + b
            t0 = bar * 4 * RB
            # Melodía en la guitarra principal (una octava abajo: más cálida).
            pos = 0.0
            for name, beats in melody[b]:
                if name:
                    add(lead, guitar_lead(midi(name) - 12, beats, bar * 16 + int(pos * 2)), t0 + pos * RB, 0.34)
                pos += beats
            root, _tones = RACE_CHORDS[chords[b]]
            r = midi(root)
            # Guitarra rítmica: en el puente, acordes largos; en el resto, octavos
            # con palm mute y un acorde abierto que "empuja" al inicio del compás.
            pr = r + 24 if r + 24 <= midi("A3") else r + 12
            if kit == 2:
                add(rhythm, guitar_power(pr, 2 * RB, False, bar), t0, 0.22)
                add(rhythm, guitar_power(pr, 2 * RB, False, bar + 500), t0 + 2 * RB, 0.18)
            else:
                add(rhythm, guitar_power(pr, 1.4 * RB, False, bar), t0, 0.24)
                for k in range(3, 8):
                    add(rhythm, guitar_power(pr, RB / 2, True, bar * 8 + k), t0 + k * RB / 2, 0.20)
            # Bajo con dedo: raíz y octava, siguiendo al bombo.
            for k in range(8):
                m = r + 12 if k in (3, 7) else r
                add(bass, finger_bass(m, RB / 2, bar * 8 + k), t0 + k * RB / 2, 0.55 if kit != 2 else 0.4)
            # Batería de rock.
            for k in range(8):
                add(drums, hat(bar * 8 + k), t0 + k * RB / 2, 0.06 if k % 2 == 0 else 0.04)
            if b == 0 and kit != 2:
                add(drums, crash(bar), t0, 0.10)
            if kit == 1:
                for k in (0, 2):
                    add(drums, k_hit, t0 + k * RB, 0.42)
                add(drums, k_hit, t0 + 2.5 * RB, 0.30)
                for k in (1, 3):
                    add(drums, snare(bar * 4 + k), t0 + k * RB, 0.30)
                if b == 7:
                    for k in range(4):
                        add(drums, snare(bar * 16 + k), t0 + (3 + k / 4) * RB, 0.16)
            elif kit == 2 and b >= 6:
                for k in range(8):
                    add(drums, snare(bar * 16 + k), t0 + (2 + k / 4) * RB, 0.08 + 0.015 * k)
    # Un poco de eco en la guitarra principal.
    d = int(round(0.75 * RB * SR))
    lead = lead + 0.18 * np.roll(lead, d)
    mix = lead + rhythm + bass + drums
    spec = np.fft.rfft(mix)
    f = np.fft.rfftfreq(len(mix), 1 / SR)
    # "Bocina" de amplificador: corta lo chillón arriba de 5 kHz y el retumbe extremo.
    mix = np.fft.irfft(spec / np.sqrt(1 + (f / 5000) ** 6) / np.sqrt(1 + (40 / np.maximum(f, 1)) ** 4), len(mix))
    return mix


def render_menu_jingle() -> np.ndarray:
    notes = [("C5", 0, 0.5), ("E5", 0.5, 0.5), ("G5", 1, 0.5), ("C6", 1.5, 1),
             ("A5", 2.5, 0.5), ("B5", 3, 0.5), ("C6", 3.5, 3)]
    total = 8 * BEAT * 0.8
    buf = np.zeros(int((total + 1.0) * SR))

    def put(x, at, g):
        s = int(at * SR)
        e = min(len(buf), s + len(x))
        buf[s:e] += x[: e - s] * g

    for name, at, beats in notes:
        put(lead_note(midi(name), beats * 0.8), at * BEAT * 0.8, 0.35)
    for at, (root, tones) in ((0, CHORDS["C"]), (2.5, CHORDS["F"]), (3.5, CHORDS["C"])):
        put(bass_note(midi(root), BEAT * 1.2), at * BEAT * 0.8, 0.35)
        for i, tn in enumerate(tones):
            put(arp_note(midi(tn) + 12, BEAT), (at + i * 0.25) * BEAT * 0.8, 0.12)
    n = len(buf)
    buf *= np.minimum(1, np.linspace(6, 0, n) ** 1)  # se apaga al final
    return buf


def to_ogg(x: np.ndarray, out: Path, peak: float = 0.8) -> None:
    x = x - x.mean()
    x = x * (peak / np.max(np.abs(x)))
    pcm = np.clip(np.round(x * 32767), -32767, 32767).astype("<i2")
    with tempfile.TemporaryDirectory() as tmp:
        wav = Path(tmp) / "m.wav"
        with wave.open(str(wav), "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(SR)
            w.writeframes(pcm.tobytes())
        subprocess.run(
            ["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav), "-c:a", "libvorbis",
             "-q:a", OGG_QUALITY, "-map_metadata", "-1", "-fflags", "+bitexact",
             "-flags:a", "+bitexact", str(out)],
            check=True,
        )
    print(f"{out.name:18s} {len(x) / SR:5.1f} s  {out.stat().st_size / 1024:6.1f} KB")


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    to_ogg(render_menu_jingle(), OUT_DIR / "menu_jingle.ogg")
    return 0


if __name__ == "__main__":
    sys.exit(main())
