# Exploded views

Use the existing Motion Kit Python environment. The widget works offline with the kit’s normal Cairo renderer, brand colours and fonts. Bring drawings you own or have permission to use. No extra package, account or service is needed.

## Place the parts

Pass a list of `widgets.ExplodedPart` objects to `widgets.exploded`. Put the pieces that need to clear space first in the list. Depth controls painting separately. Larger depths appear in front, and list order breaks equal-depth ties.

Each drawing receives a context centred on the part and a travel value from zero to one. The rest and apart points use the current drawing coordinates. An optional arc offsets the midpoint of that path. The callback can use travel to draw the reverse face, show an interior or extend a spring.

```python
from motionkit import core as C, widgets


def cover(ctx, travel):
    ctx.rotate(-0.15 * travel)
    C.rect(ctx, -65, -20, 130, 40, widgets.S().col('primary'))
    return widgets.anchor(ctx, 55, 0)


def base(ctx, travel):
    C.rect(ctx, -62, -12, 124, 24, widgets.S().ink)


def detail(ctx, k):
    parts = [
        widgets.ExplodedPart(cover, (600, 482), (600, 330), depth=1, arc=(35, 0),
                             label='Cover', box=(780, 300, 160, 60)),
        widgets.ExplodedPart(base, (600, 514), (600, 630), depth=0,
                             label='Base', box=(780, 600, 160, 60)),
    ]
    return widgets.exploded(ctx, parts, k)
```

## Control the timing

Drive `k` from zero to one, hold it while the viewer reads, then take it back to zero. A slow section is simply a longer interval on this local clock. Other layers and audio keep their timing. Set `stagger` to the share of the motion between the first and last starts. The default is 0.48. Zero moves every part together. One part always gets the whole interval.

## Check a shot

The function returns an ordered list of positions and eased travel values for inspection. For predictable seeking, draw each part from its travel value alone. The label uses a fixed screen box in design pixels, even through a camera move. The leader follows the returned screen anchor or the part centre. Give each label room, especially on a phone. The widget does not infer the outline of a drawing, avoid collisions or choose a safe label column.

Inspect the rest, half-open, fully open and reassembled states at the delivery size. Check the frames between them for crossed leaders and overlapping pieces. The last pose matches the first when the same drawings and other scene inputs are used.
