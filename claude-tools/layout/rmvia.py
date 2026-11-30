"""KiCad python: remove the vias at the given board positions (mm, board-relative, within 0.05).
Usage: rmvia.py x,y [x,y ...]. V0.3: a GND stitching via post_fix.py puts beside the module's thermal-pad holes."""
import sys, pcbnew
PCB = '../../frugal_iot_v03/frugal_iot_v03.kicad_pcb'
b = pcbnew.LoadBoard(PCB); t = pcbnew.ToMM
want = [tuple(map(float, a.split(','))) for a in sys.argv[1:]]
kill = [v for v in b.GetTracks() if v.GetClass() == 'PCB_VIA'
        and any(abs(t(v.GetPosition().x) - 50 - x) < 0.05 and abs(t(v.GetPosition().y) - 50 - y) < 0.05 for x, y in want)]
n = len(kill)
for v in kill: b.Remove(v)
pcbnew.SaveBoard(PCB, b); print('removed', n, 'vias')
