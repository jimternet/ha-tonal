"""Constants for the Tonal integration."""
from datetime import timedelta

DOMAIN = "tonal"

AUTH0_DOMAIN = "tonal.auth0.com"
# Public Auth0 client id of the Tonal mobile app (not a secret; widely published).
CLIENT_ID = "ERCyexW-xoVG_Yy3RDe-eV4xsOnRHP6L"
API_BASE = "https://api.tonal.com/v6"
SCOPE = "openid profile email offline_access"

CONF_REFRESH_TOKEN = "refresh_token"
CONF_USER_ID = "user_id"

DEFAULT_SCAN_INTERVAL = timedelta(minutes=30)
HEAVY_REFRESH_MAX_AGE = timedelta(hours=6)
RECENT_WORKOUTS = 10  # enough to compute "this week" counts (responses embed per-set data)
