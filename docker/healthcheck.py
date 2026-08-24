"""Container healthcheck: the app is healthy if it answers without a 5xx."""

import sys
import urllib.error
import urllib.request

URL = "http://127.0.0.1:8000/"

try:
    with urllib.request.urlopen(URL, timeout=4) as response:
        sys.exit(0 if response.status < 500 else 1)
except urllib.error.HTTPError as exc:
    # 4xx (e.g. a login redirect chain) still means the app is serving.
    sys.exit(0 if exc.code < 500 else 1)
except Exception as exc:  # noqa: BLE001 - any failure to connect is unhealthy
    print(f"healthcheck failed: {exc}", file=sys.stderr)
    sys.exit(1)
