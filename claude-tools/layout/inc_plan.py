"""Plain python: plan an incremental update of the routed V0.3 board to the current schematic (Nov 2026 changes:
J4 screw terminal and J6 turned to face into the board, new D6 and JP5, J3 pin 4 on its own net), keeping all other
routing. Inputs: out/v03_dump.json (inc_dump.py on the routed V0.3 board), ../schematic/out/netlist.xml, fp.json,
placement_v03.json. Output: out/inc_plan.json (net renames, tracks/vias to delete, new footprint positions).
Later rounds (env): DUMP=<dump of the current board> PLACE=placement.json CHANGED=J4 NEW= J3P4=0 re-plans just the
parts named (they are re-added at their current positions with their pads' new nets; 30 Nov 2026: J4's pins swapped)."""
import json, math, os, xml.etree.ElementTree as ET
OX = OY = 50.0
D = json.load(open(os.environ.get('DUMP', 'out/v03_dump.json'))); FP = json.load(open('fp.json'))
_pl = json.load(open(os.environ.get('PLACE', 'placement_v03.json'))); PL = _pl['place']; W, H = _pl['W'], _pl['H']
nl = ET.parse('../schematic/out/netlist.xml').getroot()
padnet = {(n2.get('ref'), n2.get('pin')): n.get('name') for n in nl.iter('net') for n2 in n.iter('node')}
CHANGED = set(filter(None, os.environ.get('CHANGED', 'J4,J6').split(',')))
NEW = set(filter(None, os.environ.get('NEW', 'D6,JP5').split(',')))
J3P4 = os.environ.get('J3P4', '1') == '1'
# ---- net renames, from every unchanged pad ----
ren = {}
for p in D['pads']:
    if p['ref'] in CHANGED or (J3P4 and (p['ref'], p['pad']) == ('J3', '4')) or not p['net']: continue
    new = padnet.get((p['ref'], p['pad']))
    if new is None: continue
    if new.startswith('unconnected-'): continue
    ren.setdefault(p['net'], set()).add(new)
bad = {k: v for k, v in ren.items() if len(v) > 1}
assert not bad, bad
ren = {k: v.pop() for k, v in ren.items() if next(iter(v)) != k}
# ---- copper graph ----
def key(x, y): return (round(x, 2), round(y, 2))
def in_box(x, y, b, m=0.0): return b[0] - m <= x <= b[2] + m and b[1] - m <= y <= b[3] + m
T = {t['id']: t for t in D['tracks']}; V = {v['id']: v for v in D['vias']}
ends = {}
for t in D['tracks']:
    for e in (key(t['x0'], t['y0']), key(t['x1'], t['y1'])): ends.setdefault((t['L'], e), set()).add(t['id'])
vat = {}
for v in D['vias']: vat[key(v['x'], v['y'])] = v['id']
def pads_at(x, y, L, net):
    return [p for p in D['pads'] if p['net'] == net and p[L[0]] and in_box(x, y, p['box'], 0.01)]
def chain_from(track_id, start_pt, dead, dvias, stop_pads):
    """Walk from start_pt along track_id and onward while the copper is a simple chain; collect ids."""
    tid, pt = track_id, start_pt
    while tid and tid not in dead:
        t = T[tid]; dead.add(tid)
        a, b = key(t['x0'], t['y0']), key(t['x1'], t['y1'])
        nxt = b if a == pt else a
        L = t['L']
        if any(p for p in pads_at(*nxt, L, t['net']) if (p['ref'], p['pad']) not in stop_pads): return
        others = ends.get((L, nxt), set()) - {tid}
        if nxt in vat:
            vid = vat[nxt]; o = 'B.Cu' if L == 'F.Cu' else 'F.Cu'
            oth = ends.get((o, nxt), set())
            if len(others) + len(oth) == 1:
                dvias.add(vid); others = oth
            else: return
        if len(others) != 1: return
        tid, pt = others.pop(), nxt
dead, dvias = set(), set()
def kill_pad(p):
    stop = {(p['ref'], p['pad'])}
    for L in ('F.Cu', 'B.Cu'):
        if not p[L[0]]: continue
        for t in D['tracks']:
            if t['L'] != L or t['net'] != p['net'] or t['id'] in dead: continue
            for x, y in ((t['x0'], t['y0']), (t['x1'], t['y1'])):
                if in_box(x, y, p['box'], 0.01):
                    chain_from(t['id'], key(x, y), dead, dvias, stop); break
for p in D['pads']:
    if p['ref'] in CHANGED or (J3P4 and (p['ref'], p['pad']) == ('J3', '4')):
        if p['net'] and p['net'] != 'GND': kill_pad(p)
# ---- new positions ----
def rot_pt(x, y, r):
    a = math.radians(r); c, s = round(math.cos(a), 9), round(math.sin(a), 9)
    return x * c + y * s, -x * s + y * c
def rect_of(ref, x, y, r):
    b = FP[ref]['bbox']; pts = [rot_pt(px, py, r) for px in (b[0], b[2]) for py in (b[1], b[3])]
    return [x + min(p[0] for p in pts), y + min(p[1] for p in pts), x + max(p[0] for p in pts), y + max(p[1] for p in pts)]
def pads_of(ref, x, y, r): return {k: (x + rot_pt(*v, r)[0], y + rot_pt(*v, r)[1]) for k, v in FP[ref]['pads'].items()}
PT = H - 4.3
NP = {'J4': (56.2, PT, 180), 'J6': (12.94, PT, 180)} if 'PLACE' not in os.environ else {r: tuple(PL[r]) for r in CHANGED}
rects = {r: rect_of(r, *v) for r, v in PL.items() if r in FP and r not in CHANGED}
rects.update({r: rect_of(r, *v) for r, v in NP.items()})
HOLES = [(2.5, 2.5), (W - 2.5, 2.5), (2.5, H - 2.5), (W - 2.5, H - 2.5)]
def seg_dist(px, py, t):
    ax, ay, bx, by = t['x0'] - OX, t['y0'] - OY, t['x1'] - OX, t['y1'] - OY
    dx, dy = bx - ax, by - ay; l2 = dx * dx + dy * dy
    u = 0 if l2 == 0 else max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / l2))
    return math.hypot(ax + u * dx - px, ay + u * dy - py)
def copper_ok(ref, x, y, r, nets, gap=0.25):
    """Pads of ref at (x,y,r) clear of other-net F.Cu tracks, vias and pads (approx: pad as 0.9 mm disc)."""
    for k, (px, py) in pads_of(ref, x, y, r).items():
        n = nets.get(k)
        for t in D['tracks']:
            if t['id'] in dead or t['L'] != 'F.Cu' or t['net'] == ren.get(n, n) or (n and t['net'] == n): continue
            if seg_dist(px, py, t) < t['w'] / 2 + 0.9 + gap: return False
        for v in D['vias']:
            if v['id'] in dvias: continue
            if math.hypot(v['x'] - OX - px, v['y'] - OY - py) < v['d'] / 2 + 0.9 + gap and v['net'] != n: return False
    return True
def free_rect(rr, gap=0.25):
    if rr[0] < 0.6 or rr[1] < 0.6 or rr[2] > W - 0.6 or rr[3] > H - 0.6: return False
    for hx, hy in HOLES:
        if math.hypot(min(max(hx, rr[0]), rr[2]) - hx, min(max(hy, rr[1]), rr[3]) - hy) < 2.8: return False
    return all(not (rr[0] < q[2] + gap and q[0] < rr[2] + gap and rr[1] < q[3] + gap and q[1] < rr[3] + gap) for q in rects.values())
def conflicts(ref, x, y, r, nets):
    n_ = 0
    for k, (px, py) in pads_of(ref, x, y, r).items():
        n = nets.get(k)
        n_ += sum(1 for t in D['tracks'] if t['id'] not in dead and t['L'] == 'F.Cu' and ren.get(t['net'], t['net']) != n
                  and seg_dist(px, py, t) < t['w'] / 2 + 1.1)
        n_ += sum(1 for v in D['vias'] if v['id'] not in dvias and ren.get(v['net'], v['net']) != n
                  and math.hypot(v['x'] - OX - px, v['y'] - OY - py) < v['d'] / 2 + 1.1) * 100
    return n_
def place_new(ref, target, cut=False):
    nets = {pp: padnet.get((ref, pp)) for pp in FP[ref]['pads']}
    best = None
    for i in range(int(W / 0.25)):
        for j in range(int(H / 0.25)):
            x, y = i * 0.25, j * 0.25
            if math.hypot(x - target[0], y - target[1]) > 25: continue
            for r in (0, 90, 180, 270):
                rr = rect_of(ref, x, y, r)
                if not free_rect(rr): continue
                if cut:
                    d = math.hypot(x - target[0], y - target[1]) + 4.0 * conflicts(ref, x, y, r, nets)
                else:
                    if not copper_ok(ref, x, y, r, nets): continue
                    d = math.hypot(x - target[0], y - target[1])
                if best is None or d < best[0]: best = (d, x, y, r)
    assert best, ref
    NP[ref] = best[1:]; rects[ref] = rect_of(ref, *best[1:])
    return best
j3 = [p for p in D['pads'] if (p['ref'], p['pad']) == ('J3', '4')][0]
j6p1 = pads_of('J6', *NP.get('J6', PL['J6']))['1']
if 'JP5' in NEW: print('JP5', place_new('JP5', (j3['x'] - OX - 6, j3['y'] - OY)))
if 'D6' in NEW: print('D6', place_new('D6', j6p1, cut=True))
# tracks of other nets that the NEW parts' pads (J4, J6, D6, JP5) would now short or crowd: delete their chains
for ref in sorted(CHANGED | NEW):
    nets = {pp: padnet.get((ref, pp)) for pp in FP[ref]['pads']}
    tht = FP[ref]['tht']
    for k, (px, py) in pads_of(ref, *NP[ref]).items():
        for t in D['tracks']:
            if t['id'] in dead or (not tht and t['L'] != 'F.Cu'): continue
            if ren.get(t['net'], t['net']) == nets.get(k): continue
            if seg_dist(px, py, t) < t['w'] / 2 + 1.1:
                q = dict(ref='?', pad='?', net=t['net'], box=[0, 0, 0, 0], F=True, B=True)
                chain_from(t['id'], key(t['x0'], t['y0']), dead, dvias, set())
                chain_from(t['id'], key(t['x1'], t['y1']), set(), dvias, set()) if False else None
plan = dict(rename=ren, j3_pad4=padnet[('J3', '4')] if J3P4 else None, tracks=sorted(dead), vias=sorted(dvias),
            place={r: list(v) for r, v in NP.items()})
json.dump(plan, open('out/inc_plan.json', 'w'), indent=1)
print('renames', len(ren), 'delete tracks', len(dead), 'vias', len(dvias), 'place', plan['place'])
