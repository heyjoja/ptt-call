# doctor.md — Could ptt-call be used for online medical consultations?

**Date:** 2026-12-12, updated 2026-12-13 (third pass and the plan at the end) · **Status:** assessment (ADR 0027, proposed) · **Not legal advice:** rules differ by country and
must be confirmed with a lawyer or a compliance officer before any real patient data touches this software.

## Verdict
**Not today, and not as a drop-in for a doctor-patient visit.** Two separate problems:

1. **Product fit.** ptt-call is half-duplex on purpose: one person talks, everyone else is muted. A consultation is a
   conversation with interruptions, clarifications and silences. Forcing "hold the button to talk" on a patient (often
   older, stressed or with a disability) works against the visit. A 1:1 visit also usually needs video.
2. **Trust and compliance.** There are no accounts, no verified identity, no consent, no audit trail, no agreement with
   the vendors that carry the audio, and it runs as one process. Those are legal and safety blockers, not polish.

**Where it fits better:** clinician-to-clinician settings where order matters more than flow: case conferences and
tumor boards, ward-round handoffs, an emergency or ambulance coordination channel, remote second opinions with several
specialists, training and simulations. That is the F1 team-radio idea applied to care teams, and it needs far fewer
changes than a patient visit (see "Two routes" below).

**Update 2026-12-13.** The verdict does not change, but the product moved since: a shared whiteboard, a voice assistant
(Aimee), a container image and a typed or spoken way to call the assistant now exist. The whiteboard is a real gain for
Route A (case conferences work on a drawing, not only on voices). The assistant is the opposite: it sends speech or text to
third parties, which for care is a compliance blocker until it is designed for it (see "Third validation" and the plan).

## What exists today (facts from the code)
| Area | Today |
|------|-------|
| Media | Audio only, mono Opus at 16 kbps, LiveKit (Cloud for the demo). Fine for speech, not for clinical sounds (auscultation). A returning person's browser also listens to the microphone locally (nothing sent or stored) so the talk button can blink when they speak muted (ADR 0034) |
| Whiteboard | A moderator turns on a board shared by the whole meeting: freehand pen, eraser, undo, 8 colours, move and zoom, full screen, everybody's mouse shown with their name (ADR 0044 to 0050). Strokes are saved with their author's name in `data/<code>/whiteboard.sqlite`; whether the board is shown is saved in `chat.sqlite` (ADR 0047). No shapes, text, images or export yet |
| Voice assistant | Aimee, a LiveKit agent, is **called**, not present: a moderator's browser recognises "Aimee, ..." while their microphone is live (or the moderator types it), the server sends the agent in with that one command, it answers aloud once and leaves; only moderators can call it (ADR 0052 to 0058). It uses LiveKit Inference models (a language model and a synthetic voice) |
| Identity | A self-declared name; lookalike names can impersonate (known gap); no accounts |
| Access | Anyone with the link or code joins; no waiting room, no passcode, no expiry per person |
| Roles | Main moderator, moderators, participants (the role is also put on each LiveKit participant, ADR 0053). No clinician/patient/interpreter/observer roles |
| Data | Names, roles and visit times are saved per meeting in `data/<code>/chat.sqlite` (ADR 0030); the **drawings** are saved in `whiteboard.sqlite` next to it (a drawing can hold patient details); the conversation is never stored; no retention, deletion or encryption yet |
| Transport | The creator and resume tokens travel in the WebSocket URL query string and appear **in clear** in the server log and the tunnel inspector (verified, see the second validation) |
| Exposure | Demo is public through ngrok; no WebSocket Origin check, no rate limit on creating meetings |
| Reliability | One process; a restart keeps the meeting (people are back in about 3 s, verified with a real restart). A `Dockerfile` now runs it (non-root, health check, saved meetings in the volume `/data`, ADR 0056); there is still no CI and no monitoring, and several containers cannot share one meeting |
| Network | Audio only. First visit is 53 KB over the wire before the audio library (was 689 KB), tools download first with a progress bar on a slow link, timeouts follow the measured round trip, and the page opens offline (ADR 0031, measured in "Slow internet"); packet loss and real carriers are still unmeasured. The entering animation (267 KB) is skipped in lite mode and for people who prefer less motion (ADR 0036) |
| UI language | English and Spanish (ADR 0035): the browser's language is used and the person can change it from the left bar; the other languages fall back to English |

## What a telemedicine use would have to achieve
### Blockers (without these, do not use it with patients)
- **A conversation mode.** A 1:1 / small-group mode with normal full-duplex audio, and a toggle (tap to talk / always
  on) instead of hold-to-talk. Floor control stays as an option for conferences.
- **Verified identity and access.** Accounts for clinicians (ideally with licence check and MFA); patient access by a
  single-use, expiring link plus a second factor (code by SMS or email); a **waiting room** where the clinician admits
  the patient; the meeting ends for everyone when the clinician ends it.
- **Privacy law compliance.** Depending on where patients are: HIPAA (US), GDPR (EU/UK), LGPD (Brazil) and the national
  telehealth and patient-data rules of each country. In practice this means: a lawful basis and **recorded patient
  consent** to a remote visit; **data processing / business associate agreements** with every vendor that handles
  audio or metadata (LiveKit, the host, logging, email/SMS); choosing the **region** where data is processed; a data
  retention policy; breach notification procedure. The ngrok tunnel and the free tiers used for the demo do not offer
  this and must not be used.
- **Secrets out of URLs.** Resume and creator tokens must not appear in URLs or logs; logs must never contain names or
  medical content.
- **Reliability appropriate to care.** More than one instance or fast recovery, health checks, monitoring and alerting,
  and a **written fallback** ("if the connection fails, the doctor calls the patient's phone") shown to both sides.
- **Emergency handling.** Say clearly that this is not for emergencies, capture the patient's physical location and a
  phone number at the start so help can be sent, and define what the clinician does if the patient deteriorates.

### Required for a real service
- **Video** for most specialties (dermatology, paediatrics, mental health observation, wound checks) and the ability to
  share an image or document; at minimum, an alternative channel for them.
- **Audio quality fit for clinical use.** Our 16 kbps budget was chosen for bandwidth, judged by ear informally. A
  clinical profile (higher bitrate, echo and noise settings, stereo off) needs listening tests with clinicians, plus
  tests on bad mobile networks and old phones.
- **Accessibility.** Keyboard and screen-reader support, large touch targets, live captions or text chat for deaf and
  hard-of-hearing patients, an interpreter role, and a language selector (Spanish first for this project's users).
- **Audit trail** (who joined, when, how long, who ended it) without storing the conversation; if recording is ever
  offered: explicit consent from both sides, encrypted storage, retention and deletion rules.
- **Scheduling and invitations.** Booking, reminders, time zones and a clear "your visit is at..." message. Today a
  meeting is an anonymous code that disappears after 2 minutes empty.
- **Clinician tools.** Visit notes or a hand-off to the records system (EHR/FHIR), e-prescription and billing are
  usually out of scope for a calling layer, but the product must say where they happen.

### Nice to have
End-to-end encryption between participants (LiveKit supports it with a trade-off on features), connection test before
the visit, post-visit satisfaction message, multi-clinician visits with an observer role.

## Two routes
| | Route A: care-team conferences | Route B: patient consultations |
|---|---|---|
| Fit with today's product | Strong (floor control is the point) | Weak (needs a new conversation mode) |
| Must add | Accounts and SSO, invitation links with expiry, waiting room, audit log, privacy agreements, hosting with TLS and region, monitoring | Everything in A, plus full-duplex mode, video, patient identity and consent, scheduling, accessibility and captions, emergency flow, clinical audio tuning |
| Rough size | Smaller; mostly access and compliance work | Large; a different product on the same media layer |
| Main risk | Staff sharing patient details on a channel that is not yet approved | Regulatory exposure and clinical safety |

**Recommendation:** pilot Route A with a small team, no recordings, no patient identifiers spoken on the channel until the
privacy agreements exist. Decide on Route B only after the pilot shows demand, because it is a different product.

## Status checklist
| # | Requirement | Status |
|---|-------------|--------|
| 1 | Full-duplex conversation mode, tap-to-talk toggle | Partial: audio switch done (ADR 0028); no video, and not yet tuned for a 1:1 visit |
| 2 | Clinician accounts, MFA, licence check | Missing |
| 3 | Patient access by expiring single-use link + second factor | Missing |
| 4 | Waiting room and admit | Missing |
| 5 | Consent capture and record | Missing |
| 6 | Privacy agreements with vendors, region, retention policy | Missing (demo uses free/tunnel tiers) |
| 7 | Tokens out of URLs, no personal data in logs | Missing: the creator token and resume tokens are in the WebSocket URL and in the server log (the creator token is out of the shareable link only) |
| 8 | Origin check, rate limits, abuse controls | Missing |
| 9 | High availability, monitoring, alerting, runbook | Partial: a restart recovers meetings (ADR 0030); still one process, no monitoring, alerting or runbook |
| 10 | Emergency notice, patient location capture | Missing |
| 11 | Video and image/document sharing | Missing (out of scope today) |
| 12 | Clinical audio profile and tests on bad networks | Missing (speech budget only) |
| 13 | Accessibility, captions, interpreter role, Spanish UI | Partial: Spanish and English done (ADR 0035; not reviewed by a native speaker); captions, interpreter role and a screen-reader review missing |
| 14 | Audit trail without conversation content | Partial: who joined, role, visit count and last seen are recorded; no end time per visit, no tamper protection, no export |
| 15 | Reconnection keeps role and place | Done (ADR 0017, 0024) |
| 16 | Server-enforced turn-taking for conferences | Done (ADR 0001, 0011) |
| 17 | Phone layout, screen kept on, sound unlock | Done in code; not verified on real phones (ADR 0023, 0026) |
| 18 | Nothing stored by default | Changed on purpose: names, roles and visits are stored (ADR 0030); the conversation is not |
| 19 | Usable on slow or high-latency links | Partial: first visit 53 KB, tools-first progress bar, link-quality label, stable at a 3.4 s round trip (ADR 0031); no test with packet loss, jitter or a real carrier |
| 20 | Timeouts that adapt to the measured link | Done for the liveness check, the speaker heartbeat and the claim window (ADR 0031); the reconnect window is configurable, not adaptive |
| 21 | A way in for people with voice only and no data (phone dial-in) | Missing |
| 22 | Everyone can see who has a weak link | Done (ADR 0032): green, amber, red icon per person, one bit on change, heartbeat 5 s |
| 23 | A shared visual (whiteboard) for case conferences | Partial: drawing, erase, undo, move, zoom, full screen and live mice work (ADR 0044 to 0050); no shapes, text, images, clear-all or export; drawings saved unencrypted |
| 24 | A voice assistant that is safe to have in a clinical call | Missing as a clinical feature: built and cost-controlled (ADR 0057), but it sends speech or text to third parties with no agreement, no consent and no off switch per meeting |
| 25 | Runs in a container | Done (ADR 0056): non-root, health check, data volume; single instance, no CI |
| 26 | Work under version control and reviewable | Partial: committed and pushed to GitHub (27 commits at the first push, scanned for secrets); no CI, no review step, repository visibility not confirmed here |
| 27 | Reconnection does not leave a person unable to talk | Fixed 2026-12-13: after a reload in an open-microphone meeting the talk button waited forever (a stale audio permission); found by trying it, not by a test |

## Second validation (2026-12-12, after ADRs 0023 to 0030)
Done by running the checks again and by trying the live server, not by reading the plan.

### What was verified, with evidence
| Claim | Evidence |
|-------|----------|
| The floor is enforced by the audio server, not by the page | E2E with a real LiveKit server: a cut or silent participant that forces a publish is denied; closing open-microphone mode revokes everyone |
| Open conversation (full duplex) with a moderator-only switch, hands ordered but never granting the floor | 10 + 5 E2E flows, one with three real clients heard at once |
| A restart does not lose the meeting | E2E that kills and restarts the server with Chrome open: moderator panel, open mode and a raised hand are back in about 3 s; a memory-only server correctly ends the meeting |
| A moderator role cannot be taken by typing a name | Server tests: a stranger on a waiting name gets 4409, a wrong token 4412, a free name gets no role |
| Tokens are not on disk in clear | Test reads every byte of the meeting folder; only SHA-256 hashes are there |
| Meeting files are private | Folder 0700; the files were checked on the live server (and a defect found, below) |
| The page fits any zoom without page scroll | 8 window sizes (zoom 100% to 400%, a phone, a short window), 16 checks |
| Quality bars | 405 unit tests at 100% line coverage, 191 E2E flows, ruff, mypy strict, file and function size limits |

### New findings in this pass
1. **Tokens are in the logs, in clear (verified).** The server log of the live demo contains the creator token and the
   resume tokens (they travel in the WebSocket URL). So does the tunnel's request inspector. Anyone who can read a log
   can take over a moderator or a participant. This got worse with ADR 0030: a resume token now stays valid after the
   grace period, until that person joins again or the meeting ends.
2. **Meeting files had world-readable side files (found and fixed today).** `chat.sqlite-wal` and `-shm` were created
   with mode 0644 while the main file was 0600; the private folder hid it, but a copied or re-permissioned folder
   would not. Now created 0600, with a test.
3. **Creating meetings costs disk and anyone can do it.** One empty meeting is about 192 KB on disk, `POST /meetings` has
   no authentication and no rate limit, and folders are never deleted: a script can fill the disk.
4. **Personal data stays after the meeting ends.** An ended meeting is not restorable, but its folder (names, visit
   times) stays forever; there is no retention period, no delete-on-end option and no encryption at rest.
5. **The tunnel sees the signalling.** ngrok ends TLS, so it sees names, tokens and every message (not the audio, which
   goes through LiveKit). Both are third parties that would need agreements for patient use.
6. **A restart must be planned.** Any meeting open during the restart before persistence existed could not come back
   (the old process saved nothing); I did not confirm what the people on it saw. From now on pages keep retrying only
   about 20 s, so a slower restart sends them to the lobby.
7. **The data folder is relative.** Starting the server from another directory silently uses another folder and the
   meetings seem to vanish. It should be an absolute path in any deployment.
8. **86 changed paths are not committed**, and there is no CI. Medical software needs traceable, reviewed, reproducible
   releases; today a disk failure would lose a day of work and nothing runs the tests on a change.
9. **Still never tried on real phones.** The wake lock, the iOS sound unlock, the phone layout and the talk button
   fixes were checked with emulation and stubs only; for a clinician on a phone this is the biggest unverified area.
10. **Open mode is untuned.** No per-person speaking indicator, bandwidth with many open microphones not measured, echo
    between people in the same room not handled, and the 16 kbps voice profile was chosen for bandwidth, not diagnosis.
11. **`chat.sqlite` is named for a chat that does not exist.** If a chat is added, conversation content becomes health
    data in a file: it needs its own ADR on consent, retention and encryption first.

### What is still missing, in order (for the care-team pilot, Route A)
1. Tokens out of URLs and out of logs (first message on the socket, or a header), and redaction in the access log.
2. Access control: a passcode or accounts, a waiting room, an Origin check and a rate limit on creating meetings.
3. Data rules for `data/`: retention, delete-on-end option, absolute path, encryption at rest, backups, a disk limit.
4. A real-phone test pass (iOS Safari, Android Chrome, mobile data, locked screen) written as a checklist.
5. Commit the work and add CI that runs the unit and E2E suites.
6. Hosting with TLS in a chosen region, vendor agreements (LiveKit, host, logs) and an incident procedure.
7. Consent capture, an emergency notice and a written fallback when the call fails.
Items 1 to 5 are engineering work we can do now; 6 and 7 need decisions and paperwork from the organisation. For poor
connections the first step is the slow-internet list below, whose first four items are small.

## Slow internet: what to do to work where connections are poor (2026-12-12, ADR 0031: items 1 to 4 and the tools-first gate built)
Audio-only push-to-talk is a good starting point for poor connections: no video, silence costs nothing (DTX) and only one
person sends at a time. But we had never measured it on a slow link. Today's measurements, taken with throttled
network profiles and a proxy that delays every packet in both directions:

### Measured
| What | Result | Meaning |
|------|--------|---------|
| First visit to the page | 27 requests, 689 KB, no compression, no cache headers | 0.3 s on a good link, **16 s on slow 3G** (400 kbit/s, 400 ms), **116 s on 2G/EDGE** (50 kbit/s, 800 ms) |
| Where the weight is | `livekit-client` is 626 KB raw (160 KB gzipped), 91% of the page | Text compresses 3.3x: the whole page would be about 212 KB with gzip |
| Signalling cost | One snapshot is 244 B (5 people), 424 B (20), 784 B (50); an event costs everybody 1.2 KB, 8 KB, 38 KB in total | Negligible per person even on 2G; the speaker's heartbeat (1 per second) and the 5 s liveness ping are tiny too |
| Round trip 0.6 s | Join 4 s, press seen by others in 0.3 s, no reconnects | Fine (typical 3G) |
| Round trip 2.0 s | Join 14 s, press seen in 1.1 s, floor kept | Works but slow |
| **Round trip 3.4 s** | Join 24 s, **3 forced reconnects in 30 idle seconds**, a press never reached the others in 40 s | **Broken**: the 3 s pong deadline (ADR 0024) is shorter than the round trip, so a healthy link is declared dead again and again |
| Audio | 16 kbps cap, about 12 kbps received (measured through LiveKit Cloud); nothing while silent | The packet headers are not measured: with 20 ms packets they are estimated at +20 kbps, so the wire cost is nearer 30 kbps while someone talks |

Estimate of data use (not measured): 30 minutes where someone speaks half of the time is about 2.7 MB of audio payload, or
about 6.7 MB with the estimated header overhead, plus about 0.1 MB per hour of liveness pings. Compare it with the
689 KB the page weighs each time it is opened without a cache.

Not measured yet: packet loss and jitter (the proxy only delays), real LiveKit audio over a throttled link, what happens
when the network blocks UDP (LiveKit falls back to TURN over TCP, untested here), battery use on a weak signal, old
phones.

### Measured again after building items 1 to 4 and the tools-first progress bar (same profiles, same proxy)
| What | Before | After |
|------|--------|-------|
| First visit, good link | 689 KB, 27 requests, no compression | **53 KB over the wire** (the 160 KB audio library now waits until a meeting has audio) |
| Slow 3G (400 kbit/s, 400 ms): page usable | 16.2 s (everything at once) | **3.4 s**; all call tools in and the call can start at **7.2 s** |
| 2G/EDGE (50 kbit/s, 800 ms): page usable | 115.8 s | **11.2 s**; call tools in at **37.5 s**, close to the physical minimum for 195 KB at 50 kbit/s (about 31 s) |
| Round trip 3.4 s, a person already connected | 3 forced reconnects in 30 s, a press never arrived in 40 s | **0 reconnects, the press reaches the others in 1.8 s and the floor is kept** |
| Round trip 0.6 s and 2.0 s | worked | still work, same times (press seen in 0.3 s and 1.1 s) |
| Joining over a 3.4 s round trip | 23.9 s | 27.6 s: the tools now download first, on purpose, so the call itself does not wait |
| Link that suddenly gets much slower | dropped again and again | dropped at most once while it learns the new speed (test), then stable |

The progress bar appears when the connection looks slow (data saver, 2g/3g reported by the browser, or the page itself
taking over 2.5 s to arrive); it shows the compressed size that really travels (about 160 KB), keeps the join and create
buttons locked, and unlocks them when the tools are in or if the download fails (with a "Try again" button). Browsers
that do not report the connection type (Safari, Firefox) are caught only by the slow-arrival rule.

Still not measured: a repeat visit on a throttled link (the service worker should make it near zero), packet loss and
jitter, real carriers, UDP blocked, and old phones. Brotli and hashed file names are not done.

### Signal quality shared with the room (ADR 0032, built 2026-12-12)
Each device judges its own link and tells the server one bit, only when it changes; the server turns silence into medium
(after 7.5 s) and bad (after 12.5 s), and the room sees a green, amber or red signal icon on every participant. It
costs nothing while the link is steady: the heartbeat that already exists proves the person is alive, and the room is told
only when a level changes (about 40 bytes). The heartbeat is 26 bytes of payload and roughly 100 to 160 KB an hour with
headers; `PTT_SIGNAL_EVERY=10` halves that for expensive links. This answers "who can I not rely on to hear me" in a
meeting, but it does not improve anyone's link.

### What to do, in order
**First, make it usable (small, mostly ours) — items 1 to 4 are DONE (2026-12-12, ADR 0031); item 2's bundling was replaced by parallel module preload:**
1. **Compress and cache the page.** gzip or brotli for text, `Cache-Control: immutable` with hashed file names:
   689 KB becomes about 212 KB, and a repeat visit costs almost nothing.
2. **Do not ship the audio library up front.** Load `livekit-client` only when the person joins a meeting with audio
   (160 KB gzipped), bundle the 20 small modules into one file (27 requests become about 5), and use system fonts in a
   "lite" mode. Target: under 60 KB gzipped before the audio library. A service worker can keep the app shell for the
   next visit, even offline.
3. **Make every timeout follow the measured link.** Measure the round trip (we already ping) and set the pong deadline to
   at least 4 times the smoothed round trip (up to about 20 s), widen the speaker's heartbeat limit and the claim window by
   the round trip, and let the reconnect window be configurable (15 s is short for a weak link). This removes the
   flapping measured above.
4. **Show the link quality** (round trip, "weak connection: others may hear you late") instead of a false
   "reconnecting", and keep the button state honest while a press is in flight.

**Then make the audio cheaper and tougher (NOT done):**
5. **Longer audio packets (40 to 60 ms)** to cut the header overhead, the biggest cost we have not measured; measure
   the real wire rate first, then change it.
6. **A "low data" profile** (8 to 10 kbps) chosen by the person or by the measured link, with LiveKit's adaptive
   streaming; Opus in-band FEC and loss concealment for lossy links (RED doubles the data, so only when loss is seen).
7. **TURN over TCP on port 443** so restrictive mobile networks and captive proxies still connect; test it on real
   carriers.
8. **Host near the people.** Every round trip to another continent costs 150 to 300 ms before any congestion: pick the
   LiveKit region and the app server region by where the users are, and serve the static files from a CDN.

**Then reach people who have a voice line but no usable data (NOT done):**
9. **Phone dial-in** (LiveKit SIP/PSTN): a person on an ordinary call joins the same room, and the keypad drives the
   floor (for example `*` to request it, as the keypad has no hold). It is the one change that works on a 2G voice-only
   network.
10. **Voice messages (store and forward)** for links that cannot carry real-time audio at all. This changes the product
    (no live floor) and stores speech, so it needs its own ADR on consent and retention before anyone builds it.

**How to keep it from regressing:** turn today's experiments into tests: a page-weight budget (for example 60 KB
gzipped before the audio library), the delay-proxy test at a 3.4 s round trip (must show zero forced reconnects), and a
throttled-profile load test; then try real phones on a weak mobile network with packet loss (Network Link Conditioner
or `tc netem`).

**A clinical caution:** on a weak link the audio may be understandable for a conference but not for a diagnosis. Decide
the minimum link a visit needs, show it to the clinician, and write down the fallback (a normal phone call).

## Third validation (2026-12-13, after ADRs 0031 to 0058)
Same method: run things and try the live system, and say what was not checked.

### What was verified, with evidence
| Claim | Evidence |
|-------|----------|
| Everybody in a meeting draws on the same board and the server keeps the order | Two real Chrome sessions: a stroke by one appears for the other, the eraser and undo clean it for both, the drawing survives a page reload and a server restart; a mutation (removing the broadcast of finished strokes) made the eraser test fail |
| Whether the board is shown survives a restart | Two real meetings, one left on and one off, server restarted: the first came back with the board, the second without; the database column was read directly |
| Only moderators can call the assistant, and the agent is not in the call until then | Live: no agent and no LiveKit room before a call; a participant's call answered `forbidden` and sent nothing; a moderator's call sent the agent in (2.6 s), it received the command and left 5 s later |
| The assistant used to cost minutes with nobody talking | The first design put it in every meeting from creation: about 1000 agent minutes were used with nobody speaking to it. Tokens no longer dispatch it |
| The container runs the app | Built and run here: healthy, page, static files and the entering animation served, a meeting created and its two SQLite files (0600) written into the volume as a non-root user |
| A reload no longer leaves the microphone waiting | Reproduced with a probe in open-microphone mode (waiting forever), fixed (the audio lock forgets a person's grant when they join or resume), and the same probe then showed "Talking" |
| Quality bars | 458 unit tests at 99.85% coverage, ruff and mypy strict clean; the full E2E run had 240 tests: after adapting 6 that the new layout made obsolete, 4 still fail, all four before this work (the logo weighs 558 KB and breaks the page-weight and slow-start budgets, and one glow check) |

### New findings in this pass
1. **The assistant is a privacy problem for care.** Calling it by voice uses the browser's own speech recognition; in Chrome
   that sends the microphone audio to the browser vendor's servers (known behaviour of that browser feature, not verified here).
   The command text then goes to LiveKit Inference, which runs a third-party language model and voice. None of these has an
   agreement, a consent step, a retention rule or a per-meeting off switch. For a conference where a clinician may say a
   patient's name, this must not be on by default.
2. **A drawing is data.** Whiteboard strokes are stored with the author's name, unencrypted, in a file that, like
   `chat.sqlite`, is never deleted. A clinician can draw a patient's name or a lesion on it. The folder rules (retention,
   delete-on-end, encryption) now cover two files, not one.
3. **Billing exposure.** A design mistake multiplied provider minutes by the number of meetings; LiveKit Inference then
   refused the project's calls ("credit quota exhausted"), so the assistant could not answer at all. A care service needs a
   usage ceiling and an alert per vendor, not a surprise.
4. **Version control improved, review did not.** The work is now committed and pushed (finding 8 of the second pass is
   half closed), but there is no CI and nothing stops a failing test from being pushed: this pass pushed with four known
   failures. Medical software needs a gate.
5. **The container fixed the relative data folder** (finding 7 of the second pass) for that way of running; a plain run is
   still relative.
6. **Tokens are still in URLs and logs** (finding 1 of the second pass, unchanged) and the creator token still opens the
   meeting from the tunnel's inspector.
7. **Still never tried on real phones**, now including touch drawing, two-finger move and zoom, the board tab and the new
   one-line header.
8. **The assistant's quality is unmeasured.** It was never heard answering from a real person: the model was refused for
   lack of credits, and the browser recognition was checked only on its text matching, not with a microphone. Its wake word is
   a regular expression over a transcription ("Aimee", "Amy", "Eimi"), which will miss some accents.

## Plan: what I would add (ordered; sizes S under a day, M a few days, L weeks)
The aim is a pilot for Route A (care-team conferences) that a hospital privacy officer could approve, then the extras that make
it worth using. Phases 1 to 3 are the gate: nothing with patient information before they are done.

### Phase 0. Decisions only the organisation can take (no code)
- Route A or B, countries, who is the data controller (question 1 and 2 below).
- Is the voice assistant allowed in clinical meetings at all? My default: **off**, switched on per meeting by the main
  moderator with a visible notice, and never with patient identifiers.
- Which hosting region and which vendors get an agreement (LiveKit, host, speech and language model providers).

### Phase 1. Security and access (engineering, M to L, first)
1. **Tokens out of URLs and logs** (S): send the token in the first WebSocket message; redact the access log. Closes the
   biggest verified hole.
2. **Access control** (M): a passcode per meeting at first, then clinician accounts with SSO or MFA; **a waiting room**
   where a moderator admits people; invitation links that expire; an Origin check; a rate limit and a cap on creating meetings.
3. **Identity on screen** (S): verified names for accounts, a clear "guest" label for the rest, and no joining under a name
   that looks like a verified one.

### Phase 2. Data rules (M)
4. **Retention and delete-on-end** for `chat.sqlite` and `whiteboard.sqlite` together, with a visible "this meeting leaves
   nothing behind" option; a disk and per-meeting size limit.
5. **Encryption at rest** (the container volume on an encrypted disk first; per-file encryption later) and a backup and
   restore procedure that respects deletion.
6. **Audit trail without content** (S): end time per visit, who ended the meeting, who turned the board and the assistant on and
   off, who called the assistant (the fact, not the words); exportable and tamper-evident.

### Phase 3. The assistant, made fit for care (M)
7. **Voice without a third-party browser service**: replace the browser's speech recognition for clinical meetings with an
   on-device model (WebAssembly) or a contracted provider, or keep only the typed call (already built, ADR 0058).
8. **Per-meeting switch, consent line and notice**; an allow-list of commands (summarise the agenda, read back the queue,
   time check) instead of free questions; instructions that forbid clinical advice and ask for no identifiers.
9. **Cost and abuse limits**: a daily cap on calls, an alert on provider credits, and a test that the agent is absent in a
   meeting nobody called it in (the check I ran by hand).
10. **Measure it** with real speakers and accents; add its tests to the suite (the agent code is outside the tests today).

### Phase 4. What makes the conference better (M to L)
11. **Whiteboard**: an image as background (to mark a scan or a photo) with a warning that it is patient data, shapes, text and
    sticky notes, a moderator "clear board", per-person erase rules, a minimap and "back to the start", a PDF or PNG export with a
    header (meeting, date) that goes through the audit trail; and the drawing locked read-only after the meeting.
12. **Conference roles**: presenter, scribe (can keep a note), observer (listen only), interpreter; an agenda and a timer per
    case; a queue that remembers who spoke on which case.
13. **Meeting notes** typed by a scribe and exported (never auto-transcribed unless Phase 0 allows it), with the same retention
    rules.
14. **Scheduling and invitations**: a calendar invite with a link that opens a meeting that exists before it starts.

### Phase 5. Reliability and proof (M)
15. **CI** (S): run lint, types, the 458 unit tests and the E2E suite on every push; fail the push on a red test. Fix the four
    known E2E failures first (shrink the logo; check the glow).
16. **A real-phone test pass** written as a checklist (iOS Safari, Android Chrome, mobile data, locked screen, touch drawing,
    zoom) and run once with people, not emulation.
17. **Production hosting**: the container behind TLS in the chosen region, a health check and alert, structured logs without
    personal data, a runbook, a staging copy. Several instances need meeting state outside the process (a shared store), which is
    the biggest architectural step and should have its own ADR.
18. **Network proof** (the slow-internet list below): packet loss, jitter, TURN over TCP, longer audio packets, phone dial-in.

### Phase 6. Only if Route B is chosen (L)
Full-duplex mode tuned for a 1:1 visit, video, captions and a text chat, patient identity and consent capture, an emergency flow
with location, and a clinical audio profile: a different product on the same media layer, as in the first assessment.

### What I would do first
Week 1: tokens out of URLs, CI that fails on red, shrink the logo so the budgets pass, and turn the assistant **off by
default**. Week 2 to 3: access control and the waiting room, retention and delete-on-end for both files. Then the audit trail,
the real-phone pass, and the whiteboard image background plus export, because that is what a case conference will ask for first.

## Questions to answer before any work
1. Which route, A or B, and in which country or countries (this decides the law that applies)?
2. Who is the data controller, and which vendors process audio or metadata?
3. Is conversation content ever recorded or transcribed?
4. What is the fallback when the service fails during a visit, and who owns that decision?
5. Is the software ever used to support a diagnosis? If so, ask a regulator whether it counts as a medical device.
6. Which regions and which networks (3G, EDGE, satellite, voice-only GSM), and which phones? That decides whether items 1 to 8 are enough or the phone dial-in is needed.
