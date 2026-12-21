"""River Post: one red-scarfed courier and one parcel, compared across five new kit capabilities."""
import math
from pathlib import Path

import cairo
import numpy as np

from motionkit import camera, core as C, craftlooks as L, finish, style, transitions

ROOT = Path(__file__).resolve().parents[2]
BRANDS = {s: style.load(str(ROOT/'styles'/s/'brand.json')) for s in
          ('pixel-art', 'glass-ui', 'editorial-chart', 'paper-diorama')}
DUR = 18.0
FADES = (0.5, 0.4)      # the fade to black is short: the last words land late
CAM = camera.Camera().project_on_hit(16.2, ry=.24, rx=-.09, dur=1.2)
BED = dict(mood='cozy', bpm=100, seed=81)
CUES = [(0.15,'blip'),(1.45,'tick'),(4.32,'whoosh'),(6.08,'blip'),
        (8.2,'tick'),(10.1,'ding'),(12.18,'whoosh'),(14.64,'pop'),(16.2,'thud')]
SEAMS = {12: transitions.iris(.48,ring=None)}
FORENSICS = [(0.07,2.27,'10 fps integer-pixel sprite steps are deliberate frame holds'),
             (2.34,2.4,'explicit snap from console picture to four-color handheld mode')]
HOLDS = [(8.0, 12.0, 'the desk holds the comparison while the line draws for reading'), (16.0, 18.0, 'the delivery stamp holds long enough to read')]
LCD = tuple(C.hexc(v) for v in ('#142617', '#344F29', '#788A48', '#BDC782'))
ROUTES = (('Road', (8, 11, 15, 19, 19)), ('Ferry', (6, 9, 10, 11, 11)))


def _rect(ctx, x, y, w, h, col):
    ctx.rectangle(x, y, w, h)
    C.fill(ctx, col)


def _polygon(ctx, points, color):
    ctx.new_path()
    C.poly(ctx, points)
    C.fill(ctx, color)


def _words(ctx, value, x, y, size, color, face='text', align='l'):
    C.text(ctx, value, x, y, size, color, face, align=align)


def _paper_path(points):
    return lambda c: C.poly(c, points)


def _parcel(ctx, x, y, s, b):
    _rect(ctx, x, y, s, s*.77, b.accent)
    _rect(ctx, x+s*.42, y, s*.16, s*.77, b.paper)
    _rect(ctx, x+s*.12, y+s*.22, s*.23, s*.16, b.ink)


def _sprite(ctx, x, y, phase, b):
    # Fixed silhouette: cap, scarf, satchel, parcel. Only the two walking legs swap.
    rows = ('....KKKK....','...KKKKKKK..','...KSSSSK...','...KSKSSK...','....SSSSK...',
            '..RRRRRR....','...KKTTKK...','..KKTTTAAYY.','..KKTTTAAYY.','...KTTTTKYY.',
            '....KKKK....')
    pal = dict(K=b.ink, S=b.skin, R=b.primary, T=b.secondary, A=b.paper, Y=b.accent)
    for j, row in enumerate(rows):
        for i, cell in enumerate(row):
            if cell != '.':
                _rect(ctx, x+i*3, y+j*3, 3, 3, pal[cell])
    for dx in ((4, 7), (3, 8), (4, 7), (5, 6))[phase % 4]:
        _rect(ctx, x+dx*3, y+33, 5, 6, b.ink)


def _pixels(ctx, t):
    b = style.use(BRANDS['pixel-art'])
    local = t % 4.0
    if local < 1.1:
        title = 'RIVER POST'
    elif local < 2.35:
        title = 'ROAD AHEAD CLOSED'
    else:
        title = 'FERRY?'
    step = int(local*10)
    def draw(p, w, h):
        _rect(p, 0, 0, w, h, b.bg)
        for j, color in enumerate((b.wall, b.soft, b.sky)):
            _rect(p, 0, 23+j*25, w, 25, color)
            for x in range(j%2, w, 2):
                _rect(p, x, 22+j*25, 1, 1, color)
        for j, col in enumerate((b.wall, b.secondary, b.floor)):
            stride = 80-j*8
            off = (step*(j+1)) % stride
            for x in range(-stride-off, w+stride, stride):
                start = 76+j*12
                _polygon(p, [(x,135),(x+8,start+14),(x+25,start),(x+39,start+19),
                             (x+53,start+14),(x+stride,135)], col)
        _rect(p, 0, 129, w, 51, b.ink)
        _rect(p, 0, 133, w, 17, b.wood)
        for x in range(-10, w, 16):
            _rect(p, x-(step%16), 147, 9, 2, b.accent)
        _sprite(p, 87+min(step, 24)*3, 92, step, b)
        _rect(p, 238, 91, 3, 43, b.ink)
        _rect(p, 224, 91, 56, 20, b.paper)
        _words(p, 'CLOSED', 231, 104, 8, b.ink, 'display')
        if local < 1.1:
            _words(p, title, 24, 29, 14, b.paper, 'display')
        else:
            L.dialog_box(p, (13,150,294,25), title, (local-(1.1 if local<2.35 else 2.35))*2, local, b.ink, b.paper, 8)
        _words(p, '01 / DISPATCH', 305, 19, 7, b.paper, 'mono', 'r')
    L.native_layer(ctx, draw)


def _frost(ctx, t):
    b = style.use(BRANDS['glass-ui'])
    u = t-4
    _rect(ctx, 0, 0, C.W, C.H, b.bg)
    for i, col in enumerate((b.primary, b.secondary, b.accent)):
        x = 330+i*650+160*math.sin(u*.65+i)
        y = 470+240*math.cos(i+u*.75)
        g = cairo.RadialGradient(x,y,15,x,y,450)
        g.add_color_stop_rgba(0, *col[:3], .9)
        g.add_color_stop_rgba(1, *col[:3], 0)
        ctx.set_source(g)
        ctx.paint()
    for j in range(6):
        y = 230+j*117
        C.line(ctx, [(0,y),(900,y-100),(C.W,y+38)], C.alpha(b.paper, .11), 3)
    _words(ctx, '02 / TIDE DESK / ROUTE SCAN', 140, 165, 40, b.paper, 'mono')
    slide = (1-C.out_cubic(C.clamp(u/.85)))*100
    panel = (185, 252+slide, 1035, 567)
    L.glass_panel(ctx, panel, 52, 23, (.09,.12,.27,.52))
    _words(ctx, 'Find a way across', 246, 400+slide, 64, b.paper, 'display')
    _words(ctx, 'ROAD', 262, 532+slide, 34, b.paper, 'mono')
    _words(ctx, 'CLOSED', 1100, 532+slide, 32, b.paper, 'mono', 'r')
    _words(ctx, 'FERRY', 262, 654+slide, 34, b.paper, 'mono')
    _words(ctx, 'BOARDING', 1100, 654+slide, 32, b.paper, 'mono', 'r')
    C.line(ctx, [(260,568+slide),(1120,568+slide)], C.alpha(b.paper,.35), 2)
    L.glass_panel(ctx, (1300, 355-slide, 415, 340), 48, 16, (.15,.19,.29,.48), seed=2)
    _parcel(ctx, 1460, 470-slide, 100, b)
    _words(ctx, 'ONE PARCEL', 1505, 635-slide, 31, b.paper, 'mono', 'c')


def _icon(ctx, x, y, s, color):
    C.poly(ctx, [(x,y+s*.39),(x+s*.48,y+s*.08),(x+s*.93,y+s*.37),
                 (x+s*.93,y+s*.81),(x+s*.48,y+s),(x,y+s*.78)])
    C.fill(ctx, color)


def _editorial(ctx, t):
    b = style.use(BRANDS['editorial-chart'])
    u = t-8
    _rect(ctx,0,0,C.W,C.H,b.bg)
    _words(ctx,'THE RIVER REGISTER',145,150,37,b.ink,'mono')
    C.line(ctx,[(145,181),(1775,181)],b.ink,3)
    _words(ctx,'The ferry wins the crossing',145,320,84,b.ink,'display')
    _words(ctx,'Minutes from the depot  /  illustrative measurements',153,405,45,b.ink,'text-medium')
    k = C.smooth(C.clamp(u/1.95))
    box = 205,485,950,264
    L.editorial_chart(ctx, box, ROUTES, 'fictional River Post dispatch', k, 20, b.ink,b.muted,b.primary)
    if u >= 1.98:
        end = (205+950-100-max(C.text_w(n,24) for n,_ in ROUTES), 485+264*(1-11/20))
        L.annotate(ctx,end,'Ferry levels off',(-151,-43),b.primary)
    _words(ctx,'FINAL CHECKPOINT',1240,488,26,b.ink,'mono')
    L.pictogram_rows(ctx,(1240,536,515,135),[(n,float(v[-1])) for n,v in ROUTES],4,_icon,b.primary,b.ink,28)
    _words(ctx,'1 parcel symbol = 4 minutes',1240,721,24,b.ink,'text-medium')
    _words(ctx,'03 / ROUTE DECISION',146,946,29,b.ink,'mono')


def _paper(ctx,t):
    b = style.use(BRANDS['paper-diorama'])
    u = t-12
    _rect(ctx,0,0,C.W,C.H,b.night)
    g=cairo.RadialGradient(1180,335,15,1180,335,840)
    g.add_color_stop_rgba(0,*b.glow[:3],.85)
    g.add_color_stop_rgba(1,*b.night[:3],0)
    ctx.set_source(g);ctx.paint()
    L.paper_layer(ctx,_paper_path([(-150,690),(200,488),(420,535),(675,374),(937,584),(1220,465),
        (1510,575),(2050,441),(2050,1100),(-150,1100)]),b.wall,22,seed=11)
    L.paper_layer(ctx,_paper_path([(-100,767),(190,675),(456,756),(771,612),(1130,763),(1520,654),
        (2020,782),(2020,1110),(-100,1110)]),b.secondary,30,True,seed=12)
    x=575+560*C.inout(C.clamp(u/3.55))
    y=723+12*math.sin(u*3)
    with C.at(ctx,x,y,rot=.06*math.sin(u*3)):
        L.paper_layer(ctx,_paper_path([(-229,-12),(228,-12),(172,111),(-160,111)]),b.primary,22,True,seed=13)
        L.paper_layer(ctx,lambda p:C.rrect(p,-166,-125,253,113,3),b.paper,9,seed=14)
        L.paper_layer(ctx,lambda p:C.rrect(p,-110,-97,83,51,2),b.ink,4,seed=15)
        _parcel(ctx,15,-80,68,b)
        # The courier returns in silhouette: low brim, red scarf, blocky bag, same parcel.
        L.paper_layer(ctx,_paper_path([(101,-41),(94,-123),(120,-138),(118,-171),(160,-179),(165,-159),
             (183,-155),(168,-149),(162,-130),(180,-83),(166,-40)]), b.ink,8,seed=16)
        C.line(ctx,[(121,-128),(147,-128),(160,-100)],b.primary,11)
        C.circle(ctx,113,-65,5,b.accent)
    for i in range(5):
        left = (110+i*440+int(u*25*(1+i%2)))%2120-100
        L.paper_layer(ctx,_paper_path([(left,1000),(left+130,932),(left+240,970),(left+365,930),
                                       (left+449,1084),(left,1084)]),b.floor,10,seed=30+i)
    if u < 2.6:
        _words(ctx,'04 / THE NIGHT FERRY',150,165,34,b.paper,'mono')
    else:
        k=C.smooth(C.clamp((u-2.6)/.45))
        ctx.push_group()
        _polygon(ctx,[(1483,520),(1070,390),(1070,478)],C.alpha(b.glow,.32))
        def puppet(p):
            p.new_sub_path()
            p.move_to(1430,452); p.line_to(1536,452); p.line_to(1536,627); p.line_to(1430,627); p.close_path()
            p.new_sub_path(); p.arc(1483,520,19,0,2*math.pi); p.close_path()
        L.paper_layer(ctx,puppet,b.ink,6,seed=48,holes=True)
        _words(ctx,'THE LIGHTHOUSE',1420,415,25,b.paper,'mono')
        ctx.pop_group_to_source();ctx.paint_with_alpha(k)
        _words(ctx,'04 / THE NIGHT FERRY',150,165,34,b.paper,'mono')


def _delivery(ctx,t):
    b=style.use(BRANDS['paper-diorama'])
    u=t-16
    _rect(ctx,0,0,C.W,C.H,b.night)
    _rect(ctx,75,71,C.W-150,C.H-142,b.wall)
    _rect(ctx,400,167,1119,739,b.paper)
    _parcel(ctx,847,356,222,b)
    _words(ctx,'DELIVERED',960,738,120,b.ink,'display','c')
    pulse=max(0,1-abs(u-.22)*3)
    _words(ctx,'05 / ONE PARCEL. ONE CROSSING.',960,820,29,b.primary,'mono','c')
    C.line(ctx,[(545,574),(1365,574)],C.alpha(b.primary,.55+pulse*.45),3)


SHOTS = [(0,4,_pixels),(4,8,_frost),(8,12,_editorial),(12,16,_paper),(16,18,_delivery)]


def post(fr,t):
    """Apply the handheld palette during the same continuous pixel shot; keep other stations distinct."""
    if 2.35 <= t < 4:
        # Deterministic previous native pixels for previews, parallel renders and random seeks.
        h,w = fr.shape[:2]
        old = cairo.ImageSurface(cairo.FORMAT_ARGB32,w,h)
        ctx = cairo.Context(old)
        ctx.scale(w/C.W,h/C.H)
        _pixels(ctx,max(0,t-.1))
        old.flush()
        pixels = np.ndarray((h,w,4),np.uint8,old.get_data())
        return L.lcd_frame(fr,LCD,previous=pixels)
    if 12 <= t < 16:
        return finish.apply(fr,t,BRANDS['paper-diorama'])
    return fr
