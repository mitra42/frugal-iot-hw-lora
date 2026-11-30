"""KiCad python, read-only: dump a routed board's pads, tracks and vias to JSON (for inc_plan.py).
Usage: inc_dump.py board.kicad_pcb out.json"""
import json, sys, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); t = pcbnew.ToMM
pads, tracks, vias = [], [], []
for f in b.GetFootprints():
    for p in f.Pads():
        bb = p.GetBoundingBox(); pos = p.GetPosition()
        pads.append(dict(ref=f.GetReference(), pad=p.GetNumber(), net=p.GetNetname(), x=t(pos.x), y=t(pos.y),
                         box=[t(bb.GetX()), t(bb.GetY()), t(bb.GetRight()), t(bb.GetBottom())],
                         F=p.IsOnLayer(pcbnew.F_Cu), B=p.IsOnLayer(pcbnew.B_Cu)))
for tr in b.GetTracks():
    if tr.GetClass() == 'PCB_VIA':
        p = tr.GetPosition(); vias.append(dict(id=tr.m_Uuid.AsString(), x=t(p.x), y=t(p.y), net=tr.GetNetname(), d=t(tr.GetWidth(pcbnew.F_Cu))))
    else:
        s, e = tr.GetStart(), tr.GetEnd()
        tracks.append(dict(id=tr.m_Uuid.AsString(), x0=t(s.x), y0=t(s.y), x1=t(e.x), y1=t(e.y), w=t(tr.GetWidth()),
                           L=tr.GetLayerName(), net=tr.GetNetname()))
json.dump(dict(pads=pads, tracks=tracks, vias=vias), open(sys.argv[2], 'w'))
print(len(pads), 'pads', len(tracks), 'tracks', len(vias), 'vias')
