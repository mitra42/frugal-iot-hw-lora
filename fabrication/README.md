# Frugal-IoT V0.3 LoRa — JLCPCB order files (31 Oct 2026, regenerated 29 Nov 2026)

Board: 84 × 37 mm, 2 layers, 1.6 mm FR-4, 1 oz copper, 4 × M2 holes. Min track 0.25 mm, min clearance 0.15 mm
(USB pair) / 0.2 mm elsewhere, min drill 0.3 mm, no copper within 0.35 mm of the edge — all JLCPCB standard.

| File | Upload where |
|---|---|
| `gerbers.zip` | PCB order — "Add gerber file" |
| `BOM_JLCPCB.csv` | PCB Assembly — BOM (Comment, Designator, Footprint, LCSC Part #) |
| `CPL_JLCPCB.csv` | PCB Assembly — CPL / pick-and-place (Designator, Mid X, Mid Y, Layer, Rotation) |

61 placed parts, 27 part numbers, RS485, J4 (CELL) and J6 (SOLAR 5V) included. Not fitted (excluded from both
files): J5 (spare-GPIO holes), J7 (external LED), R17, C11, the solder jumpers and the test-point pads TP1–TP7.

**Before paying, check JLCPCB's assembly preview** (the pink dot marks pin 1). The CPL carries V0.2's
corrections for JLCPCB's models (SOT-23, SOIC-8, U2 XB5353A, the connectors). The new parts — U4 (ESP32-S3
module), U6 (Ra-01SH) and U3/U7 (RT9080, TSOT-23-5) — have not been through the preview yet, so check them
first; also new on 29 Nov 2026: D6 (zener, SOD-123F, band = cathode on the VBUS side) and J4 (now a screw
terminal like J6). J4 and J6 face into the board: their wire entries point away from the bottom edge. Expected pin 1 (or cathode):

| Part | Pin 1 / cathode |
|---|---|
| U4 ESP32-S3 module, U5 | top-left |
| U1 | bottom-right |
| U2 | top-right |
| U3, U7 (RT9080) | bottom-right |
| U6 Ra-01SH | bottom-right (its IPEX socket is at that corner) |
| Q1, Q2 | top-left |
| D5 | top-right |
| D3 (SS34) | band on the right |
| LEDs | D1 cathode at the top; D2 and D4 at the bottom |

Every terminal-block screw and J4/J6 should sit over its own pads. Tick "Confirm parts placement" (~$0.45) as well.

Assembly: **Standard**, top side only (JLCPCB places the ESP32-S3 module only on Standard PCBA; see DECISIONS L30). J2 + J12 and J3 + J13 (pairs of XY308-2.54-5P that butt together as 10-way
blocks), J4 and J6 are through-hole and hand-soldered by JLCPCB — or untick them and solder yourself.

Without Modbus (saves ≈ $1.30 per board at 10): set U5, C13, R18–R21, D5 and J3 to DNP in
`claude-tools/schematic/circuit.py` and regenerate the files (V0.2 decision D29).

## How to order from JLCPCB, step by step

You need a JLCPCB account and the three files above. Do not trust the prices in this repository: the quote you
see on screen is the one that counts, and JLCPCB's fees change (they are listed at
https://jlcpcb.com/help/article/pcb-assembly-price).

1. **Log in first**, then go to https://cart.jlcpcb.com/quote. If you upload while logged out the board size may not fill in.
2. **Add gerber file**: upload `gerbers.zip` (not the individual files). Check the board size shown matches the one at the top of this README. Choose the quantity, 2 layers, 1.6 mm, and leave the other options at their defaults unless you know why you are changing them.
3. **Turn on PCB Assembly.** Choose **Standard**, **top side only**. Economic is cheaper but JLCPCB will not place the ESP32-S3 module (U4) on Economic ("only available for Standard PCBA service"); Standard adds a $25 setup fee and two 5 mm edge rails that are cut off. For 10 boards this added about $6 per board (first order, 30 Nov 2026).
4. **Decide about conformal coating, per order, because it can change step 3.** It is the same
   gerbers, BOM and CPL either way. Leave it off for development boards (they are easier to modify and rework uncoated); use it for boards going into the field. JLCPCB's coating service is **only available on Standard PCBA orders**, which this board needs anyway (step 3), so coating adds only its own fee. Their terms, at https://jlcpcb.com/help/article/conformal-coating-spray-service, include: you must attach images of the
   areas to coat or keep clear (with no images the whole board is coated), keep-out areas should be at least 17 × 17 mm, and coverage is not guaranteed. Connectors, screw terminals, headers, sockets and any antenna connector must not be coated, so mark those. If in doubt, order uncoated and coat it yourself after testing.
5. Click "Next"
6. **Upload the BOM and CPL**, then press *Process BOM & CPL*.
7. **Check the parts list.** Every line should be matched to its LCSC number and have enough stock.
   - Anything marked *Extended* costs a one-off feeder fee per different part number, so ten identical terminals cost one fee, not ten.
   - A part with low or no stock stops the order: pick the substitute JLCPCB suggests only if you have checked its datasheet, and tell the maintainer.
   - Parts you do not want fitted must be removed from both CSV files before uploading (see the paragraph above for this board). Unticking them on the website also works but is easier to get wrong.
1. **Check every part's placement in the assembly preview.** This is where mistakes get caught. JLCPCB's part models are drawn at different zero angles from KiCad's, so some parts show turned or shifted. For each part type compare the preview with `PCB-LAYOUT.pdf`, using the pink dot, which marks pin 1:
   - **Transistors, ICs and modules:** pin 1 must match the layout.
   - **Diodes** (the stripe is the cathode) and **LEDs** (check which side the cathode is on).
   - **Terminal blocks and headers:** every block must sit over its own pads, not offset by a pin or two, and the wire entry must face the board edge.
   - Click a part's row in the list on the right to zoom the viewer to it; at the default zoom the small parts are unreadable. Switch to 2D to compare against the pads.
   - Fix a turned part with the rotate control in the preview, and write down what you changed (part degrees). Whoever maintains the repository should put those corrections into `jlc_files.py` so the next order is right first time.
   - If anything is still doubtful, tick **Confirm parts placement** (a small fee). JLCPCB staff then show you their placement and wait for your OK before building. For a first order, tick it anyway, and also tick
     **Do not confirm automatically**, otherwise they may build after a timeout without your OK.
1. **Through-hole parts** are soldered by hand by JLCPCB for a small per-joint fee, or you can untick them and solder them yourself.
2. **Get the quote, pick shipping, pay.** Check the totals against `COST-ESTIMATE.txt` (treat it as a ceiling: the 22 Nov 2026 irrigation daughter board came in well under its estimate, partly from a new-customer PCB discount), allowing for shipping, tax and import duty (not included there). If the total is much higher than expected, stop and find out why before paying; the usual causes are extra Extended parts or a part added by mistake.
3. **Afterwards**, add the order number and any part-rotation corrections to `DECISIONS.md`, and commit them.

Regenerate: `claude-tools/layout/fab.sh` on the Mac (DRC + Gerbers + drill + placement + BOM), then
`python3 claude-tools/layout/jlc_files.py`.
