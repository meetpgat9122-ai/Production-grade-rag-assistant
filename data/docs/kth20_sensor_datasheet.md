# Kestrel KTH-20 Digital Temperature and Humidity Sensor

> Fictional sample document created for the techdoc-rag demo project.

## 1. Overview

The KTH-20 is a fully calibrated digital temperature and relative-humidity sensor with an I2C interface. It operates from a supply voltage of 2.0 V to 5.5 V and comes in a 1.5 mm x 1.5 mm DFN-4 package. Every sensor is individually calibrated, and the calibration data is stored in on-chip memory.

## 2. Performance specifications

| Parameter | Value |
|---|---|
| Temperature range | -40 °C to +125 °C |
| Temperature accuracy | +/-0.2 °C (0 °C to 65 °C) |
| Humidity range | 0 %RH to 100 %RH |
| Humidity accuracy | +/-2 %RH (20 %RH to 80 %RH) |
| Resolution | 0.01 °C and 0.01 %RH |
| Humidity response time (tau 63 %) | 4 s |
| Long-term drift | < 0.25 %RH per year |

## 3. Power consumption

The idle current is 0.08 µA. During a measurement the sensor draws 500 µA. When performing one low-repeatability measurement per second, the average current is 0.4 µA. The sensor is ready for commands 1 ms after power-up.

## 4. I2C interface

The KTH-20 supports I2C standard mode (100 kHz), fast mode (400 kHz) and Fast-mode Plus (1 MHz). The 7-bit I2C address is 0x44 when the ADDR pin is connected to GND and 0x45 when ADDR is connected to VDD. External pull-up resistors (typically 4.7 kOhm) are required on SDA and SCL. Clock stretching is not used.

## 5. Commands

All commands are single bytes written to the sensor address.

| Command | Code | Measurement duration |
|---|---|---|
| Measure T and RH, high repeatability | 0xA1 | 8.3 ms |
| Measure T and RH, medium repeatability | 0xA2 | 4.5 ms |
| Measure T and RH, low repeatability | 0xA3 | 1.6 ms |
| Soft reset | 0xB0 | 1 ms |
| Read serial number | 0xC5 | - |
| Activate heater (200 mW for 1 s) | 0xD1 | 1.1 s |

After a measurement command, wait for the measurement duration and then read 6 bytes: temperature MSB, temperature LSB, CRC, humidity MSB, humidity LSB, CRC.

## 6. Data conversion

The raw 16-bit values S_T and S_RH are converted as follows:

- Temperature (°C) = -45 + 175 x S_T / 65535
- Relative humidity (%RH) = -6 + 125 x S_RH / 65535, then clipped to the range 0 to 100

## 7. CRC checksum

Each 16-bit word is followed by an 8-bit CRC. The CRC uses the polynomial 0x31 (x^8 + x^5 + x^4 + 1), an initial value of 0xFF, no reflection and no final XOR. For the data bytes 0xBE 0xEF the CRC is 0x92. Discard any reading whose CRC does not match.

## 8. Heater

An on-chip heater can be switched on with command 0xD1 to evaporate condensed water or to verify sensor function. The heater raises the temperature reading by roughly 10 °C to 20 °C while active. Do not operate the heater with a duty cycle above 10 %, otherwise self-heating will degrade accuracy and lifetime.

## 9. Storage and handling

Store sensors in the original sealed bag at 10 °C to 50 °C and 20 %RH to 60 %RH. Exposure to high concentrations of solvent vapours (for example acetone, ethanol or isopropyl alcohol) can cause an offset in the humidity reading. After reflow soldering, allow the sensor to rehydrate for at least 24 hours at room conditions before calibration checks.
