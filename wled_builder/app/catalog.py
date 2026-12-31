"""Curated catalog of boards, usermods, and pin/flag fields — WLED's own
repository only (no forks).

Everything here is sourced directly from github.com/wled/WLED at the
exact tag pinned in the Dockerfile (WLED_REF) — not copied from any
third-party site:
  - Board env names: `platformio.ini`'s `default_envs` list.
  - Usermod folder names: the `usermods/` directory, each one verified
    to still have an active `library.json` (not `.disabled`, not a bare
    `.ino`-only legacy folder) — those don't install via `custom_usermods`
    and were excluded even though the folder exists.
  - Chip offsets: github.com/wled/WLED-WebInstaller's app.js, WLED's own
    browser-flashing tool.
  - Feature-flag/network fields: `platformio_override.sample.ini`, WLED's
    own documented list of common build-time overrides.
"""
from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Board:
    env: str
    label: str
    chip_family: str


@dataclass(frozen=True)
class ChipOffsets:
    bootloader: int | None
    partitions: int | None
    firmware: int


BOARDS: list[Board] = [
    Board(env="nodemcuv2", label="NodeMCU v2 (ESP8266, 4MB)", chip_family="ESP8266"),
    Board(env="esp8266_2m", label="Generic ESP8266 (2MB)", chip_family="ESP8266"),
    Board(env="esp01_1m_full", label="ESP-01 (ESP8266, 1MB)", chip_family="ESP8266"),
    Board(env="esp32dev", label="ESP32 DevKit (classic ESP32)", chip_family="ESP32"),
    Board(env="esp32_eth", label="ESP32 with wired Ethernet", chip_family="ESP32"),
    Board(env="esp32_wrover", label="ESP32-WROVER (with PSRAM)", chip_family="ESP32"),
    Board(env="lolin_s2_mini", label="Lolin S2 Mini (ESP32-S2)", chip_family="ESP32-S2"),
    Board(env="esp32c3dev", label="ESP32-C3 DevKit", chip_family="ESP32-C3"),
    Board(env="esp32S3_wroom2", label="ESP32-S3-WROOM-2 (16MB, PSRAM)", chip_family="ESP32-S3"),
    Board(env="esp32s3dev_8MB_qspi", label="ESP32-S3 DevKit (8MB flash, QSPI PSRAM)", chip_family="ESP32-S3"),
    Board(env="esp32s3dev_16MB_opi", label="ESP32-S3 DevKit (16MB flash, OPI PSRAM)", chip_family="ESP32-S3"),
]

BOARDS_BY_ENV: dict[str, Board] = {board.env: board for board in BOARDS}

# Classic ESP32/-S2 boot their bootloader from 0x1000; -C3/-S3 boot from
# 0x0. ESP8266 has no separate bootloader/partition table at all — it's
# a single flat image at 0x0.
CHIP_OFFSETS: dict[str, ChipOffsets] = {
    "ESP32": ChipOffsets(bootloader=0x1000, partitions=0x8000, firmware=0x10000),
    "ESP32-S2": ChipOffsets(bootloader=0x1000, partitions=0x8000, firmware=0x10000),
    "ESP32-C3": ChipOffsets(bootloader=0x0, partitions=0x8000, firmware=0x10000),
    "ESP32-S3": ChipOffsets(bootloader=0x0, partitions=0x8000, firmware=0x10000),
    "ESP8266": ChipOffsets(bootloader=None, partitions=None, firmware=0x0),
}

# WLED's pinned ESP32 platform (tasmota/platform-espressif32@2024.06.00)
# requires tool-esptoolpy@v4.7.4. On aarch64 HA hosts (e.g. Raspberry Pi)
# `pio pkg install` for any ESP32-family board crashes with
# "FileNotFoundError: package-postinstall.py" during that package's
# install step — reproducible even after pinning a newer esptool release,
# so it's PlatformIO's Tool Manager download+postinstall flow itself that
# breaks there, not specifically the old v4.7.4 build. The Dockerfile
# downloads a known-good esptool build once and extracts it to this path;
# `platform_packages` below references it via a `symlink://` package spec
# instead of a URL, which PlatformIO just pointer-links with no download
# or postinstall script execution at all (same mechanism WLED's own
# `custom_usermods` uses) — this sidesteps the crashing code path
# entirely rather than hoping a different version avoids it.
# ESP8266 uses a different platform/uploader entirely and is unaffected.
ESPTOOL_FIXED_DIR = os.environ.get("ESPTOOL_FIXED_DIR", "/opt/esptool-fixed")
ESPTOOL_AARCH64_FIX = f"tool-esptoolpy@symlink://{ESPTOOL_FIXED_DIR}"


def needs_esptool_fix(chip_family: str) -> bool:
    return chip_family != "ESP8266"

# id = real usermods/ folder name (what goes into custom_usermods verbatim).
USERMODS: list[dict[str, str]] = [
    # sensors
    {"id": "DHT", "category": "sensors", "label": "DHT temperature/humidity", "description": "DHT11/DHT22 sensor"},
    {"id": "Temperature", "category": "sensors", "label": "Dallas temperature", "description": "DS18B20 1-Wire temperature sensor"},
    {"id": "BME280_v2", "category": "sensors", "label": "BME280/BMP280", "description": "Temperature/humidity/pressure sensor"},
    {"id": "BME68X_v2", "category": "sensors", "label": "BME680/BME68x", "description": "Temperature/humidity/pressure/gas sensor"},
    {"id": "AHT10_v2", "category": "sensors", "label": "AHT10/AHT20", "description": "Temperature/humidity sensor"},
    {"id": "sht", "category": "sensors", "label": "SHT3x/SHT4x", "description": "Sensirion temperature/humidity sensor"},
    {"id": "Si7021_MQTT_HA", "category": "sensors", "label": "Si7021", "description": "Temperature/humidity sensor with MQTT/HA discovery"},
    {"id": "BH1750_v2", "category": "sensors", "label": "BH1750", "description": "Ambient light sensor"},
    {"id": "SN_Photoresistor", "category": "sensors", "label": "Photoresistor (LDR)", "description": "Simple light-level sensor"},
    {"id": "LDR_Dusk_Dawn_v2", "category": "sensors", "label": "Dusk/dawn switch", "description": "LDR-based automatic dusk/dawn on-off switching"},
    {"id": "INA226_v2", "category": "sensors", "label": "INA226", "description": "Voltage/current/power sensor"},
    {"id": "MAX17048_v2", "category": "sensors", "label": "MAX17048", "description": "Battery fuel-gauge (voltage + % charge)"},
    {"id": "Internal_Temperature_v2", "category": "sensors", "label": "Internal chip temperature", "description": "Reports the ESP's own internal temperature sensor"},
    {"id": "LD2410_v2", "category": "sensors", "label": "LD2410 mmWave", "description": "mmWave human presence sensor"},
    {"id": "VL53L0X_gestures", "category": "sensors", "label": "VL53L0X gestures", "description": "Time-of-flight sensor for touchless gesture control"},
    {"id": "ADS1115_v2", "category": "sensors", "label": "ADS1115 ADC", "description": "4-channel analog-to-digital converter (e.g. for potentiometers)"},
    {"id": "mpu6050_imu", "category": "sensors", "label": "MPU6050 IMU", "description": "Accelerometer/gyroscope motion input"},
    # actuators / power
    {"id": "PIR_sensor_switch", "category": "actuators", "label": "PIR motion switch", "description": "Motion sensor turns the LEDs on/off automatically"},
    {"id": "multi_relay", "category": "actuators", "label": "Multi relay", "description": "Drive one or more relays from WLED segments/state"},
    {"id": "buzzer", "category": "actuators", "label": "Buzzer", "description": "Short beeps on button press/notifications via a piezo buzzer"},
    {"id": "PWM_fan", "category": "actuators", "label": "PWM fan control", "description": "Temperature-controlled PWM fan output"},
    {"id": "pwm_outputs", "category": "actuators", "label": "Extra PWM outputs", "description": "Drive additional non-addressable LED strips alongside WLED"},
    {"id": "MY9291", "category": "actuators", "label": "MY9291/MY9231 driver", "description": "Support for MY9291/MY9231 LED driver chips"},
    {"id": "Battery", "category": "power", "label": "Battery level", "description": "Report battery level for battery-powered builds"},
    {"id": "RTC", "category": "power", "label": "Real-time clock", "description": "Keep time via an external RTC module"},
    {"id": "deep_sleep", "category": "power", "label": "Deep sleep", "description": "Put the ESP to sleep on a schedule to save power"},
    # display / clock
    {"id": "Analog_Clock", "category": "display", "label": "Analog clock", "description": "Drives analog clock hands/hour markers as a WLED effect"},
    {"id": "Cronixie", "category": "display", "label": "Cronixie", "description": "Drives Cronixie/Nixie-style digit clock modules"},
    {"id": "pov_display", "category": "display", "label": "POV display", "description": "Persistence-of-vision (spinning/moving) LED display"},
    {"id": "seven_segment_display", "category": "display", "label": "7-segment display", "description": "Drive a 7-segment display for clock/status info"},
    {"id": "seven_segment_display_reloaded", "category": "display", "label": "7-segment display (reloaded)", "description": "Updated version of the 7-segment display usermod"},
    {"id": "usermod_v2_four_line_display_ALT", "category": "display", "label": "4-line OLED/LCD display", "description": "Status display on an SSD1306/SH1106-style screen"},
    {"id": "usermod_v2_ping_pong_clock", "category": "display", "label": "Ping-pong clock", "description": "Drives a ping-pong ball clock display"},
    {"id": "usermod_v2_word_clock", "category": "display", "label": "Word clock", "description": "Word-clock style time display"},
    {"id": "word-clock-matrix", "category": "display", "label": "Word clock (matrix)", "description": "Word-clock display driven on an LED matrix"},
    # input / control
    {"id": "rgb-rotary-encoder", "category": "input", "label": "RGB rotary encoder", "description": "Control color/brightness via an RGB rotary encoder"},
    {"id": "usermod_rotary_brightness_color", "category": "input", "label": "Rotary brightness/color", "description": "Adjust brightness/color via a rotary encoder"},
    {"id": "usermod_v2_rotary_encoder_ui_ALT", "category": "input", "label": "Rotary encoder UI", "description": "Navigate WLED's presets/UI via a rotary encoder"},
    {"id": "usermod_v2_RF433", "category": "input", "label": "433MHz RF remote", "description": "Control WLED via 433MHz RF remotes"},
    {"id": "Animated_Staircase", "category": "input", "label": "Animated staircase", "description": "PIR-triggered animated stairway lighting effect"},
    {"id": "stairway_wipe_basic", "category": "input", "label": "Stairway wipe (basic)", "description": "Simple PIR-triggered stairway wipe effect"},
    # network / integration
    {"id": "sensors_to_mqtt", "category": "network", "label": "Sensors to MQTT", "description": "Publish sensor readings to MQTT"},
    {"id": "smartnest", "category": "network", "label": "Smartnest", "description": "Bridges WLED to the Smartnest cloud thermostat/switch service"},
    {"id": "udp_name_sync", "category": "network", "label": "UDP name sync", "description": "Sync device name across WLED instances over UDP"},
    {"id": "usermod_v2_HttpPullLightControl", "category": "network", "label": "HTTP pull control", "description": "Control WLED by polling an external HTTP endpoint"},
    {"id": "wireguard", "category": "network", "label": "WireGuard VPN", "description": "Connect the device to a WireGuard VPN"},
    {"id": "wizlights", "category": "network", "label": "Philips WiZ lights", "description": "Control Philips WiZ smart bulbs alongside WLED"},
    {"id": "Fix_unreachable_netservices_v2", "category": "network", "label": "Network services fix", "description": "Workaround for network services becoming unreachable after Wi-Fi reconnects"},
    {"id": "usermod_v2_auto_save", "category": "network", "label": "Auto-save preset", "description": "Automatically saves the current state as a preset periodically"},
    {"id": "usermod_v2_brightness_follow_sun", "category": "network", "label": "Brightness follows sun", "description": "Adjusts brightness automatically based on sun position/time"},
    # effects / fun / hardware
    {"id": "PS_Comet", "category": "effects", "label": "Comet effect", "description": "Adds a particle-system \"comet\" style effect"},
    {"id": "TetrisAI_v2", "category": "effects", "label": "Tetris AI", "description": "Self-playing Tetris game rendered on the LED matrix"},
    {"id": "usermod_v2_animartrix", "category": "effects", "label": "Animartrix", "description": "Integrates the Animartrix effect library"},
    {"id": "boblight", "category": "effects", "label": "Boblight", "description": "Boblight ambilight protocol support"},
    {"id": "usermod_v2_klipper_percentage", "category": "effects", "label": "Klipper print progress", "description": "Shows 3D-printer (Klipper) progress percentage on the LEDs"},
    {"id": "quinled-an-penta", "category": "hardware", "label": "QuinLED-An-Penta", "description": "Support for the QuinLED-An-Penta controller board"},
    {"id": "sd_card", "category": "hardware", "label": "SD card", "description": "Log data or read presets from an SD card"},
    {"id": "audioreactive", "category": "audio", "label": "Audioreactive", "description": "Sound-reactive effects via a microphone/line-in (official usermod)"},
]

USERMOD_CATEGORIES: list[dict[str, str]] = [
    {"id": "sensors", "label": "Sensors"},
    {"id": "actuators", "label": "Actuators"},
    {"id": "power", "label": "Power"},
    {"id": "display", "label": "Display & clocks"},
    {"id": "input", "label": "Input & control"},
    {"id": "network", "label": "Network & integration"},
    {"id": "effects", "label": "Effects & fun"},
    {"id": "hardware", "label": "Hardware"},
    {"id": "audio", "label": "Audio"},
]

COLOR_ORDERS: list[str] = ["GRB", "RGB", "BRG", "RBG", "GBR", "BGR"]

PIN_FIELDS: list[dict[str, str]] = [
    {"key": "data_pin", "label": "LED data pin", "flag": "DATA_PINS"},
    {"key": "button_pin", "label": "Button pin", "flag": "BTNPIN"},
    {"key": "relay_pin", "label": "Relay pin", "flag": "RLYPIN"},
    {"key": "ir_pin", "label": "IR receiver pin", "flag": "IRPIN"},
]

# Common on/off build flags from WLED's own platformio_override.sample.ini.
FEATURE_FLAGS: list[dict[str, str]] = [
    {"key": "disable_ota", "flag": "WLED_DISABLE_OTA", "label": "Disable OTA updates"},
    {"key": "disable_alexa", "flag": "WLED_DISABLE_ALEXA", "label": "Disable Amazon Alexa integration"},
    {"key": "disable_huesync", "flag": "WLED_DISABLE_HUESYNC", "label": "Disable Philips Hue sync"},
    {"key": "disable_loxone", "flag": "WLED_DISABLE_LOXONE", "label": "Disable Loxone integration"},
    {"key": "disable_websockets", "flag": "WLED_DISABLE_WEBSOCKETS", "label": "Disable WebSockets"},
    {"key": "disable_mqtt", "flag": "WLED_DISABLE_MQTT", "label": "Disable MQTT"},
    {"key": "disable_adalight", "flag": "WLED_DISABLE_ADALIGHT", "label": "Disable Adalight/serial protocol"},
    {"key": "disable_infrared", "flag": "WLED_DISABLE_INFRARED", "label": "Disable infrared remote support"},
    {"key": "disable_2d", "flag": "WLED_DISABLE_2D", "label": "Disable 2D/matrix support"},
    {"key": "disable_esp_now", "flag": "WLED_DISABLE_ESPNOW", "label": "Disable ESP-NOW"},
    {"key": "enable_dmx", "flag": "WLED_ENABLE_DMX", "label": "Enable DMX output"},
    {"key": "enable_usermod_page", "flag": "WLED_ENABLE_USERMOD_PAGE", "label": "Enable usermod settings page"},
]

# Optional default Wi-Fi credentials compiled into the firmware (C-string
# defines) — WLED still lets you change Wi-Fi later via its captive
# portal, this just pre-fills it.
NETWORK_STRING_FIELDS: list[dict[str, str]] = [
    {"key": "client_ssid", "flag": "CLIENT_SSID", "label": "Default Wi-Fi SSID"},
    {"key": "client_pass", "flag": "CLIENT_PASS", "label": "Default Wi-Fi password"},
]


def get_schema() -> dict:
    """Everything the frontend form needs to render itself."""
    return {
        "boards": [{"env": b.env, "label": b.label} for b in BOARDS],
        "usermods": USERMODS,
        "usermod_categories": USERMOD_CATEGORIES,
        "pin_fields": PIN_FIELDS,
        "color_orders": COLOR_ORDERS,
        "feature_flags": FEATURE_FLAGS,
        "network_string_fields": NETWORK_STRING_FIELDS,
    }
