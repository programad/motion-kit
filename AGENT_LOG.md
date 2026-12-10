# Agent log

Newest entry first. Every agent reads this before starting and adds an entry when it stops (rule in `AGENTS.md` and `CLAUDE.md`).

Entry format:

```text
## YYYY-MM-DD HH:MM (Brasília) · tool and model · short title
- Did: what changed, with links
- State: where things stand now
- Next: what is left, and who decides
```

## 2026-12-10 11:45 (Brasília) · Claude Opus 5.5 · Creativity checks: storyboard check, pace report, outside review
- Did: `motionkit/storyboard.py` checks `storyboard.csv` (pace, neighbours that differ, prop, verb and hits in every shot, a running object that grows, three ideas per line, kinds of seam); `motionkit/pace.py` lists stretches of a film where nothing lands for 5 s; `docs/REVIEW.md` is the brief for a reviewer that did not write the film (score out of 30, bar 22, twice per film); `docs/craft-example.md` with `docs/example-storyboard.csv` walks one invented song through it, with two real review rounds (21 then 22 of 30); CRAFT gained the ideas round, one running object in one place, and "when the kit falls short" (`kit-notes.md`); the make-video skill, README, AGENTS.md and CLAUDE.md follow, and AGENTS.md tells any agent to use the skill.
- State: on main. Every example passes the storyboard check only once it has a storyboard; the old examples have none. The pace report on the existing examples finds 1 to 2 quiet stretches each.
- Next: test the skill end to end on a new film with a non-Claude agent; build the props the example's reviewer listed (overtime timer, calendar invite, deploy line, split screen).

## 2026-12-10 10:55 (Brasília) · Claude Opus 5.5 · Flat by default, craft guide, flat-vector ready
- Did: a two-minute Christmas music video made with the kit led to: flat as the default look (no offset drop shadow; it stays an opt-in of sticker and midnight-pop), `lyrics.Block(style='band')` so lyrics read on a solid strip without a shadow, `docs/CRAFT.md` (story, scene variety, what goes in a shot, effects, checks) linked from the make-video skill, the README prompt and `CLAUDE.md`, new rules in `docs/RULES.md` (lyric columns, the common pops and their fixes, awnings above heads, trucks parked beside doors), and `styles/flat-vector` promoted to ready with its tokens, fonts and preview.
- State: on main, `tools/check_history.py` clean. The film itself is not in the repo.
- Next: harvest the film's reusable places into the recipe scenes they match (doorstep, living-room, shop-shelf, street-car, ai-mascot-room); synthwave-80s and future-interface are the suggested next styles.

## 2026-12-10 08:00 (Brasília) · earlier agents · Transitions, file checks, demo site, catalog
- Did (from the commit log): transitions centred on bar lines, forensic checks on the rendered file, a GitHub Pages demo site, a video catalog (`docs/VIDEOS.md`), and a series of figure fixes (hats, collars, sashes, shoulders, poses) on 9 Dec.
