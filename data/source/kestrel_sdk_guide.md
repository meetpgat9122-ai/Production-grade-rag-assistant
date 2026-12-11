# Kestrel SDK Programming Guide (version 2.3)

Fictional sample document created for the techdoc-rag demo project. This file is rendered to PDF so that the pipeline also exercises PDF ingestion.

## 1. Installation

The Kestrel SDK requires Python 3.10 or newer, CMake 3.22 or newer and the riscv32 GCC 13 toolchain. Install the command-line tool with pip install kestrel-cli, then run kestrel doctor to check that the toolchain is found. Create a new project with kestrel new blinky, build it with kestrel build and program the board with kestrel flash --port COM5 on Windows or kestrel flash --port /dev/ttyACM0 on Linux.

SDK 2.3 supports KM-32L silicon revision B and later. Boards with silicon revision A must use SDK 1.x because revision A has a different flash controller.

## 2. GPIO API

Call gpio_init(pin, mode) before using a pin. The mode is one of GPIO_INPUT, GPIO_OUTPUT, GPIO_INPUT_PULLUP, GPIO_ANALOG or GPIO_ALT. Use gpio_write(pin, level) and gpio_read(pin) to set and read a level, and gpio_irq_enable(pin, edge, callback) to receive interrupts on GPIO_EDGE_RISING, GPIO_EDGE_FALLING or GPIO_EDGE_BOTH. Interrupt callbacks run in interrupt context and must not call blocking functions.

## 3. ADC API

adc_init(resolution) configures the ADC; resolution can be 12, 14 or 16 bits, where 14 and 16 bits use the hardware oversampler. adc_read(channel) returns the raw conversion result. adc_read_mv(channel) returns the input voltage in millivolts using the factory calibration of the internal reference. To read the battery voltage on the Explorer Board, call adc_read_mv(5) and multiply the result by 2 because of the 1:2 divider.

## 4. Low-power API

pm_enter_sleep() stops the CPU until the next interrupt. pm_enter_stop(ms) enters Stop mode and wakes up after the given number of milliseconds using the RTC; SRAM2 content is retained. pm_enter_standby(ms) enters Standby mode; the device resets on wake-up, so store state in the backup registers with pm_backup_write(index, value). Before entering a low-power mode the SDK automatically disables the debug interface unless KS_DEBUG_IN_STOP is defined.

## 5. Watchdog API

wdt_start(timeout_ms) starts the independent watchdog with a timeout of up to 32000 ms. Once started, the watchdog cannot be stopped by software. The application must call wdt_feed() before the timeout expires, otherwise the device resets and ks_reset_reason() returns KS_RESET_WATCHDOG.

## 6. Error codes

Every SDK function returns a ks_status_t value.

KS_OK = 0: success.
KS_ERR_PARAM = -1: an argument is out of range.
KS_ERR_TIMEOUT = -2: the operation did not finish in time.
KS_ERR_BUSY = -3: the peripheral is in use by another operation.
KS_ERR_NO_MEM = -4: memory allocation failed.
KS_ERR_NACK = -5: an I2C device did not acknowledge its address.
KS_ERR_CRC = -7: a checksum check failed, for example on sensor data.

## 7. Over-the-air (OTA) firmware update

The flash is divided into two application slots, A and B, of 240 KB each, plus a 16 KB bootloader. A new image is downloaded into the inactive slot while the current firmware keeps running. Images must be signed with an Ed25519 key; the bootloader rejects unsigned or modified images. Push an update with kestrel ota push --device <id> firmware.bin. After rebooting into the new slot, the application must call ota_confirm() within 60 seconds. If it does not, the bootloader rolls back to the previous image on the next reset.

## 8. Logging

The logging macros KS_LOG_ERROR, KS_LOG_WARN, KS_LOG_INFO and KS_LOG_DEBUG print over UART1 at 115200 baud. The compile-time option KS_LOG_LEVEL selects the minimum level; the default is INFO. Logging is disabled automatically in release builds created with kestrel build --release.
