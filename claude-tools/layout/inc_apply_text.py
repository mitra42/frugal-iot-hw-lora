"""Plain python, text level (pcbnew deletions are unreliable): apply out/inc_plan.json to the routed V0.3 board.
Removes the planned tracks/vias, the GND pours (redone by post_route.sh), the planned footprints (re-added by inc_apply_pcb.py),
renames nets, puts J3 pad 4 on its new net. Usage: inc_apply_text.py in.kicad_pcb out.kicad_pcb"""
import json, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'schematic'))
from sexp import parse, dumps, Str
P = json.load(open('out/inc_plan.json'))
dead = set(P['tracks']) | set(P['vias']); ren = P['rename']
root = parse(open(sys.argv[1]).read())
def uuid(n):
    for c in n:
        if isinstance(c, list) and c and c[0] == 'uuid': return c[1]
def ref_of(fp):
    for c in fp:
        if isinstance(c, list) and c[:1] == ['property'] and c[1] == 'Reference': return c[2]
def netname(n):
    for c in n:
        if isinstance(c, list) and c and c[0] == 'net': return c[1] if len(c) > 1 else None
out = []; cnt = dict(seg=0, via=0, zone=0, fp=0)
for n in root:
    if isinstance(n, list) and n and n[0] in ('segment', 'arc', 'via') and uuid(n) in dead:
        cnt['seg' if n[0] != 'via' else 'via'] += 1; continue
    if isinstance(n, list) and n[:1] == ['zone'] and netname(n) == 'GND':
        cnt['zone'] += 1; continue
    if isinstance(n, list) and n[:1] == ['footprint'] and ref_of(n) in P['place']:
        cnt['fp'] += 1; continue
    out.append(n)
def walk(n, fp=None, pad=None):
    if not isinstance(n, list): return
    if n[:1] == ['footprint']: fp = ref_of(n)
    if n[:1] == ['pad']: pad = n[1]
    if n[:1] == ['net'] and len(n) > 1:
        if fp == 'J3' and pad == '4' and P['j3_pad4']: n[1] = Str(P['j3_pad4'])
        elif n[1] in ren: n[1] = Str(ren[n[1]])
    for c in n: walk(c, fp, pad)
for n in out: walk(n)
open(sys.argv[2], 'w').write(dumps(out) + '\n')
print(cnt, 'expected', len(P['tracks']), 'tracks', len(P['vias']), 'vias')
