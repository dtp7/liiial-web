"""Datos de marca y canales oficiales.

LIIIAL es la marca principal del sitio de investigación; Silensial firma la
ruta educativa Intro. ``content/intro/social.json`` es la fuente única de las
redes de Silensial. Las redes de LIIIAL y el correo de contacto viven aquí.
"""

import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
SOCIAL_FILE = BASE_DIR / "content" / "intro" / "social.json"

BRAND_COLOR = "#0000A3"
BRAND_NAME = "Silensial"  # marca de la ruta Intro
LAB_NAME = "Laboratorio de Inteligencia Artificial (LIIIAL)"
CONTACT_EMAIL = "infoliiial@disroot.org"


def load_social_links(path=SOCIAL_FILE):
    """Lee las redes de Silensial desde el contenido editable."""
    with Path(path).open(encoding="utf-8") as handle:
        links = json.load(handle)
    if not isinstance(links, list) or not links:
        raise ValueError("social.json debe contener una lista de redes no vacía.")
    for link in links:
        if not isinstance(link, dict) or not {"name", "label", "handle", "href"} <= set(link):
            raise ValueError("Cada red social necesita name, label, handle y href.")
    return links


SOCIAL_LINKS = load_social_links()

LIIIAL_SOCIAL_LINKS = [
    {
        "name": "Instagram",
        "label": "LIIIAL en Instagram",
        "handle": "@liiial_latino",
        "href": "https://www.instagram.com/liiial_latino/",
    },
    {
        "name": "Telegram",
        "label": "LIIIAL en Telegram",
        "handle": "t.me/liiial_latino",
        "href": "https://t.me/liiial_latino",
    },
    {
        "name": "Mastodon",
        "label": "LIIIAL en Mastodon",
        "handle": "@liiial@geekdom.social",
        "href": "https://geekdom.social/@liiial",
    },
]
