# Join sound

`radio.ogg` (Opus, mono, 24 kHz, 16 kbps, ~1.2 KB) plays when someone enters the meeting; `radio.mp3`
(mono, 22 kHz, 24 kbps, ~1.6 KB) is the fallback for browsers without Ogg Opus. Both are made from the
master `sound/radio.mp3` (stereo 44.1 kHz, 12 KB) with:

    AF="silenceremove=start_periods=1:start_threshold=-50dB,areverse,afade=t=in:d=0.015,areverse"
    ffmpeg -i sound/radio.mp3 -ac 1 -ar 24000 -af "$AF" -c:a libopus -b:a 16k -application voip -map_metadata -1 radio.ogg
    ffmpeg -i sound/radio.mp3 -ac 1 -ar 22050 -af "$AF" -c:a libmp3lame -b:a 24k -map_metadata -1 -write_xing 0 -id3v2_version 0 radio.mp3
