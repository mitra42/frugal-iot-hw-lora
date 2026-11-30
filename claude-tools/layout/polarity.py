"""KiCad python: (1) DNP flags from the schematic for parts whose fitting changed (D31);
(2) '+' / '-' and a name on the silkscreen above the hand-soldered power connectors J6 (external 5 V,
e.g. a solar panel) and J4 (cell), one sign above each pad (D32). Run silk.py afterwards."""
import pcbnew
PCB = '../../frugal_iot_v03/frugal_iot_v03.kicad_pcb'
b = pcbnew.LoadBoard(PCB); mm = pcbnew.FromMM; V = pcbnew.VECTOR2I
FIT = set()                                 # V0.2's fitting changes (D31, D34) are in V0.3's schematic already
NOTE = {}
fp = {f.GetReference(): f for f in b.GetFootprints()}
# read everything first (pcbnew SWIG: no reads after mutating the board)
pads = lambda r: {p.GetNumber(): p.GetPosition() for p in fp[r].Pads()}
p6 = pads('J6'); top = fp['J6'].GetCourtyard(pcbnew.F_CrtYd).BBox().GetY() - mm(1.9)   # clear of the entry marker (v0.4)
p4 = pads('J4'); top4 = fp['J4'].GetCourtyard(pcbnew.F_CrtYd).BBox().GetY() - mm(1.9)
for r in FIT:
    fp[r].SetDNP(False)
    fp[r].SetAttributes(fp[r].GetAttributes() & ~pcbnew.FP_EXCLUDE_FROM_BOM & ~pcbnew.FP_EXCLUDE_FROM_POS_FILES)
for r in fp:                                         # test points: bare pads, but match their symbols (parity)
    if r.startswith('TP'): fp[r].SetAttributes(fp[r].GetAttributes() & ~pcbnew.FP_EXCLUDE_FROM_BOM)
for r, n in NOTE.items():
    for fld in fp[r].GetFields():
        if fld.GetName() == 'Note': fld.SetText(n)
for t in list(b.GetDrawings()):                     # re-runnable: drop our earlier labels
    if t.GetClass() == 'PCB_TEXT' and t.GetLayer() == pcbnew.F_SilkS and t.GetText() in ('+', '-', '5V IN', 'CELL', '+5V'):
        b.Remove(t)
def text(s, x, y, h):
    t = pcbnew.PCB_TEXT(b); t.SetText(s); t.SetLayer(pcbnew.F_SilkS)
    t.SetTextSize(V(mm(h), mm(h))); t.SetTextThickness(mm(max(0.15, h * 0.17))); t.SetPosition(V(int(x), int(y))); b.Add(t)
# J6 (SOLAR 5V) and J4 (CELL): '+' / '-' at each pad. V0.3 LoRa: above J6 sit C9/C10 and beside J4 sits U2, and beside J6
# is J12's '10', so both blocks' signs go between their pads and the board edge (inside the block's outline).
def side(p, sgns):
    cx = (p['1'].x + p['2'].x) / 2
    for k, sgn in sgns: text(sgn, p[k].x + (mm(3.3) if p[k].x > cx else -mm(3.3)), p[k].y, 1.4)
for k, sgn in (('1', '+'), ('2', '-')): text(sgn, p6[k].x, p6[k].y + mm(2.2), 1.4)
for k, sgn in (('1', '+'), ('2', '-')): text(sgn, p4[k].x, p4[k].y + mm(2.2), 1.4)   # J4 pin 1 = cell + (as J6)
pcbnew.SaveBoard(PCB, b); print('ok')
