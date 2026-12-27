"""Plan one shot in whole frames without changing a film or its READS checks.

See docs/READ-PLANNING.md for a linked edit with two locked reveals.
"""
from dataclasses import dataclass


@dataclass(frozen=True)
class Read:
    """An ordered beat, fixed unless given an inclusive window of possible starts."""

    start: int
    hold: int
    window: tuple[int, int] | None = None
    link: str | None = None


@dataclass(frozen=True)
class Plan:
    """Legal starts, total frames moved, and whether that cost is proven minimal."""

    starts: tuple[int, ...]
    movement: int
    optimal: bool


def _offsets(reads, cut):
    """Intersect the legal offsets of linked beats and enforce separation."""
    groups, low, high = [], {}, {}
    for i, beat in enumerate(reads):
        if not isinstance(beat, Read):
            raise TypeError(f"Read {i} needs a Read object")
        if type(beat.start) is not int or not 0 <= beat.start < cut:
            raise ValueError(f"Read {i} must start on a frame before the cut")
        if type(beat.hold) is not int or beat.hold < 1:
            raise ValueError(f"Read {i} needs a positive whole-frame hold")
        if beat.link is not None and (not isinstance(beat.link, str) or not beat.link.strip()):
            raise ValueError(f"Read {i} needs a nonempty link name")
        window = beat.window if beat.window is not None else (beat.start, beat.start)
        if (not isinstance(window, tuple) or len(window) != 2
                or any(type(t) is not int for t in window)
                or not 0 <= window[0] <= window[1] < cut):
            raise ValueError(f"Read {i} needs an inclusive pair of start frames inside the shot")
        group = beat.link if beat.link is not None else i
        groups.append(group)
        lo = window[0] - beat.start
        hi = min(window[1], cut - beat.hold) - beat.start
        low[group] = max(low.get(group, lo), lo)
        high[group] = min(high.get(group, hi), hi)
    if any(low[g] > high[g] for g in low):
        return None

    # Adjacent beats impose offset[right] >= offset[left] + overlap.
    # A link can point back to a previous group. Tighten both endpoints
    # until stable. A change on pass G implies an impossible positive cycle.
    gaps = [(groups[i], groups[i + 1], a.start + a.hold - b.start)
            for i, (a, b) in enumerate(zip(reads, reads[1:]))]
    for _ in range(len(low)):
        changed = False
        for left, right, overlap in gaps:
            if low[left] + overlap > low[right]:
                low[right] = low[left] + overlap
                changed = True
            if high[right] - overlap < high[left]:
                high[left] = high[right] - overlap
                changed = True
            if low[left] > high[left] or low[right] > high[right]:
                return None
        if not changed:
            return groups, low, high
    return None


def suggest(reads, cut: int, *, budget: int = 32_768) -> Plan | None:
    """Suggest ordered starts at minimum total movement, or None if no plan fits.

    The cut is exclusive. Equal link names force the same shift. A window
    allows a read to move and may also exclude its current start. All times
    use zero-based frames within a single shot. The search budget counts
    candidate extensions, after a separate exact feasibility check. If the
    budget runs out, the returned plan is legal with optimal set to False.
    """
    if type(cut) is not int or cut < 1:
        raise ValueError("The cut must be a positive whole frame")
    if type(budget) is not int or budget < 0:
        raise ValueError("The search budget must be a nonnegative integer")
    reads = tuple(reads)
    if not reads:
        return Plan((), 0, True)
    bounds = _offsets(reads, cut)
    if bounds is None:
        return None
    groups, low, high = bounds

    def arrange(offsets):
        starts = tuple(b.start + offsets[g] for b, g in zip(reads, groups))
        return sum(abs(offsets[g]) for g in groups), starts

    # If the closest shifts fit together they attain the per-read lower bound.
    nearest = {g: max(low[g], min(0, high[g])) for g in low}
    movement, starts = arrange(nearest)
    if all(t + b.hold <= u for t, b, u in zip(starts, reads, starts[1:])):
        return Plan(starts, movement, True)

    # The lower and upper bounds each form a complete legal schedule.
    fallback, legal = min(arrange(low), arrange(high))
    last = {g: i for i, g in enumerate(groups)}
    # Two prefixes with the same end and remaining links have the same
    # possible futures. Keep the cheaper one, then the earlier one on ties.
    states = {(0, ()): (0, ())}
    for i, (beat, group) in enumerate(zip(reads, groups)):
        following = {}
        for (end, pending), (cost, prefix) in states.items():
            active = dict(pending)
            first = max(low[group], end - beat.start)
            choices = (active[group],) if group in active else range(first, high[group] + 1)
            for shift in choices:
                if budget == 0:
                    return Plan(legal, fallback, False)
                budget -= 1
                if shift < first or cost + abs(shift) > fallback:
                    continue
                if last[group] > i:
                    active[group] = shift
                else:
                    active.pop(group, None)
                start = beat.start + shift
                key = start + beat.hold, tuple(active.items())
                candidate = cost + abs(shift), prefix + (start,)
                if key not in following or candidate < following[key]:
                    following[key] = candidate
        states = following
    movement, starts = min(states.values())
    return Plan(starts, movement, True)
