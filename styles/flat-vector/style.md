---
name: Flat vector
status: recipe
good_for: clean corporate explainers, onboarding
mood: clear, modern, quiet
---
No outline, no shadow, geometric shapes, generous space, one accent colour that points at what matters.

- **Tokens**: white or light grey `bg`, a dark text colour, one brand primary, two soft supporting tints. Fonts,
  for example Inter or Poppins. `outline: 0`, `shadow: [0, 0]`, `pattern: none`, `grain: 0`.
- **Manner**: `motionkit/look.py` already draws it with outlines and shadows off; add simple gradients only if
  the brand has them.
- **Finish**: none.
- **Motion**: clean `out_cubic`, small overshoot at most; shapes morph and slide rather than pop.
