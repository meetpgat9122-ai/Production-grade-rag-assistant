# Kestrel KM-32L Microcontroller Datasheet

> Fictional sample document created for the techdoc-rag demo project. Kestrel Microsystems and all part numbers in this corpus are invented.

## 1. Overview

The KM-32L is an ultra-low-power 32-bit microcontroller built around a RISC-V RV32IMC core running at up to 80 MHz. It targets battery-powered sensor nodes, wearables and industrial IoT devices. The device integrates 512 KB of flash memory, 128 KB of SRAM, a 12-bit ADC, two 12-bit DACs, a hardware AES-128 accelerator and a rich set of communication peripherals.

Key features:

- RISC-V RV32IMC core, up to 80 MHz, single-cycle multiply
- 512 KB flash with ECC, 128 KB SRAM (32 KB retained in Stop mode)
- Supply voltage range 1.8 V to 3.6 V
- Operating temperature: -40 °C to +85 °C (suffix I) or -40 °C to +105 °C (suffix E)
- Run mode consumption of 45 µA/MHz
- 3 x UART, 2 x SPI, 3 x I2C, 1 x USB 2.0 full-speed device, 1 x CAN FD

## 2. Memory

The flash is organised in 2 KB pages. Flash endurance is 10,000 erase/write cycles per page and data retention is 20 years at 85 °C. A 4 KB area at the end of flash can be configured for EEPROM emulation by the SDK. The SRAM is split into SRAM1 (96 KB) and SRAM2 (32 KB); only SRAM2 keeps its content in Stop mode. The boot ROM contains a UART bootloader that is entered when the BOOT0 pin is high during reset.

## 3. Electrical characteristics

### 3.1 Absolute maximum ratings

Stresses above these values may permanently damage the device.

| Parameter | Value |
|---|---|
| Supply voltage VDD | -0.3 V to 4.0 V |
| Input voltage on 5 V tolerant pins | -0.3 V to 5.5 V |
| Maximum current per I/O pin | 20 mA |
| Total current into all I/O pins | 120 mA |
| Storage temperature | -55 °C to +150 °C |
| ESD (human body model) | 2 kV |

### 3.2 Recommended operating conditions

The recommended supply voltage VDD is 1.8 V to 3.6 V. The analog supply VDDA must be within 50 mV of VDD when the ADC or DAC is used. Pins PA0 to PA7 are 5 V tolerant only while VDD is present; all other pins must not exceed VDD + 0.3 V. The brown-out reset (BOR) threshold is 1.7 V typical with 40 mV of hysteresis.

## 4. Power modes

The KM-32L offers five power modes. Typical values are at VDD = 3.0 V and 25 °C.

| Mode | Typical current | Wake-up time |
|---|---|---|
| Run (80 MHz, from flash) | 45 µA/MHz (3.6 mA) | - |
| Sleep (CPU clock stopped) | 1.2 mA at 80 MHz | 6 cycles |
| Stop (RTC running, SRAM2 retained) | 2.1 µA | 5 µs |
| Standby (RTC running) | 0.35 µA | 60 µs |
| Shutdown | 30 nA | 300 µs |

In Stop mode all clocks except the low-speed clocks are stopped and the core voltage regulator switches to its low-power mode. Any EXTI line, the RTC alarm, the low-power UART or the low-power timer can wake the device from Stop mode. Standby mode loses the content of SRAM1 and SRAM2; only the backup registers are kept.

## 5. Clocks

- HSI: internal 16 MHz RC oscillator, factory trimmed to +/-1 % at 25 °C
- HSE: external crystal from 4 MHz to 32 MHz
- LSE: external 32.768 kHz crystal for the RTC
- LSI: internal 32 kHz RC oscillator used by the independent watchdog
- PLL: generates the system clock up to 80 MHz from HSI or HSE

After reset the system clock is HSI at 16 MHz. The PLL must be configured by software to reach 80 MHz, and flash wait states must be increased to 3 above 48 MHz.

## 6. Analog peripherals

### 6.1 ADC

The ADC is a 12-bit successive-approximation converter with a maximum sampling rate of 2.5 Msps. It has 16 external channels plus internal channels for the temperature sensor, the internal reference and VBAT/3. A hardware oversampler can average up to 256 samples to give up to 16-bit effective resolution. The reference is either VDDA or the internal VREFBUF, which can be set to 2.048 V or 2.5 V. Integral non-linearity (INL) is +/-2 LSB and differential non-linearity (DNL) is +/-1 LSB. The minimum sample time is 2.5 ADC clock cycles; increase it for sources with an output impedance above 1 kOhm.

### 6.2 DAC and comparators

Two 12-bit DAC channels provide buffered outputs with a settling time of 3 µs. Two ultra-low-power comparators can wake the device from Stop mode.

## 7. Timers and watchdogs

The device has two 16-bit advanced-control timers for motor control and PWM, four 16-bit general-purpose timers, one 32-bit timer, one low-power timer that runs in Stop mode and a SysTick timer. The independent watchdog (IWDG) is clocked by the LSI oscillator and supports timeouts from 125 µs up to 32 s. The window watchdog (WWDG) is clocked from the APB bus.

## 8. Communication interfaces

| Interface | Count | Maximum speed |
|---|---|---|
| UART / USART | 3 | 10 Mbit/s |
| Low-power UART | 1 | 9600 baud in Stop mode |
| SPI | 2 | 40 MHz |
| I2C | 3 | 1 MHz (Fast-mode Plus) |
| USB 2.0 full-speed device | 1 | 12 Mbit/s |
| CAN FD | 1 | 5 Mbit/s data phase |

The USB peripheral requires the HSE crystal or the clock recovery system (CRS) to meet the 0.25 % USB clock accuracy.

## 9. Packages and ordering information

The KM-32L is available in a QFN48 package (7 x 7 mm, 37 I/Os) and an LQFP64 package (10 x 10 mm, 51 I/Os). The part number KM-32L-Q48I means QFN48 package, industrial temperature range. KM-32L-L64E means LQFP64 package, extended temperature range up to +105 °C.
