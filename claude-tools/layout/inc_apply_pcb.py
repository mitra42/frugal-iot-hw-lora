"""KiCad python, one job: add J4, J6, D6 and JP5 (positions from out/inc_plan.json) to the board inc_apply_text.py
wrote, linked to their symbols, with their pad nets; save as the project board. Usage: inc_apply_pcb.py in.kicad_pcb"""
import glob, json, os, sys, xml.etree.ElementTree as ET, pcbnew
LIB = '/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints'
PRJ = glob.glob('../../frugal_iot_v0*')[0]; NAME = os.path.basename(PRJ); OX = OY = 50.0; mm = pcbnew.FromMM
P = json.load(open('out/inc_plan.json'))
nl = ET.parse('../schematic/out/netlist.xml').getroot()
padnet = {(n2.get('ref'), n2.get('pin')): n.get('name') for n in nl.iter('net') for n2 in n.iter('node')}
comps = {c.get('ref'): c for c in nl.iter('comp')}
b = pcbnew.LoadBoard(sys.argv[1])
have = {n for n in b.GetNetsByName().keys()} if hasattr(b, 'GetNetsByName') else set()
add = []
for ref, (x, y, rot) in P['place'].items():
    c = comps[ref]; lib, name = c.findtext('footprint').split(':')
    fp = pcbnew.FootprintLoad(f'{LIB}/{lib}.pretty', name); fp.SetFPID(pcbnew.LIB_ID(lib, name))
    fp.SetReference(ref); fp.SetValue(c.findtext('value')); fp.SetPath(pcbnew.KIID_PATH('/' + c.findtext('tstamps')))
    fp.SetPosition(pcbnew.VECTOR2I(mm(OX + x), mm(OY + y))); fp.SetOrientationDegrees(rot)
    if ref.startswith('JP'): fp.SetAttributes(fp.GetAttributes() & ~pcbnew.FP_EXCLUDE_FROM_BOM)
    fields = {f.get('name'): f.text or '' for f in c.iter('field')}
    add.append((fp, ref, fields))
for fp, ref, fields in add: b.Add(fp)
nets = {}
for fp, ref, fields in add:                     # nets AFTER board.Add(fp), resolved by name
    for p in fp.Pads():
        n = padnet.get((ref, p.GetNumber()))
        if not n: continue
        if n not in nets:
            ni = b.FindNet(n)
            if ni is None:
                ni = pcbnew.NETINFO_ITEM(b, n); b.Add(ni)
            nets[n] = ni
        p.SetNet(nets[n])
    for k, v in fields.items():
        if k in ('Footprint', 'Datasheet', 'Value', 'Reference'): continue
        fp.SetField(k, v)
        for fld in fp.GetFields():
            if fld.GetName() == k: fld.SetVisible(False); fld.SetLayer(pcbnew.F_Fab)
out = f'{PRJ}/{NAME}.kicad_pcb'
json.dump({r: P['place'][r] for r in P['place']}, open('out/inc_added.json', 'w'))
pcbnew.SaveBoard(out, b)
print('added', [r for _, r, _ in add], 'nets', list(nets))
