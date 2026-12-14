# 0073 - Polls with secret votes

- Status: accepted
- Date: 2026-12-14

## Context
José asked for polls. A moderator taps a button, a pop-up takes a question and as many options as they want, and on sending the spotlight becomes a live bar chart for everybody. The moderator can close the poll and write another, and decides whether people may change their vote. The counts and the total are shown. Votes are private: each person sees what they voted, and nobody else, the moderator included, can know it. A poll can share the main panel with a shared screen, as the whiteboard does. Polls are saved in `chat.sqlite`.

## Decision
- **One poll at a time** per meeting, up to 20 per meeting, 2 to 12 options of at most 80 characters and a question of at most 160. Opening a poll replaces the last one. States: *open* (takes votes), *closed* (no more votes, the result stays on screen) and *hidden* (not shown). The moderator's buttons are Close voting, then New poll or Hide the poll. Only moderators can open, close or hide (`poll_relay.py`).
- **Everybody is told the counts, never the votes.** The snapshot carries `poll`: id, question, options, `allow_change`, status, counts and total. Each vote broadcasts the new counts at once, so the chart moves in real time.
- **Secret ballot, in the protocol and on disk.** A vote is sent with a *ballot*: a random secret that only that browser keeps. The server stores two things that cannot be joined: the hash of the ballot with the chosen option (`poll_ballots`) and the hash of the poll and the name, to say that person has voted (`poll_voters`). Both tables are `WITHOUT ROWID`, so not even the insertion order, which could pair them, is kept. The file therefore cannot say who voted for what, not even to whoever runs the server. The only record of a person's choice is their own browser (`localStorage`), where they see it highlighted. After a reload on the same device it is still there; on another device the page says "you have voted" without the option.
- **Changing a vote** needs `allow_change` and the ballot: the browser sends the same ballot with the new option and the server moves the count. Without the ballot nobody can change a vote that is not theirs.
- **Where it shows.** The poll ends above the people's cards, never under them: the page measures the tallest card at the bottom left (`--cards`, `roster.js`) and the poll's bottom edge is that height above the call buttons (a first version let the cards sit over its lower part, which was a design error). The poll takes the main panel like a shared screen does and the whiteboard steps aside while it is open. With a shared screen too, the poll is on the left and the screen on the right, with the draggable line of ADR 0072, and the right panel is hidden. On a phone a Poll tab appears and opens on it.
- **Saved**: tables `polls`, `poll_ballots` and `poll_voters` in `chat.sqlite`, created if missing, so meetings saved before polls open unchanged. The newest poll, with its counts, comes back after a restart.

## Consequences
- A poll with one voter or very few reveals what they voted by arithmetic (the counts after their vote); that is true of every anonymous poll. A moderator can also guess from timing by watching the counts move while a single person is known to be voting.
- The server sees who sends which ballot for an instant while it handles the vote; it does not keep the pair, and does not log votes, but a modified server could. The guarantee is that the data kept and sent says nothing, not that a hostile operator cannot cheat.
- A voter who clears their browser data loses the highlight and the right to change their vote; the server still knows they have voted.
- A poll left open when somebody is away is still open: there is no timer.
- Checked live in Chrome with three people: the dialog, voting, counts on every page, the highlight only on the voter's own page, changing a vote when allowed and not when not, closing, hiding, a second poll, the split with a shared screen and its draggable line, the tab on an iPhone profile, and a dump of the poll tables with no names. Not checked: a real phone, a screen reader, and a long poll with twelve options.
- A moderator's own page has no way to see how people voted: only the counts, like everybody's.
