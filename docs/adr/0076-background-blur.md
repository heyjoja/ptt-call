# 0076 - Blur the background behind the person

- Status: accepted
- Date: 2026-12-14

## Context
José: the camera should blur what is behind the person, not the whole picture, so nobody can see what the user has behind them. The person must stay sharp.

## Decision
- **How.** LiveKit's track processor (`@livekit/track-processors` 0.9.0) with MediaPipe's selfie segmentation (`@mediapipe/tasks-vision` 0.10.14 and Google's `selfie_segmenter.tflite`). The model finds the person in each frame, the rest of the frame is blurred (radius 16) and the person is kept. It runs on the person's own device, before the track is published, so what is behind them never leaves it.
- **Nothing from third parties at run time.** The library, MediaPipe's bundle and wasm, and the model are vendored in `static/vendor/` (see its README for versions, checksum and how to update) and served by this server, as the rest of the page. The user chose this library on 2026-12-14; the permission system had refused a dependency install before, so this one was approved by the user first. Nothing was installed: the npm tarballs were only downloaded and copied. An import map in `index.html` maps the two bare names the library uses.
- **Where to turn it on.** A "Blur my background" switch in the lobby's device check (the camera test shows the result at once) and a round button beside the camera button in the call, shown only while the camera is on (to set it with the camera off, use the lobby's switch). It is one preference for the browser (`localStorage`); changing it in the call applies to a camera that is on, and otherwise to the next time.
- **Fail closed.** If the blur is wanted and cannot start (no WebGL2, no WebAssembly SIMD, a file that did not load), the camera is not published and the person is told; they can turn the blur off to use the camera as it is. When a camera is turned on with the blur wanted, the track is blurred before its first frame is published. If the blur breaks while the camera is on, the camera is turned off, and the blur preference too.
- The camera is now always published as a track the page makes (`createLocalVideoTrack`, 640x480 at 24 fps, as before) and turning it off ends the track, so the camera light goes off.

## Consequences
- **Cost.** 10 MB more in the repository and the image (mostly the wasm), about 0.3 MB to download the first time blur is used, and CPU or GPU on every device that uses it: on an old phone it may make the call hot or choppy.
- **Quality.** Segmentation is not perfect: edges of hair, glasses and hands can flicker, and a second person is blurred like the background if the model does not see them. It hides what is behind the person well enough for privacy at a glance, not against someone who wants to recover the background (a blur is not an erase).
- **Not a virtual background.** There is no picture to put in its place, although the library can do it.
- **Support.** It needs a browser with WebGL2, WebAssembly SIMD and canvas capture: Chrome, Edge, recent Safari and Firefox. Elsewhere it says it cannot blur.
- Checked in Chrome with a fake camera and no person in the picture, so the whole frame counts as background: the picture's sharpness halves (2.0 to 1.1 in the lobby, 1.9 to 0.7 as received by the other person), it toggles live and back, nothing outside this server was contacted, the camera is released, and with the wasm blocked the camera stays off and nobody receives a picture. Not checked: a real person on a real camera (does the person stay sharp?), a phone, Safari or Firefox.
