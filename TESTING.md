# Testing the Frugal-IoT V0.3 LoRa board

This guide is for whoever has a newly made V0.3 LoRa board in their hands. It checks **the board**, not
the sensors or the mesh software: a reading or a radio link that is "about right" and changes when it
should is a pass. Calibration and range optimisation are not part of this.

V0.3 is the sensor board (V0.2 / V0.4, [frugal-iot-hw-sensor](https://github.com/mitra42/frugal-iot-hw-sensor))
with an ESP32-S3 in place of the C3 and an Ai-Thinker Ra-01SH (SX1262) LoRa radio added (DECISIONS L1–L30).
The power circuit, connectors and sensor inputs are the sensor board's, and the sensor board's own
TESTING.md has been through them on V0.2. So the steps that matter most here are the ones marked
**new in V0.3**, and above all **Part D, the radio**: the radio's own 3.3 V rail (+3V3_RF), the SPI and
control lines to the radio, transmit and receive between two boards, and a working mesh with a gateway.

Work through the Parts **in order**. Each one depends on the ones before it. If a step fails, stop
there and report it: carrying on only produces confusing results, and on the power steps it can
damage the board or the cell.

## Before you start

**You need:**

- **At least two V0.3 boards** for Part D (a radio can only be tested against another radio), three
  for the mesh step (D7).
- For every board: **a LoRa antenna for your band** on the Ra-01SH's U.FL socket, and a 2.4 GHz WiFi
  antenna on the ESP32 module's U.FL socket (README "Antennas"). In Australia the band is 915 MHz.
- Optional but useful: a **reference LoRa board** that Frugal-IoT already supports with an SX1262, e.g. a
  Heltec WiFi LoRa 32 V3. If a link between two V0.3 boards fails, the reference tells you which board
  is at fault.
- A USB-C cable that carries data, and a computer with PlatformIO.
- A USB power meter (the in-line kind that shows volts and amps), between the computer or charger
  and the board.
- A multimeter with a DC mA range, ideally a µA range too.
- A single-cell LiPo with bare leads for the J4 screw terminal, one per board for Parts D6 and D7.
- Sensors for Part F: an SHT3x (I2C), a DS18B20 (OneWire), a capacitive soil sensor (analog).
- Optional, for Step B4: a way to put 5 V on the J6 (SOLAR 5V) screw terminal, e.g. a USB-A to
  screw-terminal adapter, fed through the USB power meter.
- Later (Part G): an RS485 soil probe.

**You do not need** a bench power supply or any RF test equipment.

**Number your boards.** Write a number on the back of each board with a marker, and give that
number in every report. In Part D also say which board was transmitting and which receiving.

## Five warnings

1. **Never run LoRa firmware without the LoRa antenna fitted** (new in V0.3). The SX1262 can be damaged
   transmitting into an open socket. Fit it before Step C2, and leave it on. The same goes for the WiFi
   antenna once the board runs WiFi.
2. **Two U.FL sockets, two different antennas** (new in V0.3). The one on the ESP32 module (top-left)
   is 2.4 GHz WiFi; the one on the Ra-01SH (bottom edge, middle) is sub-GHz LoRa. They take the same
   plug, and the wrong antenna on either still "works", badly. Label the cables.
3. **Use your region's band.** The frequency is set in firmware (`SYSTEM_LORAMESHER_FREQUENCY`): 915 in
   Australia, 868 in Europe and Kenya, 865–867 in India, 923 in Indonesia. Every board in a test must
   use the same one.
4. **Do not power the board from J6 and the USB-C at the same time.** J6 (SOLAR 5V) is wired straight
   to the USB 5 V line (VBUS); a supply on it would push current back into whatever is on the USB-C.
5. **Cell polarity.** J4 pin 1 is cell **+**, marked "+" and "−" at J4 on both sides. The red lead goes
   to "+". Check twice before tightening the screws. **J3 pin 4 is 5 V, not 3.3 V**, as delivered
   (jumper JP5): do not connect a 3.3 V-only device to it.

## How to report

For each step send: **board number(s), step number, what you saw, and the actual numbers you measured**
(not "about right"). For radio steps that means the numbers the test program prints: RSSI, SNR,
frequency error, packets sent and lost. Take a photo if anything looks physically different from what
the step describes. Appendix C is a results sheet you can copy.

## Where to measure

Every supply rail has a round gold test pad on the top of the board, between the ESP32 module and the
charger, labelled with its name. Black probe on the **GND** pad for every voltage in this guide.

| Rail | What it is | Test pad | Expect |
|---|---|---|---|
| VBUS | USB / J6 5 V | VBUS | ~5.0 V with USB in, 0 V without |
| VSYS | input to both 3.3 V regulators | VSYS | VBUS − ~0.3–0.5 V on USB; ≈ VBAT on battery only |
| VBAT | cell + | VBAT | the cell voltage, 3.0–4.2 V |
| +3V3 | ESP32 regulator (U3), always on | +3V3 | 3.25–3.35 V |
| +3V3_RF | radio regulator (U7), always on (**new in V0.3**) | +3V3_RF | 3.25–3.35 V, whatever the ESP32 is doing |
| 3V3_SW | switched sensor rail | +3V3_SW | 0 V when off, same as +3V3 when on |
| VBAT_SENSE | battery divider to GPIO6 | none: the firmware reports it | VBAT / 2 |

Connector pins, as printed on the back of the board:

- **J2/J12** (sensors, left end seen from the top, pin 1 at the top): 1 G · 2 SDA · 3 SCL · 4 V ·
  5 G · 6 4 · 7 V · 8 G · 9 5 · 10 V.
- **J3/J13** (right end seen from the top, pin 1 at the bottom): 1 G · 2 A · 3 B · 4 5V · 5 G ·
  6 1 · 7 V · 8 G · 9 2 · 10 V.

G = GND, V = 3V3_SW, 5V = J3 pin 4 (VBUS as delivered), and a bare number is a GPIO: "4" and "5" are the
two sensor inputs S1 (GPIO4) and S2 (GPIO5), "1" and "2" the spares on J13. The board's top silkscreen
numbers only pins 1 and 10 of each block. The radio's pins (GPIO8–14) are not on any connector.

---

# Part A — Before applying power

## A1 — Look at it

Compare the board with `PCB-LAYOUT.pdf`. Look for: missing parts, parts turned the wrong way (pin-1
dots on U1, U2, U3, U5, U7, Q1/Q2, the band on D3 and D6), solder bridges between the fine pins of U1
and the USB-C, and the through-hole connectors (J2, J12, J3, J13, J4, J6) soldered on every pin.

**New in V0.3:** the Ra-01SH (U6, the small shielded module in the middle of the bottom edge) is
soldered on all 16 edge pads, with no bridges between them and its U.FL socket facing the bottom edge;
**U3 and U7** (the two five-pin regulators, U7 beside the radio) are both fitted and sit squarely on
their pads (JLCPCB had them rotated in the first preview, DECISIONS L30); the ESP32-S3 module (U4) is
soldered along all three sides.

Solder jumpers as delivered: **JP1 open** (250 mA charging), **JP2 and JP3 bridged on pads 1–2**
(RS485 on J3), **JP4 open** (no RS485 termination), **JP5 bridged on pads 1–2** (5 V on J3 pin 4).
J5 (spare-GPIO holes), J7, R17 and C11 are not fitted. That is correct.

**Report:** anything that differs, with a photo. A close photo of the Ra-01SH's pads is worth sending
even if it looks fine.

## A2 — No shorts on the power rails

No USB, no cell. Multimeter on resistance (Ω). Black probe on the GND pad, red probe on each of the
VBUS, VSYS, VBAT, +3V3, +3V3_SW and **+3V3_RF** pads in turn.

**Pass:** every reading is well above 100 Ω (kΩ or more is normal; it may creep up as capacitors
charge from the meter). **Fail:** under about 10 Ω on any rail is a short. Stop and report.

Also check +3V3 to VBUS, and +3V3_RF to +3V3 (red on one pad, black on the other): neither a short.
+3V3 and +3V3_RF are separate rails, from separate regulators.

---

# Part B — Power, before any firmware

The module comes blank, so no LED on D4 is expected yet. These steps check the power circuit alone.

## B1 — USB only (no cell)

Plug the board into a USB charger or computer **through the USB power meter**.

**Read:** the current on the USB meter, and VBUS, VSYS, +3V3, **+3V3_RF**, 3V3_SW at their pads, and
J3 pin 4.

**Pass:** +3V3 and +3V3_RF both 3.25–3.35 V; J3 pin 4 the same as VBUS; the current settles at a few
tens of mA or less. 3V3_SW may read about 2 V rather than 0 V on a blank module (on the sensor board the
ROM bootloader holds the UART TX pin high, which feeds the switched rail through the RS485 chip U5; the
firmware releases it). Report what it reads. The red (D1) and green (D2) charge LEDs may flicker or
both glow with no cell fitted: normal for the TP4056.
**Fail:** either 3.3 V rail missing or wrong, the meter shows hundreds of mA, or anything gets hot (touch
U3 and U7, the regulators; U1, the charger; D6, the zener). Unplug at once.

## B2 — Battery only

Unplug USB. Check the cell polarity (warning 5), then connect the cell to J4.

**Read:** VBAT, VSYS, +3V3, +3V3_RF, 3V3_SW, and J3 pin 4.

**Pass:** VSYS within ~0.1 V of VBAT; +3V3 and +3V3_RF 3.25–3.35 V (below a cell of about 3.4 V they
follow the cell down, a little lower: expected); J3 pin 4 at 0 V; charge LEDs off.
**If there is nothing at all on VSYS:** plug the USB in for a few seconds and out again, then
re-measure (the protection chip can start up disconnected). Report it if that was needed.

## B3 — USB and battery: charging

With the cell in, plug USB in through the USB power meter.

**Pass:** red LED (D1) on while charging; the USB meter shows roughly 250 mA plus what the board uses;
VBAT rises slowly over minutes. When the cell is full the red LED goes out and the green (D2) comes on.
**Report:** the USB current and VBAT at the start, and (if you let it finish) VBAT and the time when
green came on.

## B4 — 5 V on J6 instead of USB (optional)

**USB-C unplugged** (warning 4). Put 5 V on J6 ("+" / "−", SOLAR 5V). Repeat B1's measurements, and
with a cell in, B3's. **Pass:** the same as through USB-C.

The solar-panel clamp test (sensor board TESTING.md, B5) applies here unchanged; it is the same D6.

---

# Part C — Firmware and the processor

The board needs its own PlatformIO env, which is not yet in the Frugal-IoT library: see Appendix A.
This guide calls it **`fiot03`**.

## C1 — The computer sees the board

USB-C to the computer, cell out. On a Mac run `ls /dev/cu.usbmodem*`. A new entry should appear when
the board is plugged in and vanish when it is unplugged. A blank ESP32-S3 shows up as a USB serial
device straight away; no driver is needed.

**If not:** try another cable. If still nothing, hold **BOOT**, press and release **RESET**, then
release BOOT, and look again.

## C2 — Flash blinken: LED and serial

LoRa antenna on (warning 1). Build and upload `blinken` for the `fiot03` env:

```
pio run -e fiot03 -t upload
pio device monitor
```

**Pass:** the upload finishes; the green status LED (D4) blinks; the monitor shows the Frugal-IoT
start-up messages and `FrugalIoT Starting Loop`. **If the build complains about flash size**, the env
is set up for an 8 MB module: this board's module (ESP32-S3-WROOM-1U-**N4**) has 4 MB (Appendix A).

## C3 — Buttons

- Press **RESET**: the board restarts (on a Mac the monitor may need reconnecting).
- **BOOT + RESET** (C1): the board stays in the bootloader and nothing blinks. RESET alone returns it to
  normal.

## C4 — The switched sensor rail (3V3_SW) and the radio rail

Multimeter on the +3V3_SW pad.

- **Hold RESET down:** 3V3_SW reads ~0 V (R10 holds the rail off while GPIO15 is not driven).
- **Release:** within a second or two of start-up it rises to the same as +3V3.

Then move the probe to **+3V3_RF** and repeat: it stays at 3.25–3.35 V **throughout**, reset held or not
(new in V0.3: the radio's rail never switches off).

**Report:** all four readings.

## C5 — WiFi and the dashboard

Use a `fiot03` build with the org and project set (Appendix B). On first boot the board offers its
own WiFi network (the captive portal). Join it from a phone, choose your WiFi and enter its password.

**Pass:** the board joins your WiFi, connects to `frugaliot.naturalinnovation.org`, and appears in the
dashboard under your org / project. **Report:** the RSSI the board reports and roughly how far it is
from the access point. This checks the **WiFi** antenna and socket; the LoRa radio comes next.

---

# Part D — The LoRa radio (new in V0.3)

This is the point of the board. D1–D2 test one board on its own; D3–D6 test pairs of boards with the
LoRa test program (Appendix A says what it must report); D7 tests the real Frugal-IoT mesh.

All boards on the same band (warning 3), LoRa antennas on, antennas vertical, at least 2–3 m apart on
the bench (much closer and the receiver is overloaded: very strong but noisy readings).

## D1 — The radio answers on SPI

One board. Flash the LoRa test program and open the monitor. At start-up it initialises the radio and
prints the result.

**Pass:** the radio is found and initialised (RadioLib status 0), and the program reports the band it
is set to.
**Fail:** the program prints an error. Report the number and the text. As a guide (RadioLib's error
codes; check the program's own message):

| Error | Most likely |
|---|---|
| chip not found (−2) | SPI lines: NSS (GPIO8), SCK (9), MOSI (10), MISO (11); no +3V3_RF; or the Ra-01SH's pads (A1) |
| SPI command timeout (−705) | BUSY (GPIO13) not read, or the radio held in reset: RESET (GPIO12), R23 |
| SPI command failed / invalid (−706, −707) | the firmware has a TCXO voltage set: **this module has a crystal, no TCXO** (DECISIONS L6). A Heltec env copied unchanged does this |

If it fails, measure +3V3_RF again with the program running. Then try a second board before blaming
the design.

## D2 — The radio's supply holds up while it transmits

One board, on USB, transmitting continuously at full power (+22 dBm) from the test program's
transmit-only mode. Multimeter on **+3V3_RF**, and watch the USB meter.

**Pass:** +3V3_RF stays above 3.2 V; the USB current rises by roughly 100–130 mA while transmitting
(the SX1262 at +22 dBm); U7 gets no more than warm. Repeat on the cell alone (VBAT around 3.7 V):
+3V3_RF stays above 3.2 V and the board does not restart.
**Report:** +3V3_RF and the current, idle and transmitting, on USB and on the cell.

## D3 — Two boards talk: ping-pong

Two boards, A and B, with the test program in ping-pong mode: A sends a numbered packet every few
seconds, B receives it and answers, A receives the answer. Both print, per packet: sequence number,
RSSI, SNR, frequency error, and running counts of sent, received and lost.

Run at least 100 exchanges at the program's default (low) power, boards 2–5 m apart.

**Pass:** no more than one or two lost out of 100, in both directions; RSSI somewhere between about
−30 and −70 dBm; SNR above about +5 dB.

**Frequency error** (new in V0.3): the Ra-01SH has a plain crystal, so each board is a few kHz off.
At 915 MHz expect up to about ±10–20 kHz between two boards. Report it. A pair more than about 30 kHz
apart is likely to lose packets, and points at one board's crystal; the reference board, or a third
board, shows which.

**Then swap roles** (B sends, A answers) and repeat. A board that sends fine but receives nothing
points at DIO1 (GPIO14), the receive interrupt; one that receives but is never heard points at its
transmit path. Either way, check with a third board or the reference board before reporting.

**Test every board** against the same partner (board 1, or the reference board), so that a fault can
be pinned on one board. Report the numbers for each pair.

## D4 — Transmit power steps

Same two boards. The test program steps the sender's power through +2, +10, +17 and +22 dBm, sending
20 packets at each. Note the receiver's average RSSI at each step.

**Pass:** the RSSI rises with the power, by roughly the same number of dB (within 3–4 dB: reflections
off the bench move it about). **Fail:** RSSI hardly changes between steps, or drops at high power:
that points at the module's own antenna switch (driven from DIO2, set by firmware) or a poor antenna
connection. **Report:** the four RSSI values, and do it in both directions.

The receiver may be overloaded at +22 dBm on a bench. If its RSSI flattens off at the top, move the
boards further apart and repeat.

## D5 — Antenna check

Ping-pong (D3) running. Unplug the LoRa antenna on the **receiving** board only (never the sender's,
warning 1). RSSI should fall by 20 dB or more, or packets stop. Plug it back in: RSSI returns.

This confirms the signal really goes through the U.FL socket and antenna, not leaking in some other
way, and gives a figure to compare antennas by. **Report:** RSSI with and without.

## D6 — Range, outdoors

Two boards on cells, each in its enclosure if you have one, antennas vertical. Leave board A fixed
(ideally a metre or two up), carry board B away with the test program in ping-pong mode at its default
power. Note the distance at which packets start to be lost, and at which they stop. Then repeat at
+22 dBm (check your region's limit with your antenna's gain first: README "Antennas").

There is no pass mark: this gives a baseline to compare boards, antennas and enclosures. If you have a
reference board, do the same walk with it in place of board B.
**Report:** both distances at both powers, the RSSI and SNR at the edge, the antennas used, the
terrain (open field, trees, buildings, line of sight or not), and the height of each board.

## D7 — The mesh, with a gateway

Three boards, all flashed with Frugal-IoT's `loramesher` example for the `fiot03` env (Appendix A),
same band, same org / project. This is the real software, not the test program.

1. **Gateway (board 1):** has WiFi credentials and is within reach of WiFi. Powered from USB.
2. **Node (board 2):** no WiFi credentials, or out of WiFi range. On a cell. Within LoRa range of board 1.
3. **Relay test (board 3, optional):** no WiFi, placed where it can hear board 2 but not board 1 (try
   another room or building, and confirm with the test program from D3 first).

**Pass:** boards 2 and 3 appear on the dashboard and their readings update, through board 1. With
board 3 in place, its traffic is relayed by board 2 (the monitor or dashboard shows the route).
Switch board 2 off: board 3 drops out; back on, board 3 returns within a few minutes.
**Report:** how long each node took to appear, whether readings arrived regularly for an hour, and
anything the monitor shows about routes or hop counts.

## D8 — Frequency drift with temperature (optional)

Ping-pong running. Note the frequency error, then warm one board (sun, or in your hand for a few
minutes), or cool it (a fridge, in a plastic bag), and note it again. Expect a few kHz of change. This
matters only for slow, long-range settings (high spreading factor, narrow bandwidth); at Frugal-IoT's
SF7 / 125 kHz it is no problem. **Report:** the frequency error and roughly the temperatures.

---

# Part E — Power paths and sleep with the board running

Flash the `loramesher` example (as D7, as a node, not a gateway) unless a step says otherwise.

## E1 — The three power sources

For each line, set up the power, let the board run for a minute, and record:

| Source | Board runs and reports? | +3V3 | +3V3_RF | VBAT (meter) | battery (reported) | current |
|---|---|---|---|---|---|---|
| USB only, no cell | | | | | (meaningless) | USB meter |
| Cell only | | | | | | multimeter in series with the cell (mA) |
| USB + cell | | | | | | USB meter |

**Pass:** it runs on all three; with a cell, the reported battery voltage is within 0.1 V of the
multimeter's VBAT (this checks the 1M/1M divider on GPIO6).

## E2 — Change source while running

1. Running on USB + cell: **unplug USB**. The board must keep running (watch the dashboard, or the LED).
2. Running on the cell: **plug USB back in**. It must keep running and the red charge LED come on.

**Fail:** the board restarts on either change.

## E3 — No restart while transmitting on a low cell

Test program sending at +22 dBm (D2's transmit-only mode) on a part-discharged cell (VBAT 3.5–3.6 V
under load) for ten minutes. **Pass:** no restarts. **Report:** VBAT and +3V3_RF during transmit. The
regulators follow the cell down below about 3.4 V (DECISIONS L18); the ESP32 runs to 3.0 V and the
radio to 2.7 V, so a restart above about 3.3 V means something is wrong.

## E4 — 3V3_SW off while asleep

Watch the +3V3_SW pad on a node that sleeps between readings. **Pass:** 3V3_SW at +3V3 while the
sensors are being read, ~0 V between readings. +3V3_RF stays up throughout.

## E5 — Sleep current

Cell only, multimeter in series with the cell. Use the meter method from the sensor board's TESTING.md
D5 (start on mA; clip a wire across the meter while switching to µA; or a 100 Ω resistor, 1 mV = 10 µA,
bridged while the board is awake).

Two cases:

1. **Deep sleep, radio asleep:** the test program's sleep mode, which puts the SX1262 to sleep and then
   the ESP32 in deep sleep. Expect a few tens of µA at most (two regulators at 2 µA each, the radio
   under 2 µA, the ESP32 around 10 µA, the battery divider about 2 µA). About 0.6 mA more means the
   radio was left in standby instead of sleep. Over 0.1 mA otherwise: say which rail is still up.
2. **A mesh node between its slots** (`loramesher`, Power_Lora): LoRaMesher keeps the radio listening on
   its schedule and light-sleeps the ESP32. Report the current between bursts and, if you can, the
   average over a few minutes (VBAT over a day, as in F4, does just as well).

**Report:** both, and the awake current roughly. These feed the open question on the power budget
with LoRa (DECISIONS Q3).

---

# Part F — Sensors

The same as the sensor board's TESTING.md Part E, with this board's pins. "Pass" means a believable
reading that **changes when it should**. All sensors are powered from 3V3_SW ("V"), so they are off
while the board sleeps.

| Sensor | Wiring (J2/J12 pin) | Notes |
|---|---|---|
| SHT3x (I2C) | GND 1, SDA 2, SCL 3, VCC 4 | Pull-ups on the board (R14, R15, on 3V3_SW) |
| DS18B20 (OneWire) on S1 | GND 5, DATA 6 ("4" = GPIO4), VDD 7 | 4.7 kΩ pull-up R16 fitted |
| Soil (analog) on S2 | GND 8, AOUT 9 ("5" = GPIO5), VCC 10 | 100 nF filter fitted |

Firmware: the `sht` and `agri` examples with the `fiot03` env, or `loramesher` with the same sensor
flags (`SENSOR_SHT_WANT`, `SENSOR_DS18B20_PIN=4`, `SENSOR_SOIL_PIN=5`), so the readings also travel over
LoRa through the gateway.

**Pass:** as the sensor board: humidity rises when you breathe on the SHT3x; the DS18B20 rises when
held (−127 or a steady 85 means it is not being read); the soil value changes clearly between air, hand
and water. No soil sensor: jumper J12 pin 9 to pin 8, then to pin 10, and the reading goes to each end
of its range.

## F4 — Overnight on the cell, over LoRa

Leave a node (not the gateway) on a charged cell with sensors, running `loramesher`, reporting through
the gateway. Next day, report the battery voltage at the start and end, and any gaps in the readings on
the dashboard. Gaps here are either power or radio: say which board and when.

## F5 — Spare inputs on J13 (optional)

J13 pins 6 ("1" = GPIO1) and 9 ("2" = GPIO2), with G and V beside them in the same order as J12. Move the soil
sensor to J13 pin 9 and build with `SENSOR_SOIL_PIN=2`. On the S3 neither is a strapping pin.

---

# Part G — RS485 soil probe

Only after A–F pass. As the sensor board's TESTING.md Part F: probe A to J3 pin 2, B to J3 pin 3,
GND to J3 pin 1; J3 pin 4 gives 5 V while USB or solar is present. Termination (JP4) open for a short
cable. Firmware: add `-D SENSOR_SOILMODBUS_WANT` (the RS485 pins are in the env, Appendix A).

**Report:** whether the probe is found, its readings, its make and model, and how it was powered.

---

# Not covered by this plan

- Regulatory measurements (transmit power, occupied bandwidth, spurious emissions, duty cycle): need
  RF test equipment. The board relies on the Ra-01SH module's own design for these.
- Long-term mesh behaviour (many nodes, days, packet loss under load): that is software testing.
- Battery protection trip points, 500 mA charging (JP1), J3 pin 4 on 3V3_SW (JP5), UART mode on J3
  (JP2/JP3), J5 and J7: not the default, or need a bench supply. As the sensor board.

---

# Appendix A — Firmware

## The board's env

The Frugal-IoT library has no env for this board yet. Proposed, following the sensor board's `fiot02`
(DECISIONS L6; pin map L3 as revised in L19):

- Env `[env:fiot03]`, `-D ARDUINO_FIOT03`, OTA suffix `fiot03`.
- Board `esp32-s3-devkitc-1`, but with **4 MB flash** (`board_upload.flash_size = 4MB`) and
  `min_spiffs.csv`: the module is the -N4. No PSRAM. Native USB: `-D ARDUINO_USB_MODE=1`,
  `-D ARDUINO_USB_CDC_ON_BOOT=1`.
- Pins, in the library's `_settings.h` under `ARDUINO_FIOT03`:
  - I2C SDA 17, SCL 18. Sensor rail `SYSTEM_POWER0_PIN` 15 (LOW = on). Battery `SENSOR_BATTERY_PIN` 6,
    divider 2. `LED_BUILTIN` 21, LOW = on.
  - RS485 (Modbus) on J3: RX 44, TX 43, DE 38. Without Modbus, release 43 and 44 instead (on the sensor
    board the ROM left UART0 TX high and back-powered 3V3_SW through U5 in deep sleep; to check here, B1).
  - Sensor inputs per project: S1 = 4, S2 = 5; J13 spares 1, 2.
- LoRa, in `loramesher.cpp` under `ARDUINO_FIOT03` (or as build flags):
  `LORA_CS 8`, `LORA_SCK 9`, `LORA_MOSI 10`, `LORA_MISO 11`, `LORA_RST 12`, `LORA_IRQ 14` (DIO1),
  `LORA_IO1 13` (BUSY), `LORA_RADIO_TYPE loramesher::RadioType::kSx1262`, `-D SYSTEM_LORAMESHER_WANT`,
  and `SYSTEM_LORAMESHER_FREQUENCY` for the region.
  - **No `LORA_TCXO_VOLTAGE`**: the Ra-01SH has a crystal. The Heltec V3 entry sets 1.8 V; copied here
    the radio fails to start (D1).
  - The Heltec entry's comment about a "bizarre swap" of IRQ and BUSY: on the SX1262, RadioLib wants the
    interrupt on DIO1 and the GPIO on BUSY, which is what is above. If D1 times out, try them swapped
    and report which worked.
  - The radio's antenna switch is driven by DIO2; RadioLib sets that by default. No radio power control
    is needed (the rail is always on).

The examples used: `blinken` (C2), `loramesher` (D7, E, F), `sht` and `agri` (F), each with the env
added. The radio is wired to the same GPIOs as the Heltec WiFi LoRa 32 V3, so the Heltec env is a
starting point, but **it cannot be flashed as it is**: it expects 8 MB of flash and sets a TCXO.

## The LoRa test program

A separate sketch, not the `loramesher` example: it drives the radio directly through RadioLib, without
the mesh, so that a fault shows up as a radio fault and not as routing. It needs, for Part D:

- **At start-up (D1):** initialise the SX1262 with the pins above and print the RadioLib status code
  **and its name**, the frequency, bandwidth, spreading factor and power. Defaults the same as
  Frugal-IoT's (SF7, 125 kHz, CR 4/7, sync word, preamble 8; power +6 dBm), band from
  `SYSTEM_LORAMESHER_FREQUENCY`.
- **Ping-pong mode (D3, D5, D6, D8):** one board sends a numbered packet every few seconds; the other
  answers. Both print a line per packet with sequence number, RSSI, SNR and frequency error, and running
  totals of sent, received and lost. A serial command or a build flag decides which board starts.
  The status LED flashes on each packet received, so D6 can be done without a computer.
- **Power steps (D4):** the sender steps through +2, +10, +17, +22 dBm, 20 packets each, and the
  receiver prints the average RSSI at each step.
- **Transmit-only (D2, E3):** continuous transmission at a set power, for measuring the supply.
- **Sleep (E5):** put the SX1262 to sleep, then the ESP32 into deep sleep, waking on a timer.
- Battery voltage (GPIO6) in each line, so E3 and the range walk record it.
- One line per event, in a form that copies straight into a report.

# Appendix B — Reporting to the dashboard

As the sensor board's TESTING.md Appendix B: in the example's folder, `platformio-local.ini` sets the
project, and `platformio-secrets-local.ini` the enrolment secret (never committed). Without the secret
a node is refused at first and can be approved from the dashboard's Nodes card. In a mesh only the
gateway needs WiFi; the nodes are enrolled through it.

# Appendix C — Results sheet

Copy one per board. For Part D, also give the partner board's number.

```
Board number:          Tester:              Date:            Band (MHz):
A1 visual                 pass / fail  notes:
A2 resistances (Ω)        VBUS   VSYS   VBAT   +3V3   3V3_SW   3V3_RF   3V3-VBUS   3V3_RF-3V3
B1 USB only               VBUS   VSYS   +3V3   3V3_RF   3V3_SW   J3 pin 4   I(USB)
B2 cell only              VBAT   VSYS   +3V3   3V3_RF   3V3_SW   J3 pin 4   needed USB to wake? y/n
B3 charging               I(USB) start      VBAT start        time to green     VBAT at green
B4 J6 5 V (optional)      VBUS   +3V3   charging ok? y/n
C1 port appears           y/n      C2 LED + serial  y/n      C3 buttons  y/n
C4 3V3_SW reset / run     ___ V / ___ V      3V3_RF reset / run  ___ V / ___ V
C5 WiFi + dashboard       y/n      RSSI       distance to AP
D1 radio init             status code / text
D2 TX +22 dBm             3V3_RF idle / TX (USB) ___ / ___   (cell) ___ / ___   I idle / TX ___ / ___
D3 ping-pong (partner #)  A→B lost/100   B→A lost/100   RSSI   SNR   freq error (kHz)
D4 power steps (RSSI)     +2: ___   +10: ___   +17: ___   +22: ___   (and reverse)
D5 antenna off / on       RSSI ___ / ___
D6 range                  loss starts / stops at default power ___ / ___ m, at +22 ___ / ___ m
                          antennas:             terrain:            heights:
D7 mesh                   node appears y/n (mins)   relay y/n   readings regular for 1 h y/n
D8 drift (optional)       freq error cold / warm ___ / ___ kHz
E1 USB only               runs y/n  +3V3   3V3_RF   I
E1 cell only              runs y/n  +3V3   3V3_RF   VBAT meter / reported   I
E1 USB + cell             runs y/n  +3V3   3V3_RF   VBAT meter / reported   I
E2 unplug / replug USB    restart? y/n / y/n
E3 TX on low cell         VBAT   3V3_RF   restarts in 10 min
E4 3V3_SW reading / idle  ___ V / ___ V
E5 sleep current          deep sleep ___ µA    mesh node between slots ___ mA   awake ___ mA
F  SHT3x / DS18B20 / soil found y/n, changes y/n         soil air / hand / water
F4 overnight over LoRa    VBAT start / end      gaps
F5 J13 (optional)         works y/n
G  RS485                  probe model     powered from    found y/n   readings
```
