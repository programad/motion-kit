# Rules for every agent in this repo

<!-- shared-main:v1 -->
## Shared main

- Codex and Claude use the primary `main` checkout. Verify the owner, live tip, local changes, stashes and active claims first. Fast-forward only when safe. No feature branches, worktrees or PRs.
- Read the latest relevant handoff in [AGENT_LOG.md](AGENT_LOG.md). Reserve paths before editing. One writer per path, one integrator per checkout. On the shared Mac use `python3 ~/dev/codex-work/agent-ledger/ledger.py list` and `claim` from the root. If unavailable or in another clone, confirm the assignment with the coordinator before writing.
- Record task or issue, agent, UTC time, base, paths, type, priority and status. At handoff give checks, result and next step. Block on overlap or a changed base. Never take over a stale claim. A local claim cannot lock other clones.
- Recheck the diff and index before integration. Preserve others' edits. Use explicit paths for any authorized commit. Keep CI, board changes and releases manual. No automatic triggers, spending or implied push or deploy permission.
<!-- /shared-main -->

This file is read by any agent (Claude, ChatGPT, Codex, others). Use the applicable rules in `CLAUDE.md` for the work at hand. Preserve its review, production and approval gates.

## Making a video (any agent)
- Use `.claude/skills/make-video/SKILL.md` for the relevant production stages and required milestones. It is plain Markdown, written for any agent, not only
  Claude Code; where it names a Claude tool, use your own equivalent.
- Before the storyboard read `docs/CRAFT.md` (and `docs/craft-example.md` once). The storyboard is
  `films/<slug>/storyboard.csv` and must pass `python -m motionkit.storyboard`.
- Two outside reviews per film, with the brief in `docs/REVIEW.md`: a sub-agent if your tool has one, else a new
  session. A self-review is the last resort and is reported as one.
- Gaps the film finds in the kit go in `films/<slug>/kit-notes.md` and, after approval, into the kit or a proposal.

## Git
- **Main only, for every agent (owner, 14 Dec 2026: "We should not have branches. We should just use main.")**: Claude, Codex, ChatGPT and any other agent commit and push to `main` only. Never create or push another branch, a draft PR or a transport branch; if a push is rejected, fetch and rebase onto `main`. Old branches were saved as bundles in the Motion Studio project folder (`branch-patches/`) and deleted.
- Commit as `Claude <noreply@anthropic.com>` (or your own tool's no-reply identity), never a person's name or email: this repo is public.

## Agent handoff
- Check the newest relevant entries in `AGENT_LOG.md` for handoffs and concurrent work. Expand the search only when needed.
- When you stop, add one entry at the top: date and time (Brasília, UTC−3), who you are (tool and model), what you did, where things stand now, and what comes next. Link commits, files, issues or pages instead of repeating them. A few lines is enough.
- Every agent writes it, whatever tool it runs in (Claude, ChatGPT, Codex, others), and also when the work happened outside the repo (an upload, a Drive move, a schedule). Never put a key, a password or private contact details in it.
