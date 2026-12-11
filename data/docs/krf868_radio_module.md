# Kestrel KRF-868 Long-Range Radio Module

> Fictional sample document created for the techdoc-rag demo project.

## 1. Overview

The KRF-868 is a sub-GHz long-range radio module using chirp spread spectrum (CSS) modulation, with FSK as a fallback mode. It covers the 863 MHz to 870 MHz band (EU868) and the 865 MHz to 867 MHz band (IN865). A separate variant, the KRF-915, covers 902 MHz to 928 MHz. The module measures 16 mm x 18 mm x 2.2 mm and has castellated pads for direct soldering.

## 2. RF characteristics

| Parameter | Value |
|---|---|
| Maximum output power | +20 dBm (100 mW) |
| Default output power | +14 dBm |
| Receiver sensitivity, SF12, 125 kHz | -137 dBm |
| Receiver sensitivity, SF7, 125 kHz | -123 dBm |
| Spreading factors | SF7 to SF12 |
| Bandwidths | 125 kHz, 250 kHz, 500 kHz |
| Antenna impedance | 50 Ohm |
| Typical line-of-sight range at SF12 | up to 12 km |

Set the output power according to the regulations of the country where the device is used. A higher spreading factor increases range and sensitivity but also increases time on air and energy per packet.

## 3. Power supply and current consumption

The module operates from 2.5 V to 3.7 V. Typical currents at 3.3 V:

| State | Current |
|---|---|
| Transmit at +20 dBm | 118 mA |
| Transmit at +14 dBm | 44 mA |
| Receive | 10.8 mA |
| Sleep | 1.6 µA |

The supply must be able to deliver the 118 mA transmit peak without dropping below 2.5 V; place a 22 µF capacitor close to the VCC pad.

## 4. Time on air and duty cycle

Time on air depends on spreading factor, bandwidth and payload. With a 20-byte payload at 125 kHz bandwidth, time on air is about 56 ms at SF7 and about 1.3 s at SF12. In the EU868 band many sub-bands are limited to a 1 % duty cycle, which means a device that sends a 1.3 s packet must wait about 130 s before transmitting again on the same sub-band.

## 5. Host interface and AT commands

The host talks to the module over UART at 115200 baud, 8 data bits, no parity, 1 stop bit (8N1) by default. Every command ends with a carriage return and line feed. The module replies OK on success or ERR:<code> on failure.

| Command | Purpose | Example |
|---|---|---|
| AT | Check communication | AT -> OK |
| AT+FREQ=<Hz> | Set carrier frequency | AT+FREQ=865062500 |
| AT+PWR=<dBm> | Set output power, 2 to 20 dBm | AT+PWR=14 |
| AT+SF=<7..12> | Set spreading factor | AT+SF=9 |
| AT+BW=<kHz> | Set bandwidth | AT+BW=125 |
| AT+SEND=<hex> | Transmit a payload | AT+SEND=48656C6C6F |
| AT+RECV? | Read the last received packet | returns payload and RSSI |
| AT+SLEEP | Enter sleep mode | wakes on next UART byte |
| AT+BAUD=<rate> | Change UART baud rate | AT+BAUD=9600 |

Error codes: ERR:1 unknown command, ERR:2 invalid parameter, ERR:3 radio busy, ERR:4 duty-cycle limit reached.

## 6. Antenna

Connect a 50 Ohm antenna through the u.FL connector or the RF pad. Keep the VSWR below 2:1. When routing the RF pad on the host PCB, use a 50 Ohm grounded coplanar waveguide and keep the trace shorter than 10 mm. Do not transmit without an antenna connected; this can damage the power amplifier.
