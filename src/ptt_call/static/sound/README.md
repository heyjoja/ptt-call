# Join sound

`aura.ogg` (Opus, mono, 48 kHz, 32 kbps, ~2.9 KB) plays when someone enters the meeting; `aura.mp3`
(mono, 44.1 kHz, 64 kbps, ~5 KB) is the fallback for browsers without Ogg Opus. Both are made from the
master `sound/aura.wav` (mono 48 kHz PCM, 0.6 s, 57 KB; not served) with:

    ffmpeg -i sound/aura.wav -ac 1 -ar 48000 -c:a libopus -b:a 32k -application audio -map_metadata -1 aura.ogg
    ffmpeg -i sound/aura.wav -ac 1 -ar 44100 -c:a libmp3lame -b:a 64k -map_metadata -1 -write_xing 0 -id3v2_version 0 aura.mp3
