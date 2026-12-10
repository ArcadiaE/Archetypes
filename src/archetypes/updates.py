"""Look up the latest public release when the desktop window requests it."""
import json
import re
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from localize import ROOT

RELEASE_PAGE = "https://github.com/ArcadiaE/Archetypes/releases/tag/"
LATEST = "https://api.github.com/repos/ArcadiaE/Archetypes/releases/latest"


def version_tuple(value):
    if not re.fullmatch(r"(?:0|[1-9][0-9]*)(?:\.(?:0|[1-9][0-9]*)){2}", value):
        raise ValueError("Invalid release version")
    return tuple(map(int, value.split(".")))


def newer_release():
    current = (ROOT / "packaging" / "VERSION").read_text(encoding="ascii").strip()
    request = Request(LATEST, headers={
        "Accept": "application/vnd.github+json",
        "User-Agent": "Archetypes/" + current,
    })
    try:
        with urlopen(request, timeout=8) as response:
            tag = json.load(response)["tag_name"]
    except HTTPError as exc:
        if exc.code == 404:
            return None
        raise
    if not isinstance(tag, str) or not tag.startswith("v"):
        raise ValueError("Invalid release tag")
    return tag if version_tuple(tag[1:]) > version_tuple(current) else None
