"""Daily watch of the published family feed v2.

Fails (exit 1) when the feed is missing or 2 days or less remain before valid_until.
Deploy renews v2 for 7 days minus 1 h, so without renewal this fails on days 5 and 6,
and GitHub emails the failed scheduled run before the apps' "More games" empties.
"""
import json
import sys
import time
from datetime import datetime, timedelta, timezone
from urllib.request import Request, urlopen

URL = 'https://vcdevelopstudio.github.io/tico-e-lili-legal/catalogo/familia/v2/jogos.json'
MARGIN = timedelta(days=2)


class CatalogExpiring(Exception):
    pass


def fetch(url=URL):
    # Query string skips stale CDN copies; the redirect check uses the requested URL.
    request = Request(f'{url}?vigia={int(time.time())}', headers={'Cache-Control': 'no-cache'})
    with urlopen(request, timeout=20) as response:
        if response.geturl().split('?')[0] != url:
            raise ValueError('Unexpected redirect')
        content = response.read(65537)
    if len(content) > 65536:
        raise ValueError('Published feed exceeds byte limit')
    return json.loads(content)


def hours(delta):
    return f'{delta.total_seconds() / 3600:.1f} h'


def check(document, now=None):
    now = now or datetime.now(timezone.utc)
    valid_until = datetime.strptime(document['valid_until'], '%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=timezone.utc)
    remaining = valid_until - now
    if remaining <= MARGIN:
        raise CatalogExpiring(f'Family feed v2 valid until {document["valid_until"]}: '
                              f'{hours(remaining)} left (limit 48 h). Renewal is failing.')
    return remaining


if __name__ == '__main__':
    try:
        document = fetch()
        remaining = check(document)
    except Exception as error:  # Any failure must fail the run, so GitHub sends the email.
        print(f'::error::{error}')
        sys.exit(1)
    print(f'Family feed v2 valid until {document["valid_until"]} ({hours(remaining)} left)')
