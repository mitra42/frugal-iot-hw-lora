"""Drawing blocks for the Frugal-IoT boards (schlib). Parts and nets come from circuit.py via dbase.

One file serves both boards (frugal-iot-hw-sensor V0.4 and frugal-iot-hw-lora V0.3); keep the two copies
identical. Blocks that differ look at which parts circuit.py defines. Parts are found by the nets on their
pins, not by reference, so renumbering in circuit.py doesn't break the drawing.

Drawing rule (Mitra, Nov 2026): every resistor, capacitor, LED, switch and jumper is wired to the pin or line
it serves -- no part stands alone between a rail and a net label. Net labels are for lines that go to the
module or to another block, and for module pins.
"""
import dbase as B
from dbase import tag as dbtag, pwr_pin, put, put_pin, pin, port, drop, term, rise, at

# ---------------------------------------------------------------- lookups
NETOF = {}                                   # ref -> {pin: net}
for _net, _nodes in B.NETS.items():
    for _r, _k in _nodes:
        NETOF.setdefault(_r, {})[_k] = _net
for _r, _k in B.NO_CONNECT:
    NETOF.setdefault(_r, {})[_k] = 'NC'
LORA = 'U6' in B.PARTS


def refs(prefix, *nets, value=None):
    hits = [r for r, pn in NETOF.items()
            if r.rstrip('0123456789') == prefix and sorted(set(pn.values())) == sorted(set(nets))
            and (value is None or B.PARTS[r]['value'] == value)]
    return sorted(hits, key=lambda r: int(r[len(prefix):]))


def find(prefix, *nets, value=None):
    """The one part with this reference prefix whose pins carry exactly `nets`."""
    hits = refs(prefix, *nets, value=value)
    assert len(hits) == 1, (prefix, nets, value, hits)
    return hits[0]


def net(ref, k): return NETOF[ref][str(k)]
def pin_of(ref, net_): return [k for k, n in NETOF[ref].items() if n == net_][0]


def _unplace(ref):
    S = B.S
    S.symbols = [s for s in S.symbols if s['ref'] != ref]
    S._pin_pts = S._fields = S._items = None


def orient(ref, pa, node, pb, d, mirror=None):
    """Place `ref` with pin `pa` on `node` and pin `pb` straight away from it in direction d. Returns pb."""
    for rot in (0, 90, 180, 270):
        _unplace(ref)
        put_pin(ref, pa, node, rot=rot, mirror=mirror)
        q = pin(ref, pb)
        v = (round(q[0] - node[0], 3), round(q[1] - node[1], 3))
        if d[0] == 0 and v[0] == 0 and v[1] * d[1] > 0: return q
        if d[1] == 0 and v[1] == 0 and v[0] * d[0] > 0: return q
    raise AssertionError((ref, pa, pb, d))


def other(ref, k): return [kk for kk in NETOF[ref] if kk != k][0]


def vdown(ref, node, top_net=None, bottom=None):
    """Two-pin part hanging straight down from node (the pin on `top_net`, default pin 1). Returns the bottom pin."""
    tp = pin_of(ref, top_net) if top_net else '1'
    bp = other(ref, tp)
    q = orient(ref, tp, node, bp, (0, 1))
    if bottom: term(ref, bp, bottom)
    return q


def vup(ref, node, rail):
    """Pull-up: two-pin part standing on node (a signal line) with `rail` at its top."""
    bp = [k for k, n in NETOF[ref].items() if n != rail][0]
    return rise(ref, node, rail, bottom_pin=bp)


def hright(ref, node, left_net=None):
    lp = pin_of(ref, left_net) if left_net else '1'
    return orient(ref, lp, node, other(ref, lp), (1, 0))


def lab(net_, p, side='left'):
    """Wire end p gets a horizontal net label whose text runs away from the wire."""
    B.S.label(net_, p[0], p[1], angle=180 if side == 'left' else 0)


# ================================================================ USB-C + solar input
def usb(x, y):
    S = B.S
    with S.block("USB-C, SOLAR 5 V INPUT AND VBUS CLAMP"):
        put('J1', x, y)
        vb = pin('J1', 'A4')
        term('J1', 'SH', 'GND')
        ga = pin('J1', 'A1'); gq = at(ga, 0, 2.54)
        S.wire(ga, gq, at(gq, 0, 2.54)); port('GND', *at(gq, 0, 2.54))
        S.wire(gq, at(gq, 7.62)); S.power('PWR_FLAG', gq[0] + 7.62, gq[1])
        S.nc('J1', 'A8', 'B8')
        # CC pull-downs wired to their own pins: CC2 (lower) short, CC1 (upper) reaches past it
        r_cc1, r_cc2 = find('R', 'CC1', 'GND'), find('R', 'CC2', 'GND')
        c2 = pin('J1', 'B5'); s2 = at(c2, 17.78); S.wire(c2, s2)
        e2 = hright(r_cc2, s2, 'CC2'); drop('GND', e2, 2.54, up=False)
        c1 = pin('J1', 'A5'); s1 = at(c1, 30.48); S.wire(c1, s1)
        e1 = hright(r_cc1, s1, 'CC1'); drop('GND', e1, 2.54, up=False)
        # D+/D-: join the flipped pairs, then labels to the module
        pa, pb = pin('J1', 'A7'), pin('J1', 'B7')
        xj = pa[0] + 2.54
        S.wire(pa, (xj, pa[1])); S.wire(pb, (xj, pb[1])); S.wire((xj, pa[1]), (xj, pb[1]))
        qa, qb = pin('J1', 'A6'), pin('J1', 'B6')
        S.wire(qa, (xj, qa[1])); S.wire(qb, (xj, qb[1])); S.wire((xj, qa[1]), (xj, qb[1]))
        S.wire((xj, pb[1]), (xj + 5.08, pb[1])); lab('USB_D_N', (xj + 5.08, pb[1]), 'right')
        S.wire((xj, qb[1]), (xj + 5.08, qb[1])); lab('USB_D_P', (xj + 5.08, qb[1]), 'right')
        # VBUS rail along the top: flag, port, zener clamp, solar terminal J6
        tf, tp, tz, jp = at(vb, 5.08), at(vb, 10.16), at(vb, 55.88), at(vb, 71.12)
        S.wire(vb, tf, tp, tz, jp)
        S.wire(tf, at(tf, 0, -2.54)); S.power('PWR_FLAG', tf[0], tf[1] - 2.54)
        drop('VBUS', tp, 2.54)
        dz = find('D', 'VBUS', 'GND')
        vdown(dz, tz, top_net='VBUS', bottom='GND')            # cathode on VBUS
        put_pin('J6', '1', jp)
        pwr_pin('J6', '2', 'GND')
        S.note("USB-C sink, 5 V only: CC1/CC2 5.1k to GND. D+/D- go straight to the module's native USB:\n"
               "no USB-UART chip and no ESD chip (D9).\n"
               "J6 SOLAR 5V: screw terminal for an external 5 V supply such as a solar panel, on the same VBUS.\n"
               "%s: 5.6 V 1 W zener, idle at USB 5 V; clamps a panel's open-circuit voltage before the charger." % dz,
               x - 5.08, y + 33.02, 1.0)


# ================================================================ charger + protection
def charger(x, y):
    S = B.S
    with S.block("LI-ION CHARGER & CELL PROTECTION"):
        put('U1', x, y)
        yt = y - 20.32
        vcc = pin('U1', '4'); S.wire(vcc, (x, yt))
        # VBUS rail above the charger: CE, both charge LEDs, input cap
        c_in = find('C', 'VBUS', 'GND')
        r_chg, r_stb = find('R', 'VBUS', 'LED_CHRG'), find('R', 'VBUS', 'LED_STDBY')
        d_chg, d_stb = find('D', 'LED_CHRG', 'nCHRG'), find('D', 'LED_STDBY', 'nSTDBY')
        xs = [x, x - 15.24, x - 27.94, x - 40.64, x - 53.34, x - 63.5]
        S.wire(*[(xx, yt) for xx in xs])
        drop('VBUS', (xs[5], yt), 2.54)
        vdown(c_in, (xs[4], yt), top_net='VBUS', bottom='GND')
        ce = pin('U1', '8'); S.wire(ce, (xs[1], ce[1]), (xs[1], yt))
        # LED chains: VBUS -> R -> LED -> open-drain status pin
        for xx, rr, dd, p in ((xs[2], r_chg, d_chg, '7'), (xs[3], r_stb, d_stb, '6')):
            m = vdown(rr, (xx, yt), top_net='VBUS')
            k = orient(dd, '2', m, '1', (0, 1))
            tgt = pin('U1', p)
            S.wire(k, (xx, tgt[1]), tgt)
        # GND
        g3, g9 = pin('U1', '3'), pin('U1', '9')
        S.wire(g9, at(g9, 0, 2.54), at(g3, 0, 2.54)); S.wire(g3, at(g3, 0, 2.54), at(g3, 0, 5.08))
        port('GND', *at(g3, 0, 5.08))
        # PROG: 4.7k fixed, second 4.7k via JP1 for 500 mA
        r_p1 = find('R', 'CHG_PROG', 'GND'); r_p2 = find('R', 'CHG_PROG', 'CHG_PROG2')
        p = pin('U1', '2'); p1 = at(p, 5.08); p2 = at(p, 15.24)
        S.wire(p, p1, p2)
        vdown(r_p1, p1, top_net='CHG_PROG', bottom='GND')
        m = vdown(r_p2, p2, top_net='CHG_PROG')
        orient('JP1', pin_of('JP1', 'CHG_PROG2'), m, pin_of('JP1', 'GND'), (0, 1))
        term('JP1', pin_of('JP1', 'GND'), 'GND')
        # TEMP grounded (no cell NTC): its own GND, beyond the PROG parts
        t = pin('U1', '1'); te = at(t, 25.4)
        S.wire(t, te); drop('GND', te, 5.08, up=False)
        # BAT -> VBAT rail: output cap, VBAT port, then down to the protection IC and the cell
        b = pin('U1', '5'); b1 = at(b, 2.54); yr = y - 15.24
        xr = x + 43.18
        c_bat = find('C', 'VBAT', 'GND')
        S.wire(b, b1, (b1[0], yr), (x + 22.86, yr), (x + 33.02, yr), (xr, yr))
        vdown(c_bat, (x + 22.86, yr), top_net='VBAT', bottom='GND')
        drop('VBAT', (x + 33.02, yr), 2.54)
        # XB5353A in the cell's negative lead, C3 across it at VDD
        put_pin('U2', '3', (xr + 17.78, y + 2.54))
        vdd, gnd = pin('U2', '3'), pin('U2', '2')
        c_p = find('C', 'VBAT', 'CELL_NEG')
        S.wire((xr, yr), (xr, vdd[1]), (xr + 5.08, vdd[1]), vdd)
        cb = vdown(c_p, (xr + 5.08, vdd[1]), top_net='VBAT')
        xn, yn = xr + 15.24, cb[1] + 2.54
        S.wire(gnd, (xn, gnd[1]), (xn, yn))
        S.wire(cb, (cb[0], yn), (xn, yn))
        # J4 cell terminal: pin 1 = cell +, pin 2 = cell - (as J6: + on pin 1). Drawn mirrored so pin 2 is on top
        put_pin('J4', '2', (xn + 7.62, y + 27.94), mirror='x')
        assert pin('J4', '1')[1] > pin('J4', '2')[1]
        S.wire((xn, yn), (xn, y + 20.32), (xn, y + 27.94), pin('J4', '2'))
        S.wire((xn, y + 20.32), (xn + 2.54, y + 20.32)); lab('CELL_NEG', (xn + 2.54, y + 20.32), 'right')
        S.wire((xr, vdd[1]), (xr, y + 30.48), pin('J4', '1'))
        p4, p5 = pin('U2', '4'), pin('U2', '5')
        e4, e5 = at(p4, 5.08), at(p5, 5.08)
        S.wire(p4, e4); S.wire(p5, e5); S.wire(e4, e5)
        S.wire(e5, at(e5, 0, 2.54)); port('GND', *at(e5, 0, 2.54))
        S.nc('U2', '1')
        S.note("PROG: I = 1200 / R. 4.7k = 255 mA (default); bridge JP1 (2.35k) = 510 mA (D8).\n"
               "TEMP grounded: no cell thermistor. Red LED = charging, green = full (open-drain outputs).\n"
               "J4 CELL: screw terminal, pin 1 = cell +, pin 2 = cell -, as J6 (+ on pin 1; marked on the board).\n"
               "XB5353A (D12) sits in the cell's negative lead: board GND is the pack's P-.\n"
               "Trips at 4.30 V / 2.4 V, 3 A discharge; %s at its VDD pin." % c_p,
               x - 63.5, y + 38.1, 1.0)


# ================================================================ system power
def syspwr(x, y):
    S = B.S
    with S.block("SYSTEM POWER: LOAD SHARING, 3.3 V LDO, SWITCHED SENSOR RAIL"):
        a = (x, y)
        drop('VBUS', a, 2.54)
        d_s = find('D', 'VBUS', 'VSYS')
        k = orient(d_s, pin_of(d_s, 'VBUS'), at(a, 5.08), pin_of(d_s, 'VSYS'), (1, 0)); S.wire(a, at(a, 5.08))
        ry = k[1]
        xs = [k[0] + 7.62, k[0] + 20.32, k[0] + 27.94]
        S.wire(k, *[(xx, ry) for xx in xs])
        q_ls = find('Q', 'VBUS', 'VSYS', 'VBAT')
        put_pin(q_ls, '2', (xs[0], ry + 2.54), mirror='x')
        S.wire((xs[0], ry), pin(q_ls, '2'))
        term(q_ls, '3', 'VBAT', 2.54)
        gp = pin(q_ls, '1'); gn = (a[0], gp[1])
        S.wire(a, gn, gp)
        vdown(find('R', 'VBUS', 'GND'), gn, top_net='VBUS', bottom='GND')
        vdown(find('C', 'VSYS', 'GND', value='10uF'), (xs[1], ry), top_net='VSYS', bottom='GND')
        S.wire((xs[1], ry), at((xs[1], ry), 0, -2.54)); S.power('PWR_FLAG', xs[1], ry - 2.54)
        dbtag('VSYS', (xs[1] - 5.08, ry), up=True, length=5.08)
        # LDO for the module and sensors
        put_pin('U3', '1', (xs[2] + 7.62, ry))
        S.wire((xs[2], ry), pin('U3', '1'))
        en = pin('U3', '3')
        S.wire(en, (en[0] - 2.54, en[1]), (en[0] - 2.54, ry))
        term('U3', '2', 'GND'); S.nc('U3', '4')
        vo = pin('U3', '5')
        o = [vo[0] + 5.08, vo[0] + 12.7]
        S.wire(vo, *[(xx, vo[1]) for xx in o])
        c_ldo = refs('C', '+3V3', 'GND', value='10uF')[0]
        vdown(c_ldo, (o[0], vo[1]), top_net='+3V3', bottom='GND')
        drop('+3V3', (o[1], vo[1]), 2.54)
        # battery sense divider
        bx, by = o[1] + 15.24, ry - 5.08
        S.wire((bx, by), at((bx, by), 0, -2.54)); port('VBAT', bx, by - 2.54)
        m = vdown(find('R', 'VBAT', 'VBAT_SENSE'), (bx, by), top_net='VBAT')
        vdown(find('R', 'VBAT_SENSE', 'GND'), m, top_net='VBAT_SENSE', bottom='GND')
        c = at(m, 7.62); S.wire(m, c)
        vdown(find('C', 'VBAT_SENSE', 'GND'), c, top_net='VBAT_SENSE', bottom='GND')
        S.wire(c, at(c, 5.08)); S.label('VBAT_SENSE', c[0] + 5.08, c[1])
        # switched sensor rail: P-FET, gate pulled up to +3V3 (off); GPIO low = on
        q_sw = find('Q', 'nRAIL_EN', '+3V3', '+3V3_SW')
        sx, sy = x + 20.32, y + 38.1
        put(q_sw, sx, sy, mirror='x')
        term(q_sw, '2', '+3V3', 2.54)
        d = pin(q_sw, '3')
        d1 = at(d, 0, 2.54); d2 = at(d1, 10.16)
        S.wire(d, d1, at(d1, 5.08), d2)
        vdown(find('C', '+3V3_SW', 'GND', value='1uF'), at(d1, 5.08), top_net='+3V3_SW', bottom='GND')
        drop('+3V3_SW', d2, 2.54)
        S.wire(d2, at(d2, 7.62)); S.power('PWR_FLAG', d2[0] + 7.62, d2[1])
        g = pin(q_sw, '1'); gn = at(g, -5.08)
        S.wire(g, gn)
        r_g = find('R', '+3V3', 'nRAIL_EN')
        vup(r_g, gn, '+3V3')
        S.wire(gn, at(gn, 0, 5.08)); S.label('nRAIL_EN', gn[0], gn[1] + 5.08, angle=270)
        # test points: one bare pad per supply rail
        tps = sorted([r for r in B.PARTS if r.startswith('TP')], key=lambda r: int(r[2:]))
        for i, ref in enumerate(tps):
            nn = net(ref, '1')
            put_pin(ref, '1', (x + 76.2 + 10.16 * i, y + 43.18), rot=0 if nn == 'GND' else 180)
            term(ref, '1', nn, 2.54)
        rails = ', '.join(net(r, '1') for r in tps)
        S.note("%s + %s: with USB or solar present VSYS comes through %s and %s is off; without it %s turns on\n"
               "and the cell feeds VSYS. The charger never carries the load.\n"
               "U3 RT9080: 600 mA, 2 uA quiescent. VBAT_SENSE = VBAT / 2 (1M/1M, ~2 uA).\n"
               "%s: nRAIL_EN LOW = +3V3_SW on. %s holds the rail off through reset and boot.\n"
               "%s-%s: bare 1.5 mm probe pads on %s (not in the BOM)."
               % (d_s, q_ls, d_s, q_ls, q_ls, q_sw, r_g, tps[0], tps[-1], rails),
               x - 5.08, y + 58.42, 1.0)


# ================================================================ module
def signals(ref, skip=()):
    """Stub every remaining signal pin of `ref` to its net label (or a no-connect), from circuit.py."""
    S = B.S
    for (r, k) in B.NO_CONNECT:
        if r == ref and k not in skip: S.nc(ref, k)
    for net_, nodes in B.NETS.items():
        if net_ in B.RAIL: continue
        for r, k in nodes:
            if r == ref and k not in skip: term(ref, k, net_, 5.08)


def _supply(ref_u, vpin, gpin, rise_by):
    """3V3 pin up to its port, decoupling caps hung off that line; GND pins down."""
    S = B.S
    v = pin(ref_u, vpin)
    m = at(v, 0, -rise_by); t = at(v, 0, -rise_by - 2.54)
    S.wire(v, m, t); port('+3V3', *t)
    cs = (refs('C', '+3V3', 'GND', value='10uF') + refs('C', '+3V3', 'GND', value='100nF'))
    cs = sorted(cs, key=lambda r: int(r[1:]))[-2:]
    S.wire(m, at(m, 10.16), at(m, 17.78))
    vdown(cs[0], at(m, 10.16), top_net='+3V3', bottom='GND'); vdown(cs[1], at(m, 17.78), top_net='+3V3', bottom='GND')
    term(ref_u, gpin, 'GND')
    return cs


def _reset(ref_u, en_pin, x_turn, y_rail):
    """EN wired to its pull-up, RC delay cap and RESET button, above the module."""
    S = B.S
    r_en = find('R', '+3V3', 'EN'); c_en = find('C', 'EN', 'GND'); sw = find('SW', 'EN', 'GND')
    e = pin(ref_u, en_pin)
    c0, c1 = (x_turn, e[1]), (x_turn, y_rail)
    xc, xs_, xl = x_turn - 17.78, x_turn - 27.94, x_turn - 35.56
    S.wire(e, c0, c1, (xc, y_rail), (xs_, y_rail), (xl, y_rail))
    vup(r_en, c1, '+3V3')
    vdown(c_en, (xc, y_rail), top_net='EN', bottom='GND')
    orient(sw, pin_of(sw, 'EN'), (xs_, y_rail), pin_of(sw, 'GND'), (0, 1)); term(sw, pin_of(sw, 'GND'), 'GND')
    lab('EN', (xl, y_rail))


def _boot(ref_u, boot_pin, x_up, x_sw):
    """BOOT strap wired to its pull-up (up) and the BOOT button (down), left of the module."""
    S = B.S
    r_b = find('R', '+3V3', 'BOOT'); sw = find('SW', 'BOOT', 'GND')
    p = pin(ref_u, boot_pin)
    S.wire(p, (x_up, p[1]), (x_sw, p[1]), (x_sw - 5.08, p[1]))
    vup(r_b, (x_up, p[1]), '+3V3')
    orient(sw, pin_of(sw, 'BOOT'), (x_sw, p[1]), pin_of(sw, 'GND'), (0, 1)); term(sw, pin_of(sw, 'GND'), 'GND')
    lab('BOOT', (x_sw - 5.08, p[1]))


def module(x, y):
    return module_s3(x, y) if LORA else module_c3(x, y)


def module_s3(x, y):
    S = B.S
    with S.block("ESP32-S3-WROOM-1U MODULE"):
        put('U4', x, y)
        signals('U4', skip=('3', '27', '23'))          # EN, GPIO0 (BOOT), GPIO21 (LED) are wired below
        cs = _supply('U4', '2', '1', 22.86)
        _reset('U4', '3', x - 17.78, y - 45.72)
        _boot('U4', '27', x - 27.94, x - 45.72)
        # status LED on GPIO21 (pin 23, right side), wired straight out of its pin
        r_l = find('R', '+3V3', 'LED_STAT'); d_l = find('D', 'LED_STAT', 'STATUS_LED')
        p = pin('U4', '23')
        xo = p[0] + 33.02
        S.wire(p, (xo, p[1]))
        an = orient(d_l, '1', (xo, p[1]), '2', (1, 0))           # cathode on the GPIO side
        jn = at(an, 2.54)
        S.wire(an, jn)
        rt = orient(r_l, pin_of(r_l, 'LED_STAT'), jn, pin_of(r_l, '+3V3'), (1, 0))
        S.wire(rt, at(rt, 2.54)); drop('+3V3', at(rt, 2.54), 2.54)
        # J7 (not fitted): off-board LED across the on-board one, pin 1 anode side, pin 2 cathode side
        put_pin('J7', '1', (jn[0] + 7.62, jn[1] + 7.62), mirror='y')
        S.wire(jn, (jn[0], jn[1] + 7.62), pin('J7', '1'))
        j2 = pin('J7', '2')
        S.wire(j2, (xo, j2[1]), (xo, p[1]))
        S.wire((xo, j2[1]), (xo - 2.54, j2[1])); lab('STATUS_LED', (xo - 2.54, j2[1]))
        S.note("GPIO map (L3, L19): sensors 4/5 (ADC1) -> J2, spares 1/2 (ADC1) -> J13, VBAT_SENSE 6, I2C 17/18,\n"
               "LoRa NSS/SCK/MOSI/MISO 8-11, RST 12, BUSY 13, DIO1 14 (as Heltec V3/V4), nRAIL_EN 15,\n"
               "RS485 DE 38, UART0 43/44 -> RS485 or J3, USB 19/20, LED 21 (low = on), BOOT 0.\n"
               "Spares 36, 39, 41, 42, 47, 48 -> J5 holes (L10, L19). Not connected: straps 3, 45, 46 (internal defaults)\n"
               "and 7, 16, 35, 37, 40. J7 (not fitted): off-board LED, pin 1 = anode, pin 2 = cathode.\n"
               "%s/%s close to module pin 2. U.FL antenna: module end at the board edge, away from the LoRa antenna (L5)."
               % tuple(cs), x - 53.34, y + 40.64, 1.0)


def module_c3(x, y):
    S = B.S
    with S.block("ESP32-C3-WROOM-02U MODULE"):
        put('U4', x, y)
        # wired below: EN (2), GPIO2 strap (16), GPIO8 strap + LED (7), GPIO9 BOOT (8)
        signals('U4', skip=('2', '16', '7', '8'))
        cs = _supply('U4', '1', '9', 17.78)
        _reset('U4', '2', x - 17.78, y - 40.64)
        # GPIO2: strapping pull-up on its line, then on to J13
        r_s2 = find('R', '+3V3', 'GPIO2')
        p = pin('U4', '16'); xr = x - 43.18
        S.wire(p, (xr, p[1]), (xr - 5.08, p[1]))
        vup(r_s2, (xr, p[1]), '+3V3')
        lab('GPIO2', (xr - 5.08, p[1]))
        # GPIO8: strapping pull-up, status LED (active low) and J7, all rising from its line
        r_l = find('R', '+3V3', 'LED_STAT'); d_l = find('D', 'LED_STAT', 'STATUS_LED')
        r_s8 = find('R', '+3V3', 'STATUS_LED')
        q = pin('U4', '7'); xp, xd = x - 40.64, x - 60.96
        S.wire(q, (xp, q[1]), (xd, q[1]))
        vup(r_s8, (xp, q[1]), '+3V3')
        an = orient(d_l, '1', (xd, q[1]), '2', (0, -1))         # cathode on the GPIO8 line, anode up
        jn = at(an, 0, -2.54)
        S.wire(an, jn)
        rt = orient(r_l, pin_of(r_l, 'LED_STAT'), jn, pin_of(r_l, '+3V3'), (0, -1))
        S.wire(rt, at(rt, 0, -2.54)); port('+3V3', *at(rt, 0, -2.54))
        put_pin('J7', '1', at(jn, -7.62))
        S.wire(pin('J7', '1'), jn)
        j2 = pin('J7', '2')
        S.wire(j2, (xd - 5.08, j2[1]), (xd - 5.08, q[1]), (xd, q[1]))
        S.wire((xd - 5.08, q[1]), (xd - 7.62, q[1])); lab('STATUS_LED', (xd - 7.62, q[1]))
        # GPIO9 = BOOT: runs further left than GPIO8's parts, pull-up up, button down
        _boot('U4', '8', x - 91.44, x - 99.06)
        S.note("GPIO map (D3): USB 18/19, UART0 20/21 -> RS485 or J3, I2C 6/7, sensors 0/1 (ADC1), VBAT_SENSE 3,\n"
               "nRAIL_EN 5, LED 8 (low = on), BOOT 9, spares 2/4 -> J13, 10 -> RS485 DE/RE and J5.\n"
               "Straps: GPIO2, GPIO8 and GPIO9 must be high at reset (pull-ups on their lines).\n"
               "J7 (not fitted): off-board LED, pin 1 = anode, pin 2 = cathode.\n"
               "%s/%s close to module pin 1. U.FL antenna: module end at the board edge." % tuple(cs),
               x - 96.52, y + 35.56, 1.0)


# ================================================================ connectors
def _side(ref, k, length=2.54):
    """Connector power pin between signal pins: short stub to a sideways port whose name is written
    horizontally beyond it (a rotated port's own name would run up and down across the neighbouring
    rows). The stub is two segments so the relief pass doesn't bundle it onto a bar across the signals."""
    S = B.S
    nn = net(ref, k); p = pin(ref, k); dx, dy = S.pin_dir(ref, k)
    e = at(p, dx * length, dy * length)
    S.wire(p, at(p, dx * 1.27, dy * 1.27), e)
    kind = B.RAIL[nn]
    S.power(kind, e[0], e[1], rot=S._power_rot(kind, (-dx, -dy)))
    S.symbols[-1]['hide_value'] = True
    SIDE.append((S.symbols[-1], nn, dx))


SIDE = []


def finish():
    """After arrange(): write each sideways connector port's name beside it. Done last, as text, because the
    relief pass would otherwise slide a note away from the port it names."""
    S = B.S
    for sym, nn, dx in SIDE:
        S.note(nn, sym['x'] + dx * 3.81, sym['y'] + 0.635, 1.27, justify='right' if dx < 0 else 'left')


def _jumper(jp, c):
    """3-pad solder jumper with its common pad (2) on `c`, pads 1 and 3 above and below, ending in labels/ports."""
    S = B.S
    for rot in (0, 90, 180, 270):
        _unplace(jp); put_pin(jp, '2', c, rot=rot)
        if abs(pin(jp, '1')[0] - pin(jp, '3')[0]) < 1e-6 and pin(jp, '1')[0] < c[0]:
            break
    for k in ('1', '3'):
        q = pin(jp, k); up = q[1] < c[1]
        e = at(q, 0, -2.54 if up else 2.54)
        nn = net(jp, k)
        if nn in B.RAIL and up:
            S.wire(q, e); port(nn, *e)
        elif nn in B.RAIL:                           # supply below the jumper: step aside to an upright port
            f = at(e, -5.08); S.wire(q, e, f); port(nn, *f)
        else:
            f = at(e, -5.08); S.wire(q, e, f); lab(nn, f)


def conn(x, y):
    S = B.S
    title = ("SENSOR CONNECTORS J2, J3 AND SPARE GPIO HOLES J5" if LORA else
             "SENSOR CONNECTORS J2, J3 AND SPARE GPIO10 J5")
    with S.block(title):
        jx, jy = x + 60.96, y
        # ---- J2 pins 1-5: GND, SDA, SCL, 3V3_SW, GND; I2C pull-ups on their lines
        put('J2', jx, jy)
        _side('J2', '1'); _side('J2', '4'); pwr_pin('J2', '5', 'GND')
        r_sda, r_scl = find('R', '+3V3_SW', 'I2C_SDA'), find('R', '+3V3_SW', 'I2C_SCL')
        sda, scl = pin('J2', '2'), pin('J2', '3')
        S.wire(sda, (jx - 25.4, sda[1]), (jx - 30.48, sda[1])); lab('I2C_SDA', (jx - 30.48, sda[1]))
        vup(r_sda, (jx - 25.4, sda[1]), '+3V3_SW')
        S.wire(scl, (jx - 45.72, scl[1]), (jx - 50.8, scl[1])); lab('I2C_SCL', (jx - 50.8, scl[1]))
        vup(r_scl, (jx - 45.72, scl[1]), '+3V3_SW')
        # ---- J12 pins 6-10: S1, 3V3_SW, GND, S2, 3V3_SW; each input's pull-up and filter on its line
        put('J12', jx, jy + 25.4)
        _side('J12', '2'); _side('J12', '3'); _side('J12', '5')
        s1, s2 = pin('J12', '1'), pin('J12', '4')
        r1, c1 = find('R', '+3V3_SW', 'SENS1'), find('C', 'SENS1', 'GND')
        r2, c2 = find('R', '+3V3_SW', 'SENS2'), find('C', 'SENS2', 'GND')
        v1 = (jx - 40.64, s1[1])
        S.wire(s1, v1, (jx - 45.72, s1[1])); lab('SENS1', (jx - 45.72, s1[1]))
        vup(r1, v1, '+3V3_SW')
        vdown(c1, v1, top_net='SENS1', bottom='GND')
        yl, xc = s1[1] + 17.78, jx - 27.94
        v2 = (jx - 50.8, yl)
        S.wire(s2, (xc, s2[1]), (xc, yl), v2, (jx - 55.88, yl)); lab('SENS2', (jx - 55.88, yl))
        vup(r2, v2, '+3V3_SW')
        vdown(c2, v2, top_net='SENS2', bottom='GND')
        # ---- J3 pins 1-5: each of pins 2-4 wired to its selection jumper (A/RX, B/TX, 5V/3V3)
        jx3 = jx + 101.6
        put('J3', jx3, jy)
        _side('J3', '1'); pwr_pin('J3', '5', 'GND')
        for jp, k, yrow, xcom, xt in (('JP2', '2', jy - 15.24, jx3 - 48.26, jx3 - 17.78),
                                      ('JP3', '3', jy, jx3 - 30.48, None),
                                      ('JP5', '4', jy + 15.24, jx3 - 48.26, jx3 - 20.32)):
            p = pin('J3', k)
            if xt is None: S.wire(p, (xcom, yrow))
            else: S.wire(p, (xt, p[1]), (xt, yrow), (xcom, yrow))
            _jumper(jp, (xcom, yrow))
        # ---- J13 pins 6-10: spare GPIOs
        put('J13', jx3, jy + 30.48)
        for kk in ('1', '4'): term('J13', kk, net('J13', kk), 5.08)
        _side('J13', '2'); _side('J13', '3'); _side('J13', '5')
        # ---- J5: spare GPIO holes / pads
        put('J5', jx3 + 30.48, jy + 55.88)
        for kk, nn in sorted(NETOF['J5'].items(), key=lambda t: int(t[0])):
            if nn == 'NC': S.nc('J5', kk)
            elif nn in B.RAIL: _side('J5', kk)
            else: term('J5', kk, nn, 5.08)
        S.note("J2 (main) and J3 share one layout, pins 1-10: J2 = J2 + J12, J3 = J3 + J13, each two XY308-2.54-5P blocks.\n"
               "  J2: 1 GND  2 SDA  3 SCL  4 3V3_SW  5 GND  6 S1  7 3V3_SW  8 GND  9 S2  10 3V3_SW\n"
               "  J3: 1 GND  2 A/RX  3 B/TX  4 5V/3V3_SW  5 GND  6 %s  7 3V3_SW  8 GND  9 %s  10 3V3_SW\n"
               "JP2/JP3: J3 pin 2 = RS485 A, pin 3 = B as delivered (bridged 1-2); cut and bridge 2-3 for UART0 RX/TX (U5 then left off).\n"
               "JP5: J3 pin 4 = VBUS (5 V, only while USB or solar is present) as delivered; cut and bridge 2-3 for 3V3_SW.\n"
               "Fitted: %s (S1 pull-up, e.g. DS18B20) and %s (S2 filter, analog); %s and %s are options, not fitted.\n"
               "Firmware: switch +3V3_SW on (nRAIL_EN low) before any I2C or sensor access."
               % (net('J13', '1'), net('J13', '4'), r1, c2, r2, c1),
               x - 5.08, y + 81.28, 1.0)


# ================================================================ RS485
def rs485(x, y):
    S = B.S
    with S.block("RS485 / MODBUS (FITTED; OMIT TO SAVE COST)"):
        put('U5', x, y)
        de = net('U5', '3')
        term('U5', '1', 'RXD0', 5.08); term('U5', '4', 'TXD0', 5.08)
        p2, p3 = pin('U5', '2'), pin('U5', '3')
        j2, j3 = at(p2, -2.54), at(p3, -2.54)
        S.wire(p2, j2); S.wire(p3, j3); S.wire(j2, j3)
        vd = (x - 27.94, p3[1])
        S.wire(j3, vd, (x - 33.02, p3[1])); lab(de, (x - 33.02, p3[1]))
        r_de = find('R', de, 'GND')
        vdown(r_de, vd, top_net=de, bottom='GND')
        v = pin('U5', '8')
        m = at(v, 0, -7.62); t = at(v, 0, -10.16)
        S.wire(v, m, t); port('+3V3_SW', *t)
        c_v = find('C', '+3V3_SW', 'GND', value='100nF')
        S.wire(m, at(m, -10.16)); vdown(c_v, at(m, -10.16), top_net='+3V3_SW', bottom='GND')
        term('U5', '5', 'GND')
        # A and B lines spread apart so bias, termination and surge parts sit between them
        pa, pb = pin('U5', '6'), pin('U5', '7')
        yA, yB = y - 20.32, y + 2.54
        xb, xt, xd, xe = x + 33.02, x + 45.72, x + 58.42, x + 71.12
        S.wire(pa, at(pa, 12.7), (pa[0] + 12.7, yA), (xb, yA), (xt, yA), (xd, yA), (xe, yA))
        S.wire(pb, at(pb, 15.24), (pb[0] + 15.24, yB), (xb, yB), (xt, yB), (xd, yB), (xe, yB))
        lab('RS485_A', (xe, yA), 'right'); lab('RS485_B', (xe, yB), 'right')
        r_bh, r_bl = find('R', '+3V3_SW', 'RS485_A'), find('R', 'RS485_B', 'GND')
        vup(r_bh, (xb, yA), '+3V3_SW')
        vdown(r_bl, (xb, yB), top_net='RS485_B', bottom='GND')
        # termination: 120R + JP4 in series, A to B
        r_t = find('R', 'RS485_A', 'RS485_TERM')
        mt = vdown(r_t, (xt, yA), top_net='RS485_A')
        S.wire(mt, at(mt, 0, 2.54))
        jb = orient('JP4', pin_of('JP4', 'RS485_TERM'), at(mt, 0, 2.54), pin_of('JP4', 'RS485_B'), (0, 1))
        S.wire(jb, (xt, yB))
        # PSM712 surge clamp, A to B, common pad to GND
        top = at((xd, yA), 0, 5.08)
        S.wire((xd, yA), top)
        a2 = orient('D5', '1', top, '2', (0, 1))
        if abs(a2[1] - yB) > 1e-6: S.wire(a2, (xd, yB))
        cp = pin('D5', '3'); sx = 1 if cp[0] > xd else -1
        ce = at(cp, 2.54 * sx); S.wire(cp, ce); drop('GND', ce, 2.54, up=False)
        S.note("Fitted by default: J3 pin 2 = A, pin 3 = B via JP2/JP3 (D29). A board without Modbus can leave out\n"
               "U5, %s, %s, %s, %s, %s, D5 and J3 (see COST-ESTIMATE.txt). %s = DE/RE (high = transmit;\n"
               "%s holds it low = receive). %s/%s bias the idle bus; bridge JP4 for 120R termination.\n"
               "RS485 sensors can take 5 V from J3 pin 4 (JP5) while USB or solar is present."
               % (c_v, r_de, r_bh, r_bl, r_t, de, r_de, r_bh, r_bl),
               x - 33.02, y + 30.48, 1.0)


# ================================================================ LoRa radio
def lora(x, y):
    S = B.S
    with S.block("LORA RADIO: AI-THINKER RA-01SH (SX1262)"):
        put('U6', x, y)
        signals('U6', skip=('15', '4'))
        v = pin('U6', '3')
        m = at(v, 0, -15.24); t = at(v, 0, -17.78)
        S.wire(v, m, t); port('+3V3_RF', *t)
        S.wire(m, at(m, 10.16), at(m, 17.78))
        cs = refs('C', '+3V3_RF', 'GND')
        vdown(cs[0], at(m, 10.16), top_net='+3V3_RF', bottom='GND')
        vdown(cs[1], at(m, 17.78), top_net='+3V3_RF', bottom='GND')
        term('U6', '2', 'GND')
        # NSS (top row) and RESET pull-ups on their lines; RESET runs further left, clear of NSS's label
        r_nss, r_rst = find('R', '+3V3_RF', 'LORA_NSS'), find('R', '+3V3_RF', 'LORA_RST')
        pn = pin('U6', '15')
        S.wire(pn, (x - 27.94, pn[1]), (x - 33.02, pn[1])); lab('LORA_NSS', (x - 33.02, pn[1]))
        vup(r_nss, (x - 27.94, pn[1]), '+3V3_RF')
        pr = pin('U6', '4')
        S.wire(pr, (x - 50.8, pr[1]), (x - 55.88, pr[1])); lab('LORA_RST', (x - 55.88, pr[1]))
        vup(r_rst, (x - 50.8, pr[1]), '+3V3_RF')
        # the radio's own regulator U7 (L18)
        lx, ly = x - 116.84, y - 7.62
        a = (lx, ly)
        drop('VSYS', a, 2.54)
        c_in = find('C', 'VSYS', 'GND', value='1uF')
        vdown(c_in, at(a, 5.08), top_net='VSYS', bottom='GND'); S.wire(a, at(a, 5.08))
        put_pin('U7', '1', at(a, 15.24))
        S.wire(at(a, 5.08), pin('U7', '1'))
        en = pin('U7', '3')
        S.wire(en, (en[0] - 2.54, en[1]), (en[0] - 2.54, ly))
        term('U7', '2', 'GND'); S.nc('U7', '4')
        vo = pin('U7', '5')
        S.wire(vo, at(vo, 7.62)); drop('+3V3_RF', at(vo, 7.62), 2.54)
        S.note("Ra-01SH (L2): SX1262 with crystal, 803-930 MHz, IPEX socket for the antenna (pad 1 ANT unused).\n"
               "The module drives its own RF switch from DIO2 (TXEN = DIO2 inside; RXEN not connected), so\n"
               "TXEN, RXEN, DIO2 and DIO3 are left open. Own always-on regulator U7 (+3V3_RF, L18): isolates the\n"
               "radio from WiFi load steps; LoRaMesher sleeps it over SPI, never by power. %s/%s at pin 3, %s at U7.\n"
               "%s keeps the radio deselected and %s keeps it out of reset while the ESP32 boots or sleeps.\n"
               "Firmware: LoRaMesher/RadioLib defaults fit (DC-DC regulator, no TCXO, DIO2 as RF switch) (L6)."
               % (cs[0], cs[1], c_in, r_nss, r_rst),
               x - 116.84, y + 35.56, 1.0)
