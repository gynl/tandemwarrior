"""
twlib — Fonctions partagées entre tw2ics, tw2graph et twsum.

Contient :
  - Constantes communes (fuseau, préfixes de tags)
  - Parsing (temps Timewarrior, spécification de pause)
  - Pipeline de traitement (appel timew, filtrage, pomodoro, recalage)
"""

import argparse
import json
import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

# ---------------------------------------------------------------------------
# Constantes
# ---------------------------------------------------------------------------

LOCAL_TZ = ZoneInfo("Europe/Brussels")

TAG_PREFIX_CATEGORY = ".."    # ex. --pro  → catégorie ICS / filtre
TAG_PREFIX_DESC     = ".TW."  # ex. -TW-…  → description / identifiant de tâche
TAG_PREFIX_PROJECT  = ".P."   # ex. .P.Work.ClientA → projet Taskwarrior
# Ordre de tri Timewarrior (octet par octet) : ..ctx < .P.projet < .TW.uuid < titre

TAG_PREFIXES = (TAG_PREFIX_CATEGORY, TAG_PREFIX_PROJECT, TAG_PREFIX_DESC)

ALL_DATES = ":all"  # plage Timewarrior couvrant toutes les dates (--all)


# ---------------------------------------------------------------------------
# Parsing
# ---------------------------------------------------------------------------

def parse_tw_time(s: str) -> datetime:
    """Convertit une date Timewarrior (ISO 8601 / suffixe Z) en datetime UTC-aware.

    Timewarrior exporte le format compact ``20261013T064327Z``, que
    ``datetime.fromisoformat`` n'accepte qu'à partir de Python 3.11 ;
    on le lit donc avec ``strptime``, et on garde ``fromisoformat`` pour
    la forme étendue (``2026-10-13T06:43:27Z``).
    """
    try:
        return datetime.strptime(s, "%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc)
    except ValueError:
        return datetime.fromisoformat(s.replace("Z", "+00:00"))


def parse_pause(spec: str) -> tuple[int, int, timedelta]:
    """
    Parse une spécification de pause au format ``HH:MMPTxxM``.

    Retourne (heure, minute, durée) où heure/minute sont en heure locale
    et durée est un timedelta.

    Exemples acceptés : ``12:00PT45M``, ``13:30PT1H``, ``12:00PT1H30M``.
    """
    m = re.fullmatch(
        r"(\d{1,2}):(\d{2})PT(?:(\d+)H)?(?:(\d+)M)?",
        spec.strip(),
    )
    if not m:
        raise argparse.ArgumentTypeError(
            f"Format de pause invalide : {spec!r}. "
            "Attendu : HH:MMPTxxM  ex. 12:00PT45M"
        )
    h, mn    = int(m.group(1)), int(m.group(2))
    iso_h    = int(m.group(3) or 0)
    iso_m    = int(m.group(4) or 0)
    duration = timedelta(hours=iso_h, minutes=iso_m)
    if duration == timedelta(0):
        raise argparse.ArgumentTypeError("La durée de pause ne peut pas être nulle.")
    return h, mn, duration


def pause_trigger_utc(ref_utc: datetime, trigger_h: int, trigger_m: int) -> datetime:
    """
    Retourne l'instant de déclenchement de la pause (en UTC) pour le jour
    calendaire de *ref_utc* converti en heure locale.
    """
    ref_local = ref_utc.astimezone(LOCAL_TZ)
    trigger_local = ref_local.replace(
        hour=trigger_h, minute=trigger_m, second=0, microsecond=0,
    )
    return trigger_local.astimezone(timezone.utc)


# ---------------------------------------------------------------------------
# Pipeline de traitement
# ---------------------------------------------------------------------------

def run_timewarrior(date_str: str) -> list[dict]:
    """Appelle ``timew export <date>`` et renvoie la liste d'entrées JSON."""
    try:
        result = subprocess.run(
            ["timew", "export", *date_str.split()],
            check=True, stdout=subprocess.PIPE, text=True,
        )
    except subprocess.CalledProcessError as e:
        print(f"Erreur lors de l'appel à timewarrior : {e}", file=sys.stderr)
        sys.exit(1)
    return json.loads(result.stdout)


def filter_by_tags(entries: list[dict], tags: list[str]) -> list[dict]:
    """Garde uniquement les entrées contenant au moins un des tags spécifiés (filtre OR)."""
    if not tags:
        return entries
    return [e for e in entries if set(tags).intersection(e.get("tags", []))]


def filter_by_projects(entries: list[dict], projects: list[str]) -> list[dict]:
    """
    Garde les entrées d'au moins un des projets (filtre OR), sous-projets
    compris : « Work » retient .P.Work et .P.Work.ClientA, pas .P.Workshop.
    """
    if not projects:
        return entries

    def match(tag: str) -> bool:
        if not tag.startswith(TAG_PREFIX_PROJECT):
            return False
        name = tag[len(TAG_PREFIX_PROJECT):]
        return any(name == p or name.startswith(p + ".") for p in projects)

    return [e for e in entries if any(match(t) for t in e.get("tags", []))]


def compile_regex(pattern: str) -> re.Pattern:
    """Type argparse : compile une regex (insensible à la casse, comme ``grep -i``)."""
    try:
        return re.compile(pattern, re.IGNORECASE)
    except re.error as e:
        raise argparse.ArgumentTypeError(f"Regex invalide : {pattern!r} ({e})")


def filter_by_regex(entries: list[dict], patterns: list[re.Pattern]) -> list[dict]:
    """
    Garde les entrées dont au moins un tag contient une correspondance avec
    au moins une des regex (filtre OR, recherche partielle comme ``grep``) :
    « \\.P\\.dev\\. » retient .P.dev.web et .P.dev.api.
    """
    if not patterns:
        return entries
    return [
        e for e in entries
        if any(p.search(t) for p in patterns for t in e.get("tags", []))
    ]


def extend_pomodoro(entry: dict) -> dict:
    """Ajoute un bonus de temps Pomodoro à une entrée terminée.

    Barème :
      +5 min dès la première minute travaillée,
      puis +5 min par tranche de 15 min supplémentaire (jusqu'à 3 tranches).
    """
    if "end" not in entry:
        return entry
    start   = parse_tw_time(entry["start"])
    end     = parse_tw_time(entry["end"])
    minutes = int((end - start).total_seconds() // 60)

    bonus_map = [5, 5, 5, 15]
    bonus = 0
    if minutes > 0:
        bonus += bonus_map[0]
    for i in range(1, len(bonus_map)):
        if minutes >= (i + 1) * 15:
            bonus += bonus_map[i]

    new_entry = entry.copy()
    new_entry["end"] = (end + timedelta(minutes=bonus)).isoformat()
    return new_entry


def adjust_entries(
    entries: list[dict],
    pause: tuple[int, int, timedelta] | None = None,
) -> list[dict]:
    """
    Recale les entrées bout à bout (séparateur de 1 min).

    Si *pause* est fourni (trigger_h, trigger_m, duration), une pause est
    insérée une seule fois : après la première tâche dont la fin est >= à
    l'heure de déclenchement locale. La tâche suivante démarre alors
    1 min après la fin de la pause.

    Sans *pause*, le recalage est un simple enchaînement.
    """
    adjusted   = []
    prev_end: datetime | None = None
    pause_done = False

    for entry in entries:
        new_entry = entry.copy()

        if "end" not in entry:
            # Tâche en cours : on l'ancre telle quelle et on sort
            prev_end = datetime.now(tz=timezone.utc)
            adjusted.append(new_entry)
            continue

        start    = parse_tw_time(entry["start"])
        end      = parse_tw_time(entry["end"])
        duration = end - start

        if prev_end is None:
            # Première entrée : on l'ancre sur son heure réelle
            prev_end = end
            adjusted.append(new_entry)
            continue

        # Faut-il insérer la pause avant cette entrée ?
        if pause and not pause_done:
            trigger_h, trigger_m, pause_duration = pause
            trigger = pause_trigger_utc(prev_end, trigger_h, trigger_m)
            if prev_end >= trigger:
                prev_end   = prev_end + pause_duration
                pause_done = True

        new_start = prev_end + timedelta(minutes=1)
        new_end   = new_start + duration

        new_entry["start"] = new_start.isoformat()
        new_entry["end"]   = new_end.isoformat()
        prev_end = new_end
        adjusted.append(new_entry)

    return adjusted
