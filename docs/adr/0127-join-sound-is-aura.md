# 0127 — The join sound is aura.wav, not the radio click

- Status: accepted
- Date: 2026-12-15

## Context
Entering a meeting played the radio click (ADR 0022). The owner supplied `aura.wav` (mono, 48 kHz, 0.6 s, 57 KB) and wants it to replace the radio sound, in the best format possible.

## Decision
- The master is kept at `sound/aura.wav` (not served). The page serves two small files made from it: `aura.ogg` (Opus, mono 48 kHz, 32 kbps, `-application audio` because it is a musical sound, not voice; 2.9 KB, 95% smaller) and `aura.mp3` (64 kbps, 5 KB) for browsers without Ogg Opus. Commands are in `static/sound/README.md`.
- `sound.js`, the offline manifest (`call_files`) and the tests use `aura.*`; `radio.ogg` and `radio.mp3` are deleted (the old master `sound/radio.mp3` stays as history).
- The sound is still loaded when somebody enters, and the entering screen (ADR 0126) still waits for it.

## Consequences
- Opus at 32 kbps is transparent enough for a 0.6 s chime; the mp3 fallback is bigger because mp3 needs more bits for the same quality.
- Not listened to on a real phone: only measured (length, level -12.9 dB peak).

## Links
- Replaces the sound of ADR 0022
