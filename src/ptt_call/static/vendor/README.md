# Vendored libraries

- `livekit-client.umd.js` — [livekit-client](https://www.npmjs.com/package/livekit-client) 2.25.0
  (Apache-2.0, see `LICENSE-livekit-client`), copied unchanged from the npm package's
  `dist/livekit-client.umd.js`. Vendored so the page does not load third-party code at runtime.
  To update: `npm pack livekit-client@<version>`, copy the same file, bump the version here.
- `fonts/poppins-latin-{300,400,500,600,700}-normal.woff2` (the 300 was added for the light titles of ADR 0100; same package and version, the 400 file is byte-identical to the one from that tarball) — [Poppins](https://github.com/itfoundry/Poppins) from
  `@fontsource/poppins` 5.3.1 (SIL Open Font License 1.1, see `fonts/LICENSE-poppins-OFL`), Latin subset
  (covers accents such as á é í ñ). Vendored so the page does not ask a font service for anything.
- `livekit-track-processors.mjs` — [@livekit/track-processors](https://www.npmjs.com/package/@livekit/track-processors) 0.9.0
  (Apache-2.0, see `LICENSE-livekit-track-processors`), the npm package's `dist/index.mjs`. Only change: the trailing
  `//# sourceMappingURL` comment was removed (the map is not vendored). It imports two bare names, mapped by the import map in
  `index.html` to `livekit-client-shim.js` (ours: it hands over the logger of the already loaded livekit-client) and to
  `mediapipe/vision_bundle.mjs`. Loaded only when somebody turns the background blur on (ADR 0076).
- `mediapipe/vision_bundle.mjs` and `mediapipe/wasm/vision_wasm_internal.{js,wasm}` —
  [@mediapipe/tasks-vision](https://www.npmjs.com/package/@mediapipe/tasks-vision) 0.10.14 (Apache-2.0), from the npm
  package (the bundle without its `sourceMappingURL` comment). The `nosimd` wasm variant (9 MB) is not vendored: a browser
  without WebAssembly SIMD (older than 2021) cannot blur and says so.
- `mediapipe/selfie_segmenter.tflite` — Google's MediaPipe selfie segmentation model (Apache-2.0), downloaded from
  `https://storage.googleapis.com/mediapipe-models/image_segmenter/selfie_segmenter/float16/latest/selfie_segmenter.tflite`
  on 2026-12-14; SHA-256 `191ac9529ae506ee0beefa6b2c945a172dab9d07d1e802a290a4e4038226658b`. It is a binary model that was not audited.
  To update the three: `npm pack @livekit/track-processors@<v> @mediapipe/tasks-vision@<v>` (downloads only, runs nothing), copy the same
  files, download the model again, and bump the versions and the checksum here.
