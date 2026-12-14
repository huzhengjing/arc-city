"""Render 30 shot accents and a sustained ending to a 20 s, 48 kHz stereo WAV.

Optional project.json fields: bpm (source tempo, default 144), offset (source
seconds to the first downbeat, default 0). Put the audio in music.wav, .mp3,
.flac, .m4a, .aac, .ogg, .opus or .aiff. Without it the score is synthesized.
"""

import json
import math
from pathlib import Path
import subprocess
import wave

import numpy as np


RATE = 48000
FRAMES = (0, 39, 76, 101, 126, 151, 176, 201, 213, 226, 238, 251, 263,
          276, 288, 301, 313, 326, 339, 351, 363, 376, 389, 401, 413, 426,
          439, 451, 464, 476, 600)
CUTS = tuple(frame * (RATE // 30) for frame in FRAMES[:-1])
LENGTH = FRAMES[-1] * (RATE // 30)
FORMATS = ('wav', 'mp3', 'flac', 'm4a', 'aac', 'ogg', 'opus', 'aiff')
TAU = 2 * np.pi


def _time(seconds):
    return np.arange(round(RATE * seconds)) / RATE


def _rise(t):
    return np.sin(np.clip(t, 0, 1) * np.pi / 2) ** 2


def _place(mix, start, signal, pan=0):
    n = min(len(signal), len(mix) - start)
    if n > 0:
        mix[start:start+n] += signal[:n, None] * np.sqrt([1 - pan, 1 + pan])


def _tempo(speed):
    # Keep each WSOLA stage in the range where ffmpeg processes every sample.
    filters = []
    while speed > 2:
        filters.append('atempo=2')
        speed /= 2
    while speed < .5:
        filters.append('atempo=0.5')
        speed *= 2
    if speed != 1:
        filters.append(f'atempo={speed:.12g}')
    return ','.join(filters) or 'anull'


def _music(source, config):
    bpm = float(config.get('bpm', 144))
    offset = float(config.get('offset', 0))
    if not (math.isfinite(bpm) and bpm > 0 and math.isfinite(144 / bpm)):
        raise ValueError('bpm must be a finite positive source tempo')
    if not math.isfinite(offset) or offset < 0:
        raise ValueError('offset must be a nonnegative number of seconds')
    cmd = ['ffmpeg', '-nostdin', '-v', 'error', '-ss', str(offset), '-i',
           str(source), '-map', '0:a:0', '-af', _tempo(144 / bpm), '-t', '20',
           '-ac', '2', '-ar', str(RATE), '-f', 'f32le', 'pipe:1']
    raw = subprocess.check_output(cmd)
    clip = np.frombuffer(raw, dtype='<f4').reshape(-1, 2).astype(float)
    if len(clip) < RATE // 10:
        raise ValueError(f'Less than 0.1 s of music after offset in {source}')
    # Repeat short cues with an overlap, retaining a whole number of beats.
    mix = np.zeros((LENGTH, 2))
    n = min(len(clip), LENGTH)
    mix[:n] = clip[:n]
    beat = RATE * 60 // 144
    fade = min(round(.035 * RATE), n // 4)
    step = ((n - fade) // beat) * beat or (n - fade)
    cross = _rise(np.linspace(0, 1, fade))[:, None]
    loop = clip[n-step-fade:n].copy()
    loop[:fade] *= cross
    while n < LENGTH:
        start = n - fade
        end = min(LENGTH, n + step)
        mix[start:n] *= 1 - cross
        mix[start:end] += loop[:end-start]
        n = end
    level = np.sqrt(np.mean(mix[:CUTS[-1]] ** 2))
    if not np.isfinite(level) or level < 1e-8:
        raise ValueError(f'No audible audio in {source} at offset {offset}')
    mix *= .119 / level
    # Let the last downbeat through before the rhythm recedes into the room.
    t = (np.arange(LENGTH) - CUTS[-1]) / RATE
    mix *= (1 - _rise((t - .16) / 1.42))[:, None]
    return mix


def _pluck(note, final):
    t = _time(4.14 if final else 1.55)
    f = 440 * 2 ** ((note - 69) / 12)
    phase = TAU * f * (t + .00016 * (1 - np.exp(-55 * t)))
    tone = np.zeros_like(t)
    for h, gain in enumerate((1, .55, .21, .06, -.13, -.09, -.055, .024), 1):
        decay = (.62 if final else 3.2) * (1 + .37 * (h - 1))
        tone += gain * np.sin(phase * h * (1 + .00006 * h*h)) * np.exp(-decay * t)
    return tone * _rise(t / .003) * _rise((t[-1] - t) / .12)


def _score():
    mix = np.zeros((LENGTH, 2))
    # D major pentatonic. The opening phrase returns an octave higher.
    melody = (62, 66, 69, 71, 69, 66, 64, 62, 66, 69, 76, 71, 69, 66, 62,
              64, 66, 69, 71, 74, 76, 78, 81, 83, 81, 78, 76, 71, 69, 74)
    for k, (start, note) in enumerate(zip(CUTS, melody)):
        last = k == len(CUTS) - 1
        _place(mix, start, .14 * _pluck(note, last), (-.21, .18, .03)[k % 3])
        if k < 7 or last:
            _place(mix, start + 1100, .074 * _pluck(note - 12, last), .29)
    # Overlapping bowed voices, with independently moving vibrato and stereo positions.
    chords = ((0, (38, 57, 66)), (2, (35, 54, 62)), (5, (33, 52, 64)),
              (7, (38, 57, 66)), (11, (35, 54, 62)), (15, (40, 59, 66)),
              (19, (38, 57, 66)), (23, (35, 54, 62)), (27, (33, 52, 64)),
              (29, (38, 57, 66)))
    for i, (k, notes) in enumerate(chords):
        last = i == len(chords) - 1
        start = CUTS[k]
        stop = LENGTH if last else CUTS[chords[i+1][0]] + RATE // 3
        t = np.arange(stop - start) / RATE
        env = _rise(t / .23) * _rise((t[-1] - t) / (3.45 if last else .44))
        for j, note in enumerate(notes):
            f = 440 * 2 ** ((note - 69) / 12)
            for side in (-1, 1):
                phase = TAU * f * (1 + side * .0013) * t
                phase += .09 * np.sin(TAU * (4.4 + .24 * j + .12 * side) * t + j)
                voice = np.sin(phase) + .27 * np.sin(2 * phase) + .12 * np.sin(3 * phase)
                _place(mix, start, (.044, .023, .018)[j] * voice * env, side * .56)
    return mix


def _accents(mix, rng):
    for k, start in enumerate(CUTS):
        last = k == len(CUTS) - 1
        strong = k in (0, 2, 7, 11, 15, 19, 23, 25, 27, 29)
        weight = 1 if strong else (.73 if k < 7 else .58)
        t = _time(.88 if last else .38)
        phase = TAU * (57 * t + 2.2 * (1 - np.exp(-54 * t)))
        drum = np.sin(phase) * np.exp((-6 if last else -14) * t)
        _place(mix, start, .245 * weight * drum * _rise(t / .0015) * _rise((t[-1]-t)/.04))
        noise = rng.standard_normal(len(t))
        wood = np.sin(TAU * (1310 + 50 * (k % 3)) * t) * np.exp(-110 * t)
        tap = .09 * wood + .064 * noise * np.exp(-155 * t)
        _place(mix, start, weight ** .6 * tap * _rise(t / .0007), (-1)**k * .18)
        if k in (2, 7, 15, 23, 29):
            t = _time(.39 if not last else .71)
            breath = np.convolve(rng.standard_normal(len(t)), np.ones(14)/14, 'same')
            _place(mix, start - len(t), .082 * breath * _rise(t/t[-1]) * _rise((t[-1]-t)/.025))


def _room(mix, rng):
    # Diffuse stereo reflections, increasing the send at the final accent.
    t = _time(3.85)
    send = .15 + .32 * _rise((np.arange(LENGTH) - CUTS[-1] + .32 * RATE) / (.46 * RATE))
    size = 1 << (LENGTH + len(t) - 2).bit_length()
    for ch in range(2):
        noise = rng.standard_normal(len(t))
        ir = np.convolve(noise, np.ones(6)/6, 'same') - np.convolve(noise, np.ones(96)/96, 'same')
        ir *= np.exp(-1.65 * t) * _rise((t - .022) / .043)
        ir /= np.linalg.norm(ir) * 2
        wet = np.fft.rfft(mix[:, ch] * send, size) * np.fft.rfft(ir, size)
        mix[:, ch] += np.fft.irfft(wet, size)[:LENGTH]


def build(project, out):
    """Write a 16-bit PCM master, returning its path."""
    project, out = Path(project), Path(out)
    source = next((project / f'music.{ext}' for ext in FORMATS
                   if (project / f'music.{ext}').is_file()), None)
    if source:
        if source.resolve() == out.resolve():
            raise ValueError('Output WAV would overwrite the source music')
        settings = project / 'project.json'
        config = json.loads(settings.read_text(encoding='utf-8-sig')) if settings.exists() else {}
        mix = _music(source, config)
    else:
        mix = _score()
    rng = np.random.default_rng(144)
    _accents(mix, rng)
    _room(mix, rng)
    mix[:96] *= _rise(np.linspace(0, 1, 96))[:, None]
    mix[-RATE:] *= _rise(np.linspace(1, 0, RATE))[:, None]
    mix = np.tanh(mix * 1.55)
    pcm = np.rint(mix * (29000 / np.max(np.abs(mix)))).astype('<i2')
    out.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(out), 'wb') as wav:
        wav.setparams((2, 2, RATE, 0, 'NONE', 'not compressed'))
        wav.writeframes(pcm.tobytes())
    return out
