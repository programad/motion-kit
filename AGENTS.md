# Rules for every agent in this repo

This file is read by any agent (Claude, ChatGPT, Codex, others). The full working rules are in `CLAUDE.md`; read them too.

## Making a video (any agent)
- Follow `.claude/skills/make-video/SKILL.md` step by step. It is plain Markdown, written for any agent, not only
  Claude Code; where it names a Claude tool, use your own equivalent.
- Before the storyboard read `docs/CRAFT.md` (and `docs/craft-example.md` once). The storyboard is
  `films/<slug>/storyboard.csv` and must pass `python -m motionkit.storyboard`.
- Two outside reviews per film, with the brief in `docs/REVIEW.md`: a sub-agent if your tool has one, else a new
  session. A self-review is the last resort and is reported as one.
- Gaps the film finds in the kit go in `films/<slug>/kit-notes.md` and, after approval, into the kit or a proposal.

## Agent log (read it first, write it last)
- Before you start any work here, read `AGENT_LOG.md` (newest entry first) to learn what the last agents did and what they left to do.
- When you stop, add one entry at the top: date and time (Brasília, UTC−3), who you are (tool and model), what you did, where things stand now, and what comes next. Link commits, files, issues or pages instead of repeating them. A few lines is enough.
- Every agent writes it, whatever tool it runs in (Claude, ChatGPT, Codex, others), and also when the work happened outside the repo (an upload, a Drive move, a schedule). Never put a key, a password or private contact details in it.
