"""PLACES TOUR: six places built from the kit's vehicles, buildings and props, each with people on its anchors.
A review film for the places that move: the road that scrolls, traffic and a bus, a dial eased up in every room.

    python -m motionkit.render examples/places-tour/film.py --sheet out/places-tour.png
    MK_SIZE=1080x1920 python -m motionkit.render examples/places-tour/film.py --sheet out/places-tour-v.png
    python -m motionkit.render examples/places-tour/film.py --check

Every place, anchor and framing comes from the scene; the film only places its cast and eases each dial.
"""
import os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..')))
from motionkit import core as C, look, style, scenes, figure as F
from motionkit.camera import Camera
from motionkit import transitions as tr

S = style.load('brand.json')
CAM = Camera()
ROAD = scenes.load('road-trip')
CITY = scenes.load('city-street')
CAFE = scenes.load('cowork-cafe')
MEET = scenes.load('meeting-room')
BED_ = scenes.load('on-call-bedroom')
STAGE = scenes.load('keynote-stage')
SHOTS = []


def shot(dur):
    """add the function as the next shot, `dur` seconds long"""
    def put(fn):
        t0 = SHOTS[-1][1] if SHOTS else 0.0
        SHOTS.append((t0, t0 + dur, fn))
        fn.t0 = t0
        return fn
    return put


def standing(ctx, t, who, x, y, h, seed, pose='stand', expr='neutral', yaw=90):
    """one person standing on (x, y), h px tall: the cast's heights keep their ratios"""
    F.person(ctx, x, y, h * F.height_of(who) / F.height_of('pop-sam'), who, pose, yaw=yaw, expr=expr, t=t, seed=seed)


def seated(ctx, t, who, x, y, ph, seed, expr='neutral', yaw=90):
    """one person behind a table: (x, y) is the bottom of the chest, the table hides the rest"""
    h = ph * 1.75
    standing(ctx, t, who, x, y + h * 0.47, h, seed, expr=expr, yaw=yaw)


def travelled(lt):
    """the distance the car has gone: full speed, then it eases to a stop at 3.4 s (one number moves the whole world)"""
    v, t_brake, t_stop = 560.0, 2.0, 3.4
    if lt <= t_brake:
        return v * lt
    u = C.clamp((lt - t_brake) / (t_stop - t_brake))
    return v * t_brake + v * (t_stop - t_brake) * (u - u * u / 2)          # speed falls in a straight line to zero


@shot(4.0)
def road(ctx, t):
    """the road trip: morning to dusk on the open road, then the car eases to a stop and the world stops with it"""
    lt = t - road.t0
    dial = 0.5 * C.smooth(C.lin(lt, 0.2, 3.2))
    o = dict(dist=6000 + travelled(lt), place='town', moving=1 - C.lin(lt, 2.0, 3.4))
    ROAD.back(ctx, t, dial, **o)
    ROAD.front(ctx, t, dial, **o)

CAM.key(0.0, 1.0, C.W / 2, C.H / 2).key(3.9, *ROAD.framings()['medium'])       # frame 1 is already moving


@shot(4.0)
def city(ctx, t):
    """the avenue: two people at the stop as the evening rush builds and their bus pulls in"""
    lt = t - city.t0
    A = CITY.layout()
    dial = 0.25 + 0.7 * C.smooth(C.lin(lt, 0.2, 3.0))
    o = dict(bus=C.out_cubic(C.lin(lt, 0.3, 3.5)), riders=True)
    CITY.back(ctx, t, dial, **o)
    standing(ctx, t, 'pop-iris', *A['walker'], A['person_h'], 2, yaw=70)
    standing(ctx, t, 'pop-bruno', *A['wait'], A['person_h'], 5, yaw=110, expr=F.expr_at([(0, 'neutral'), (3.0, 'happy')], lt))
    CITY.front(ctx, t, dial, **o)

scenes.frame(CAM, city.t0, CITY, 'wide')
CAM.key(city.t0 + 3.9, *CITY.framings()['medium'])


@shot(4.0)
def cafe(ctx, t):
    """the cafe: one freelancer at the laptop while the day goes, the tables fill and the cups pile up"""
    lt = t - cafe.t0
    A = CAFE.layout()
    dial = C.smooth(C.lin(lt, 0.2, 3.4))
    CAFE.back(ctx, t, dial)
    x, top = A['seat']
    h = (A['floor'] - (top - A['person_h'])) / 0.86          # sitting, the hands come to the table top
    standing(ctx, t, 'pop-nana', x, A['floor'], h, 3, pose='sit', expr=F.expr_at([(0, 'neutral'), (0.55, 'deadpan')], dial))
    CAFE.front(ctx, t, dial)

scenes.frame(CAM, cafe.t0, CAFE, 'wide')
CAM.key(cafe.t0 + 3.9, *CAFE.framings()['close'])


@shot(4.0)
def meeting(ctx, t):
    """the meeting: a presenter at the board and two people at the table as the diagram turns to spaghetti"""
    lt = t - meeting.t0
    A = MEET.layout()
    dial = C.smooth(C.lin(lt, 0.2, 3.6))
    MEET.back(ctx, t, dial)
    standing(ctx, t, 'pop-sam', *A['presenter'], A['person_h'], 9, pose=F.act_at('pop-sam', [(0, 'stand'), (2.6, 'shrug')], lt, yaw=70), yaw=70)
    seated(ctx, t, 'pop-iris', *A['seat_2'], A['person_h'], 4, expr=F.expr_at([(0, 'neutral'), (0.45, 'worried')], dial))
    seated(ctx, t, 'pop-bruno', *A['seat_3'], A['person_h'], 6, expr=F.expr_at([(0, 'neutral'), (0.35, 'deadpan')], dial))
    MEET.front(ctx, t, dial)

scenes.frame(CAM, meeting.t0, MEET, 'wide')
CAM.key(meeting.t0 + 3.9, 1.08, C.W / 2, C.H * 0.47)


@shot(4.0)
def page(ctx, t):
    """the bedroom at three: someone asleep, then the phone lights the whole room"""
    lt = t - page.t0
    dial = C.smooth(C.lin(lt, 1.2, 1.9))
    BED_.back(ctx, t, dial)
    BED_.front(ctx, t, dial)

scenes.frame(CAM, page.t0, BED_, 'wide')
CAM.key(page.t0 + 1.2, *BED_.framings()['wide']).key(page.t0 + 3.9, *BED_.framings()['close'])


@shot(4.0)
def keynote(ctx, t):
    """the keynote: a dim hall, then the full light show behind one presenter"""
    lt = t - keynote.t0
    A = STAGE.layout()
    dial = C.smooth(C.lin(lt, 0.6, 2.6))
    STAGE.back(ctx, t, dial)
    standing(ctx, t, 'pop-nana', *A['presenter'], A['person_h'], 8, pose=F.act_at('pop-nana', [(0, 'stand'), (2.4, 'cheer')], lt))
    STAGE.front(ctx, t, dial)

scenes.frame(CAM, keynote.t0, STAGE, 'wide')
CAM.key(keynote.t0 + 3.9, *STAGE.framings()['close'])
DUR = SHOTS[-1][1]
# the camera rushes into the shop window on the avenue and lands in the cafe (a film over 20 s has a designed seam)
SEAMS = {cafe.t0: tr.push(x=560, y=540)}

BED = dict(mood='warm')             # a quiet music bed made in code: every demo has one (docs/RULES.md)
