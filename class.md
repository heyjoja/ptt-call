# class.md — What would ptt-call need to be used for classes?

**Date:** 2026-12-15 · **Status:** assessment (ADR 0125, proposed) · **Not legal advice:** rules for minors and student data
differ by country; confirm with a lawyer before real students use it.

## Verdict
**It fits better than most uses.** A class is "one person talks, the others raise a hand", which is what the floor, the hand
queue and the moderator role already do. Whiteboard, shared screen, polls, notes, recording and a transcript are all there.
What is missing is everything that makes a class *repeat*: who came, who is in which group, and what happens to the material
afterwards.

## What already fits
| Class need | Exists today |
|------------|--------------|
| Teacher speaks, students ask | Push-to-talk with a queue and "give floor"; or open mode when the discussion starts (ADR 0124) |
| Board and slides | Shared whiteboard with shapes, text and export; screen sharing; both side by side (ADR 0068, 0071) |
| Quick check of understanding | Polls with secret votes (ADR 0073) |
| Notes for the class | Shared notes, PDF with a fact sheet of who came (ADR 0074, 0087) |
| Record and transcript | Audio per microphone saved in S3, transcript after the call (ADR 0084, 0089) |
| Co-teachers | Several moderators |
| Phones, Spanish and English | Yes (ADR 0023, 0035) |

## What I would add, in order
1. **Attendance.** Today names are typed freely and nobody is verified. Add a per-class roster (a list or a CSV import), join and
   leave times per person, and an attendance export (CSV). The fact sheet already knows who came; it does not know *when*.
2. **A class that survives.** A meeting is forgotten when it ends and its folder is deleted (ADR 0087). A class needs a
   permanent code and link, a schedule (an `.ics` file), and its recordings, notes and board kept between sessions.
3. **Breakout groups.** Teacher splits students into small rooms for group work, visits them, and calls everyone back with a
   timer. Technically this is several LiveKit rooms under one class; it is the biggest feature on this list.
4. **A quiz mode for polls.** Keep the secret-vote poll, and add one with a correct answer, a score per student (visible only to
   the teacher) and a short results table. Never mix the two: the secret poll must stay secret (ADR 0073).
5. **Questions in writing.** A text channel where students type questions, vote them up, and the teacher answers them in order.
   Shy students and big classes need it; the voice queue does not scale past a dozen hands.
6. **Live captions.** The transcript is after the fact (ADR 0089). Accessibility and second-language students need captions
   during the class; this is a paid speech-to-text stream, so it needs its own budget rule like Aimee's (ADR 0067).
7. **Big-class mode.** 30 to 300 students: they receive only the teacher (voice, screen, board), their own camera is optional, and
   the card row becomes a count plus a searchable list (ADR 0079 started this).
8. **A recording students can watch.** Today the audio is saved per microphone for the owner. Add one mixed recording with the
   screen and board, served to enrolled students only.
9. **Aimee as a teaching assistant, carefully.** Teacher-only calls stay (ADR 0057). A student-facing version (explain a term,
   read an answer aloud) needs a per-student call budget and an ADR, because rule 2 of ADR 0067 says any change that makes a call
   cost more needs the owner's approval.

## Blockers before any real class
- **Minors and student data.** Names, photos (snapshots, ADR 0063) and recordings of children are regulated almost everywhere
  (FERPA, COPPA, GDPR for children, local equivalents). Needs consent, a retention period and a delete button, not only
  "delete a folder".
- **Accounts.** No login today: anyone with the link can enter. A class needs at least a class password or a per-student link, a
  waiting room, and a way to remove someone and keep them out.
- **Cost at scale.** LiveKit bills WebRTC minutes per connected person (ADR 0088): 100 students for an hour is 6000 participant
  minutes per class. Price it before promising it.

## Smallest first step
Join and leave times plus an attendance CSV, and a permanent class link. Both are small, need no new vendor, and a teacher feels
them in the first week.

## Not checked
No teacher or student has used it. The order above is my judgement, not their feedback.
