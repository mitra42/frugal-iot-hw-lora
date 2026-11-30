# claude-tools — how Claude regenerates and changes this design

Reviewers can ignore this folder. Same method and scripts as the V0.2 board (frugal-iot-hw-sensor); everything
KiCad runs on Mitra's Mac with KiCad 10, the routing in the cloud. `out/` folders are scratch.

## Schematic — `schematic/`
Generated: edit `circuit.py` (parts, values, LCSC numbers, nets) and `dblk.py` (drawing), never the .kicad_sch.
`buildlib.py` (project symbols: VSYS/VBAT/+3V3_SW/+3V3_RF rails, XB5353A, Ra-01SH; Ra-01SH footprint) → `run_draw_bg.sh` (log ends `VERIFY OK`)
→ `run_kicad.sh` (ERC, netlist, ../../SCHEMATIC.pdf, ../../BOM.csv) → `jlc_dump.sh` + `python3 cost_estimate.py
> ../../COST-ESTIMATE.txt`.

## PCB — `layout/`
**Small changes after a schematic edit: KiCad "Update PCB from Schematic", re-route the affected nets, then
`fab.sh`.** The full rebuild below discards all routing.
- Fabrication: `fab.sh` → `python3 jlc_files.py` (→ ../../fabrication/); `renders.sh` for PCB-LAYOUT.pdf views.
- Full rebuild: `pipeline.sh 60` (fpmeasure → place → build_pcb → netclasses → DRC); `prep_route.py` → `dsn_prep.py`
  → Freerouting 2.1.0 via `route/Route.java` (cloud, Java 21) → `route/check_ses.py` → copy to `out/routed.ses`
  → `post_route.sh` → `island_pads.py` + `rescue.py REF:PAD,...` / `via_near.py REF:PAD` for any GND pad left
  in a detached pour island → `pinnum.py`, `addtext.py` → `fab.sh`.

## V0.3 routing (31 Oct 2026, DECISIONS L19)
`pipeline.sh 84 0.7` → `prep_route.py` (now also adds 0.35 mm edge keepouts) → `dsn_prep.py` → in the cloud,
`route/loop.sh board_r.dsn <tag> 6 30` (Freerouting, each result merged back with `route/merge.py` as the start
of the next run) → `route/astar.py` for what's left (folded into the session with `route/fix2ses.py`) →
`fixroute.py out/routed.ses` → `NOIMPORT=1 post_route.sh` → `patch_v03.py`, `prune.py NET...`, `islands2.py --fix`,
`rescue.py REF:PAD,...` → `polarity.py`, `pinnum.py`, `backtitle.py`, `backlabels.py`, `silk.py` → `fab.sh`,
`jlc_files.py`, `renders.sh` (PCB-LAYOUT.pdf assembled from the renders in the cloud).

## Nov 2026 changes (DECISIONS L22–L29)
- Schematic: `dblk.py` is shared with frugal-iot-hw-sensor (keep the two copies identical); it finds parts by their
  nets and wires every passive to the pin or line it serves (L27). `draw.py` calls `dblk.finish()` after `arrange()`.
- Layout, incremental (L28) — the routed V0.3 board was changed in place rather than rebuilt:
  `inc_dump.py out/v03_routed.kicad_pcb out/v03_dump.json` (the V0.3 board from git) → `python3 inc_plan.py`
  (net renames, tracks to remove, J4/J6/D6/JP5 positions → out/inc_plan.json) → `python3 inc_apply_text.py
  out/v03_routed.kicad_pcb out/inc_a.kicad_pcb` → `inc_apply_pcb.py out/inc_a.kicad_pcb` → `netclasses.py`,
  `inc_dsn.py`, `dsn_prep.py`, `dump_pads.py` → `route/route_mac.sh out/board_r.dsn inc 4 30` (Freerouting from
  `~/tools/freerouting`, Java 25; round 4 was whole) → `fixroute.py out/routed.ses` → `NOIMPORT=1 post_route.sh` →
  `rmvia.py 17.95,9.95`, `islands2.py --fix`, `via_near.py SW2:2` → `polarity.py`, `pinnum.py`, `backtitle.py`,
  `backlabels.py`, `silk.py` → `fab.sh`, `jlc_files.py`, `renders.sh` → `python3 layout_pdf.py out
  'Frugal-IoT V0.3 LoRa  -  84 x 37 mm, 2 layers' ../../PCB-LAYOUT.pdf`.
- `place.py` still describes V0.3's original placement (J4 a JST-PH, J6 facing out, no D6/JP5); `placement.json`
  is the current board. A full rebuild would need place.py updated, and at 84 mm D6 has no room in the packer.
- 30 Nov 2026 (J4's pins swapped, J3 labels removed), from the board above: `inc_dump.py ... out/cur_dump.json` →
  `DUMP=out/cur_dump.json PLACE=placement.json CHANGED=J4 NEW= J3P4=0 python3 inc_plan.py` → `inc_apply_text.py`,
  `inc_apply_pcb.py`, `netclasses.py`, `inc_dsn.py`, `dsn_prep.py`, `dump_pads.py` → `route/route_mac.sh` (CELL_NEG and
  VBAT left open at J4) → `route/astar.py` for both, folded in with `fix2ses.py` → `fixroute.py`, `NOIMPORT=1
  post_route.sh` → `addtracks.py route_fix_CELL_NEG_ends.json route_fix_VBAT_ends.json` (the links' pieces the
  dangling-track pass removed) → `rmvia.py 17.95,9.95`, `islands2.py --fix`, `via_near.py SW2:2` → `polarity.py` …
  `silk.py` → fab as above.
