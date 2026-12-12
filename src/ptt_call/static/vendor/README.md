# Vendored libraries

- `livekit-client.umd.js` — [livekit-client](https://www.npmjs.com/package/livekit-client) 2.25.0
  (Apache-2.0, see `LICENSE-livekit-client`), copied unchanged from the npm package's
  `dist/livekit-client.umd.js`. Vendored so the page does not load third-party code at runtime.
  To update: `npm pack livekit-client@<version>`, copy the same file, bump the version here.
- `fonts/poppins-latin-{400,500,600,700}-normal.woff2` — [Poppins](https://github.com/itfoundry/Poppins) from
  `@fontsource/poppins` 5.3.1 (SIL Open Font License 1.1, see `fonts/LICENSE-poppins-OFL`), Latin subset
  (covers accents such as á é í ñ). Vendored so the page does not ask a font service for anything.
