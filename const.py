DOMAIN = "parcelapp"

CONF_API_KEY = "api_key"
CONF_FILTER_MODE = "filter_mode"

FILTER_MODES = ["active", "recent"]
DEFAULT_FILTER_MODE = "recent"

SERVICE_REFRESH = "refresh"

API_URL = "https://api.parcel.app/external/deliveries/"
DEFAULT_SCAN_INTERVAL = 600  # 10 minutes (Parcel API limit: 20 req/hour)