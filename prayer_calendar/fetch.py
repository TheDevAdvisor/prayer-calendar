"""Téléchargement de la page publique Mawaqit d'une mosquée."""

import logging
import re
import time

import requests

log = logging.getLogger(__name__)

# Depuis le 11/12/2026, la page principale (mawaqit.net/fr/<slug>) ne sert plus qu'un bloc chiffré
# (« screen-payload »). Le widget (mawaqit.net/fr/w/<slug>), fait pour être intégré ailleurs, sert
# toujours confData en clair, avec le même tableau annuel.
_MOSQUE_PAGE = re.compile(r"^(https://(?:www\.)?mawaqit\.net/[a-z]{2})/(?!w/|m/)([^/?#]+)/?$")

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "fr-FR,fr;q=0.9",
}
TIMEOUT = 30
RETRIES = 2


def widget_url(url):
    """mawaqit.net/fr/<slug> devient mawaqit.net/fr/w/<slug> ; toute autre adresse reste telle quelle."""
    return _MOSQUE_PAGE.sub(r"\1/w/\2", url)


def fetch_page(url, session=None, sleep=time.sleep):
    """Renvoie le HTML du widget de la page donnée. Au plus RETRIES nouvelles tentatives, puis l'erreur remonte."""
    url = widget_url(url)
    http = session or requests.Session()
    for attempt in range(RETRIES + 1):
        try:
            response = http.get(url, headers=HEADERS, timeout=TIMEOUT)
            response.raise_for_status()
            return response.content.decode("utf-8")
        except requests.RequestException as exc:
            if attempt == RETRIES:
                raise
            delay = 5 * 2**attempt
            log.warning("Téléchargement de %s raté (%s), nouvel essai dans %s s", url, exc, delay)
            sleep(delay)
