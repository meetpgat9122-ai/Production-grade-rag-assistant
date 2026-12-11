# Kestrel Explorer Board User Guide

> Fictional sample document created for the techdoc-rag demo project.

## 1. Introduction

The Kestrel Explorer Board is a development kit for building low-power IoT devices. It combines the KM-32L microcontroller, the KTH-20 temperature and humidity sensor, the KRF-868 long-range radio module and a KPB-500 buck converter on a 68.6 mm x 53.3 mm board with Arduino Uno R3 compatible headers.

## 2. Powering the board

The board can be powered in three ways:

1. USB-C connector (5 V). This is the default and also powers the on-board debug probe.
2. A single-cell 3.7 V Li-ion or Li-Po battery on the 2-pin JST-PH connector. An on-board charger charges the battery at 500 mA when USB-C is connected.
3. An external 6 V to 24 V supply on the screw terminal J5. The KPB-500 converts it to 5 V.

A 3.3 V LDO regulator (600 mA maximum) supplies the microcontroller, the sensor and the radio. Jumper JP1 selects the power source: position USB/EXT or position BAT.

## 3. Jumpers and solder bridges

| Jumper | Function |
|---|---|
| JP1 | Power source selection (USB/EXT or BAT) |
| JP2 | MCU current measurement: remove it and connect an ammeter across the two pins |
| JP3 | BOOT0: fit it to start the UART bootloader at reset |
| JP4 | Connects 3.3 V to the KRF-868 radio module |
| SB3 | Solder bridge for the power LED; cut it for low-power measurements |

## 4. LEDs and buttons

- LED1 (green): power indicator. It draws about 1 mA, so cut SB3 when measuring sleep current.
- LED2 (blue): user LED on pin PB5, active high.
- LED3 (red): battery charging status. It is on while charging and off when charging is complete.
- SW1: reset button.
- SW2: user button on pin PC13, active low, with an internal pull-up.

## 5. On-board peripherals and pin mapping

| Peripheral | MCU connection |
|---|---|
| KTH-20 sensor | I2C1 (PB8 = SCL, PB9 = SDA), address 0x44 |
| KRF-868 radio | UART2 (PA2 = TX, PA3 = RX), reset on PA8 |
| User LED | PB5 |
| User button | PC13 |
| Battery voltage divider | ADC channel 5 (PA5), ratio 1:2 |

The I2C1 bus has 4.7 kOhm pull-up resistors R12 and R13 to 3.3 V.

## 6. Programming the board

The board ships with a UF2 bootloader. Double-tap the reset button SW1 within 500 ms to enter UF2 mode: LED2 pulses slowly and the board appears on your computer as a USB drive named KESTREL. Copy a .uf2 firmware file onto the drive and the board reboots automatically into the new firmware.

For debugging, the on-board debug probe exposes a JTAG interface over the same USB-C cable and works with OpenOCD and the Kestrel SDK command `kestrel flash`.

## 7. Troubleshooting

**The board is not detected by the computer.** Make sure the USB-C cable supports data (many charging cables do not). Check that LED1 is on. Try another USB port and avoid unpowered hubs.

**The radio module does not answer AT commands.** Check that jumper JP4 is fitted so the radio is powered, and that UART2 is configured for 115200 baud 8N1. Release the radio reset line PA8 (drive it high).

**The KTH-20 sensor does not acknowledge address 0x44 (I2C NACK).** Check that pull-up resistors R12 and R13 are populated and that the sensor ADDR pin is tied to GND. Scan the bus; if the sensor answers at 0x45, the ADDR pin is tied high.

**Sleep current is much higher than the datasheet value.** Cut solder bridge SB3 to disable the power LED, remove the debug probe connection by powering from the battery, and make sure unused GPIOs are configured as analog inputs.

**The battery does not charge.** Charging only works with USB-C connected and JP1 in position BAT. LED3 stays off if the battery is already full or if the battery temperature is outside 0 °C to 45 °C.
