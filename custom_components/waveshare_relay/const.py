DOMAIN = "waveshare_relay"
PLATFORMS = ["switch", "binary_sensor", "button"]

CONF_HOST = "host"
CONF_PORT = "port"
CONF_UNIT_ID = "unit_id"
CONF_NAME = "name"
CONF_RELAY_COUNT = "relay_count"
CONF_INPUT_COUNT = "input_count"
CONF_SCAN_INTERVAL = "scan_interval"
CONF_TIMEOUT = "timeout"
CONF_PROTOCOL = "protocol"

PROTOCOL_RTU_OVER_TCP = "rtu_over_tcp"
PROTOCOL_TCP = "tcp"

DEFAULT_NAME = "Waveshare Relay"
DEFAULT_PORT = 502
DEFAULT_UNIT_ID = 1
DEFAULT_RELAY_COUNT = 8
DEFAULT_INPUT_COUNT = 8
DEFAULT_SCAN_INTERVAL = 2  # seconds
DEFAULT_TIMEOUT = 9  # seconds
DEFAULT_PROTOCOL = PROTOCOL_RTU_OVER_TCP

# Indirizzi speciali (per le board Waveshare)
ALL_ON_ADDR = 255
ALL_FLIP_ADDR = 511
FLASH_ON_BASE = 512   # i => 512 + (i-1)
FLASH_OFF_BASE = 1024 # i => 1024 + (i-1)
