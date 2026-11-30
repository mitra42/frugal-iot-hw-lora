"""KiCad python: add hand-made connections (route_fix_*.json: segs [layer, x0, y0, x1, y1] and vias, absolute mm)
to the board. Usage: addtracks.py fix.json [...]. V0.4 (30 Nov 2026): Q1's VBAT link, which Freerouting left out
after J4's pins were swapped (found by route/astar.py, ends snapped to the pad centres)."""
import glob, json, os, sys, pcbnew
PRJ = glob.glob('../../frugal_iot_v0*')[0]; PCB = f'{PRJ}/{os.path.basename(PRJ)}.kicad_pcb'
b = pcbnew.LoadBoard(PCB); mm = pcbnew.FromMM; V = lambda x, y: pcbnew.VECTOR2I(mm(x), mm(y))
fixes = [json.load(open(f)) for f in sys.argv[1:]]
nets = {d['net']: b.FindNet(d['net']) for d in fixes}
n = 0
for d in fixes:
    for L, x0, y0, x1, y1 in d['segs']:
        t = pcbnew.PCB_TRACK(b); t.SetStart(V(x0, y0)); t.SetEnd(V(x1, y1)); t.SetWidth(mm(d['width']))
        t.SetLayer(pcbnew.F_Cu if L == 'F.Cu' else pcbnew.B_Cu); t.SetNet(nets[d['net']]); b.Add(t); n += 1
    for x, y in d.get('vias', []):
        v = pcbnew.PCB_VIA(b); v.SetPosition(V(x, y)); v.SetWidth(mm(0.6)); v.SetDrill(mm(0.3))
        v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); v.SetNet(nets[d['net']]); b.Add(v)
pcbnew.SaveBoard(PCB, b); print('added', n, 'segments')
