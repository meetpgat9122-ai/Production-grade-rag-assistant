# Kestrel KPB-500 Synchronous Buck Converter

> Fictional sample document created for the techdoc-rag demo project.

## 1. Description

The KPB-500 is a 5 A synchronous step-down (buck) DC-DC converter with integrated high-side and low-side MOSFETs. It accepts an input voltage from 4.5 V to 28 V and regulates an adjustable output from 0.8 V to 12 V. Peak efficiency reaches 95 % at 12 V input, 5 V output and 2 A load. At light load the device enters pulse-frequency modulation (PFM) to keep efficiency high, with a quiescent current of only 40 µA. The shutdown current with EN low is 2 µA. The KPB-500 comes in a 4 mm x 4 mm QFN-16 package with an exposed thermal pad.

Typical applications: 12 V and 24 V industrial rails, point-of-load regulation, set-top boxes and the Kestrel Explorer Board.

## 2. Electrical characteristics

| Parameter | Min | Typ | Max |
|---|---|---|---|
| Input voltage | 4.5 V | | 28 V |
| Output voltage | 0.8 V | | 12 V |
| Continuous output current | | | 5 A |
| Feedback reference voltage | 0.792 V | 0.800 V | 0.808 V |
| Switching frequency (RT open) | | 500 kHz | |
| Adjustable frequency range | 200 kHz | | 2.2 MHz |
| High-side MOSFET on-resistance | | 45 mOhm | |
| Low-side MOSFET on-resistance | | 20 mOhm | |
| Quiescent current (PFM, no load) | | 40 µA | |

## 3. Setting the output voltage

The output voltage is set by a resistor divider from VOUT to FB to GND. The feedback reference is 0.8 V with +/-1 % accuracy over temperature, so

VOUT = 0.8 V x (1 + R1 / R2)

where R1 is the upper resistor (VOUT to FB) and R2 is the lower resistor (FB to GND). For a 5 V output choose R1 = 52.3 kOhm and R2 = 10 kOhm. For 3.3 V choose R1 = 31.6 kOhm and R2 = 10 kOhm. Keep R2 at or below 20 kOhm to limit noise pick-up on the FB node.

## 4. Switching frequency

With the RT pin left open the converter switches at 500 kHz. A resistor from RT to GND sets a different frequency according to RT (kOhm) = 50000 / fSW (kHz). For example, 1 MHz needs a 50 kOhm resistor and 250 kHz needs 200 kOhm. Higher frequencies allow a smaller inductor but increase switching losses. Do not exceed 2.2 MHz.

## 5. Protection features

- Cycle-by-cycle current limit: the high-side switch current is limited to 7.5 A typical.
- Short-circuit protection: after 8 consecutive current-limit cycles the device enters hiccup mode and retries every 12 ms.
- Input under-voltage lockout (UVLO): the converter starts when VIN rises above 4.2 V and stops when VIN falls below 3.9 V.
- Thermal shutdown: switching stops when the junction temperature exceeds 165 °C and restarts after it cools by 20 °C (hysteresis).
- Soft-start: the output ramps up in 2 ms by default; a capacitor on the SS pin extends the ramp at 1 ms per 10 nF.
- Power-good: the open-drain PG pin is released when VOUT is within +/-8 % of its target.

## 6. Component selection

### 6.1 Inductor

Choose the inductance so that the peak-to-peak ripple current is 30 % to 40 % of the maximum load current. For 12 V input, 5 V output at 500 kHz, a 4.7 µH inductor is recommended. The inductor saturation current must be higher than the 7.5 A current limit, and its DC resistance should be below 15 mOhm for good efficiency.

### 6.2 Capacitors

Use at least two 22 µF X7R ceramic capacitors on the output and two 10 µF X7R ceramic capacitors (rated 50 V) on the input. Place a 100 nF bootstrap capacitor between BST and SW.

## 7. Thermal information

The junction-to-ambient thermal resistance (theta JA) is 35 °C/W on a 4-layer JEDEC board with the exposed pad soldered to a ground plane with at least 9 thermal vias. The maximum operating junction temperature is 150 °C. Example: delivering 5 V at 5 A with 92 % efficiency dissipates about 2.2 W, so the junction rises about 77 °C above ambient.

## 8. PCB layout guidelines

1. Place the input capacitors as close as possible to the VIN and PGND pins; this loop carries the fastest current edges.
2. Keep the SW node copper area small to reduce radiated EMI, but wide enough to carry the load current.
3. Route the feedback trace away from the inductor and the SW node, and place the divider close to the FB pin.
4. Connect AGND and PGND at a single point under the device.
5. Use a solid ground plane on the layer below the converter.
