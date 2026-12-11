---
name: LED board
status: built
good_for: sports and scores, countdowns, concerts, departures and arrivals, a big announcement
mood: stadium, night, loud and bright
brand: styles/led-board/brand.json
preview: docs/img/style-led-board.jpg
---
A wall of round lamps on black: every cell is one lamp lit in its colour, and the bright ones bloom.

- **Palette**: pure signal colours on black: red `primary`, cyan `secondary`, yellow `accent`, amber `soft`. Dark fills simply go out.
- **Line**: the default drawing, no outline; the finish `led` (`cell` 14: 137 by 77 lamps) then `glow`.
- **Type**: Press Start 2P for display, Silkscreen Bold for text (both OFL): pixel faces sit on the lamp grid.
- **Texture**: the lamp grid and bloom; no grain.
- **Motion**: scroll it: words run sideways like a ticker (`core.on_steps` so they jump a lamp at a time), numbers flip, whole-board flashes on the beat.
- **Watch for**: only large type; mid-dark colours read as off. Flashing the whole board more than three times a second is unpleasant: do not.
