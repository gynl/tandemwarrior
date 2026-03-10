#!/usr/bin/python3
# -*- coding: utf-8 -*-
"""
version: 163.06

Historique des modifications :
    - 163.06 :
        * Adaptation du filtre "dur"
        * Ajout de duration_to_minutes(iso)
    - 163.02 :
        * Remplacement estimate → duration + motivation
    - 162.18 :
        * Correction mineure d’affichage
        * FIX Bug d’affichage en mode -f où les tâches blockée par une status:waiting s’affichent comme normale.
    - 262.16 :
        * Correction du filtre -f/-b pour l’affichage du témoin de chaînage
            - Suppression du filtre général et filtrage des lignes à l’affichage
    - 262.10.1  :
        * Ajout d’un filtre persistent -BLOCKED
    - 262.10:
        * Légère modification de style lorsqu’estimate_filter est activé
        * Prise en charge de uda.ref
        * Modification de l’affichage du projet
"""
import re
import json
import sys
import subprocess
import isodate
from datetime import datetime, timedelta
from dateutil import parser as dtparser
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.text import Text
from rich import box
from functools import lru_cache
from datetime import datetime, timedelta
from dateutil import tz, parser as dtparser
from pathlib import Path

console = Console()
STATE_FILE = Path.home() / ".cache" / "eisenhower" / "state.json"

def load_state():
    try:
        if STATE_FILE.exists():
            with STATE_FILE.open() as f:
                return json.load(f)
    except Exception:
        pass
    return {}

def save_state(state):
    try:
        STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
        with STATE_FILE.open("w") as f:
            json.dump(state, f)
    except Exception:
        pass


@lru_cache
def get_pending_or_waiting_uuid():
    result = subprocess.run(["task", "(status:pending or status:waiting)", "export"], capture_output=True, text=True)
    tasks = json.loads(result.stdout)
    return set(task["uuid"] for task in tasks)

def is_blocked(task):
    pending = get_pending_or_waiting_uuid()
    return any(dep in pending for dep in task.get("depends", []))

def is_blocking(task, all_tasks):
    """Détermine si la tâche en bloque d'autres via leur champ 'depends'."""
    tid = str(task.get("id"))
    uuid = task.get("uuid")

    for other in all_tasks:
        depends = other.get("depends", [])
        if isinstance(depends, str):
            depends = depends.split(',')
        if tid in depends or uuid in depends:
            return True
    return False



def format_relative_date(date_str,insert=None):
    if not date_str:
        return ""
    try:
        date = dtparser.parse(date_str)
        if date.tzinfo is not None:
            date = date.astimezone(tz.tzlocal()).replace(tzinfo=None)

        now = datetime.now()
        delta = date - now
        days = (date.date() - now.date()).days

        # Choix de la couleur, inchangé
        if days < 0:
            color = "magenta1"
        elif days == 0:
            color = "bright_red"
        elif days == 1:
            color = "red"
        elif days == 2:
            color = "dark_orange3"
        elif days > 32:
            color = "grey70"
        else:
            color = "grey82"

        seconds = int((delta.total_seconds()))

        if seconds > 3500000 :
            return "-"

        sign = "-" if seconds < 0 else ""
        abs_seconds = abs(seconds)

        if abs_seconds >= 604800 :
            val = round(abs_seconds / 604800)
            label = f"{val}w"
        elif abs_seconds >= 86400 :
            val = round(abs_seconds / 86400)
            label = f"{val}d"
        elif abs_seconds >= 3600 :
            val = round(abs_seconds / 3600)
            label = f"{val}h"
        else :
            val = max(1,round(abs_seconds /60))
            label = f"{val}min"

        if insert:
            return f"[{color}]{insert}[/{color}]"
        else:
            return f"[{color}]{sign + label}[/{color}]"

    except Exception as e:
        print(e)
        return ""

def urg_color(value: float) -> str:
    colors = [
        "#808080",  # 0 - gris
        "#6a936a",
        "#55a655",
        "#6fbf4f",
        "#95d147",
        "#c2d73a",  # vert clair → jaunâtre
        "#d8b833",
        "#e6992d",
        "#f27a26",
        "#ec5a20",  # orange
        "#d33f24",
        "#b72927",
        "#991f2a",  # rouge foncé
        "#a02257",
        "#a82685",
        "#b03aa8",
        "#bb52b7",
        "#c66ac6",
        "#d284d2",
        "#e099e0",  # magenta clair
    ]

    n = len(colors)

    # clamp la valeur
    if value < 0:
        return colors[0]
    if value > 50:
        return colors[-1]

    # interpolation linéaire
    index = int((value / 50) * (n - 1))
    return colors[index]


def get_tasks(user_filter=None):
    """
    Récupère les tâches en respectant explicitement le contexte actif (v3) :
      - lit le contexte courant (rc.context)
      - lit son filtre 'read' (rc.context.<name>.read) s'il existe
      - construit la commande export avec ce filtre + user_filter + status:pending
      - force un export JSON sous forme de tableau pour éviter JSONDecodeError
      - coupe couleurs/verbosité pour éviter tout bruit non-JSON
    """
    # 1) Contexte actif
    context = subprocess.run(
        ["task", "_get", "rc.context"],
        capture_output=True, text=True
    ).stdout.strip()

    # 2) Filtre "read" associé au contexte (peut être vide)
    context_read = ""
    if context and context.lower() != "none":
        context_read = subprocess.run(
            ["task", "_get", f"rc.context.{context}.read"],
            capture_output=True, text=True
        ).stdout.strip()

    # 3) Construction de la commande
    cmd = ["task"]

    # — Filtre du contexte si présent (inclut éventuellement des parenthèses et des 'or')
    if context_read:
        # important : on le passe en un seul argument, exactement tel qu'il est défini
        cmd.append(context_read)

    # — Filtre utilisateur éventuel
    if user_filter:
        cmd += user_filter

    # — On restreint aux tâches en cours
    cmd += ["status:pending"]

    # — On force un export JSON en tableau, silencieux et sans couleurs
    cmd += [
        "export",
        "rc.json.array=on",     # garantit [] pour "zéro résultat"
        "rc.color=off",
        "rc.verbose=nothing"
    ]

    result = subprocess.run(cmd, capture_output=True, text=True)

    # 4) Robustesse : si sortie vide, on renvoie une liste vide (par prudence)
    out = result.stdout.strip()
    if not out:
        return []

    # 5) Parse JSON
    return json.loads(out)

def get_blocking(id):
    uuid = subprocess.run(["task", "_get", f"{id}.uuid"], capture_output=True, text=True).stdout.strip()
    return subprocess.run( ["task", f"depends:{uuid}","status.not:deleted","ids"],capture_output=True, text=True).stdout.strip()

def classify_tasks(tasks,sort_by_duration=False):
    quadrants = {
        "IU": [],  # Important & Urgent
        "INU": [], # Important & Not Urgent
        "NIU": [], # Not Important & Urgent
        "NINU": [],# Not Important & Not Urgent
    }
    for task in tasks:
        urgency = task.get("urgency", 0)
        priority = task.get("priority", "ø")  # null = default

        key = ""
        key += "I" if priority == "H" or priority == "M" else "NI"
        key += "U" if urgency >= 13 else "NU"

        tid = task.get("id", "?")
        desc = task.get("description", "").strip()
        urgency = task.get("urgency",0)
        motivation = task.get("motivation","")
        priority = task.get("priority", " ")
        blocked = is_blocked(task)
        blocking = is_blocking(task, tasks)
        due = task.get("due")
        sch = task.get("scheduled")
        rap = task.get("rappel")
        somme = task.get("sum", "")
        started = task.get("start",None)
        anchor = task.get("anchor", "")
        cp = task.get("cp","")
        tags = task.get("tags",[])
        annotations = [f"{datetime.strptime(a['entry'],'%Y%m%dT%H%M%SZ').strftime('%m-%d')}: {a['description'][:50]}" for a in task.get("annotations",[])]
        project = task.get("project",None)
        duration = task.get("duration","PT1M")
        reference = task.get("ref",None)

        quadrants[key].append((tid, desc, urgency, duration, motivation, priority, blocked, blocking, started, tags, due,sch,rap, somme, annotations, project, reference, anchor, cp))

    if sort_by_duration:
        for key in quadrants:
            quadrants[key].sort(key=lambda t: (duration_to_minutes(t[3]), -t[2], -t[2]))
    else:
        for key in quadrants:
            quadrants[key].sort(key=lambda t: -t[2])
    return quadrants


def duration_to_minutes(iso):
    if not iso:
        return 0
    try:
        td = isodate.parse_duration(iso)
        return int(td.total_seconds() // 60)
    except Exception:
        return 0

def duration_symbol(iso):
    if not iso:
        return Text("-",style="dim")

    try:
        total_minutes = duration_to_minutes(iso)
        full = total_minutes // 60
        remainder = total_minutes % 60
        symbols = ["◉"] * full
        if total_minutes > 301:
            return Text(iso[2:],style="dim")
        elif total_minutes < 5:
            return Text("", style="dim")
        if remainder > 0 :
            if remainder <= 20:
                symbols.append("◔")
            elif remainder <= 40:
                symbols.append("◑")
            elif remainder <= 50:
                symbols.append("◕")
            else:
                symbols.append("◉")
        return Text("".join(symbols))
    except:
        return Text("?",style="red")

def mot_symbol(mot=0):

        return Text("",style="dim")



def build_table(tasks, title, color, sort_by_duration=False):
    table = Table(
        title=title,
        title_style=color,
        expand=True,
        box=None,
        show_header=False,
        pad_edge=False,
    )

    # Définition des colonnes (tu peux jouer avec justify / width / no_wrap)
    table.add_column("Urg ID", justify="right", no_wrap=True, width=7, min_width=7)       # urg + pri
    table.add_column("Logos", justify="left", no_wrap=True)      # icon_prefix
    table.add_column("Est", justify="left", no_wrap=True)      # est_symbol
    table.add_column("Description", justify="left")              # desc + due/sch/somme
    for tid, desc, urg, duration, motivation, pri, blocked, blocking, started, tags, due, sch, rap, somme, annotations, project, reference, anchor, cp in tasks:
        # tags
        tag_icons = {
                "next": "[blink2][yellow1]✱[/yellow1]  ",
                "r1": "[blink2][red]𝟚[/red][blink2]", #"",
                "r2": "[blink2][bright_red]𝟛[/bright_red][/blink2]", #"𝟚",
                "rx": "[blink2][magenta1]𝕩[/magenta1][blink2]", #"𝟚",
                "pognon": "💰 ",
                "tyf" : "🤍",
                "ujpê": "[bright_black]🕱[/bright_black]",
                }
        icon_tags = [tag for tag in tags if re.search(r"[^\w]|𒍝|𝌠", tag)]
        if (anchor and anchor != "") or (cp and cp != ""):
            icon_tags.append("⟳")
        for tag in tags:
            if tag in tag_icons:
                icon_tags.append(tag_icons[tag])

        icon_prefix = " ".join(icon_tags) # + " " if len(icon_tags) > 0 else ""

        # Styles
        dead = False
        if any("ujpê" in element for element in tags):
            dead = True
            substyle = "grey15"
        elif started:
            icon_prefix += "[blink2][dark_orange3]▷[/dark_orange3]"
            substyle = "bold white on dark_orange3"
        elif blocked:
            substyle = f"dim {color}"  # "italic black on grey37"
        elif "next" in tags:
            substyle = "yellow1"
        else:
            substyle = color

        style = color

        # Labels
        due_label = format_relative_date(due or None)
        sch_label = format_relative_date(sch or None)
        rap_label = format_relative_date(rap or None, insert='🕭')
        pri_symbol = {"H": "↑", "M": " ", "L": "↓"}.get(pri, " ")

        # Colonne 1 : urgence + priorité + id
        urg_id_cell = f"[white]{pri_symbol}{urg:>2.0f}[{urg_color(urg)}]{'▐' if sort_by_duration else '│'}[/white][{style}]{tid:>3}[/{style}]"

        # Colonne 2 : logos
        logos_cell = f"{icon_prefix}"

        # Colonne 3 : Motivation + estimation
        est_cell = f"[{style}]{duration_symbol(duration)} [/{style}]"

        # Colonne 4 : description et infos complémentaires
        proj = (f"[u]{project}[/u]⦂ ") if project else ''
        ref = (f"[reverse dim] {reference} [/reverse dim]") if reference else ''


        annonce = (
            f"[{substyle}]⧮ [/]"
            if blocking and blocked else
            f"[{substyle}]◼ [/]"
            if blocking else
            f"[{substyle}]〓 [/]"
            if blocked else
            "  "
        )

        desc_cell = (
            f"{annonce}"
            f"[{substyle}]{proj}{desc} {ref}[/] "
            f"[italic]{sch_label}[/italic] "
            f"{'[underline]' if due else ''}{due_label}{'[/underline]' if due else ''} "
            f"{f'[italic][grey89 on grey11] {somme} [/] ' if somme else ''}"
            f"{rap_label if rap else ''}"
        )


        if len(annotations)>1 and not dead:
            desc_cell += f"\n    [italic dim]↳ ({len(annotations)-1}) + " + annotations[-1] + "[/italic dim]"
        elif len(annotations)>0 and not dead:
            desc_cell += "\n" + "\n".join(f"    [italic dim]↳ {a}[/italic dim]" for a in annotations)

        try:
            table.add_row(urg_id_cell, logos_cell, est_cell, desc_cell)
            if any(x is None for x in (pri,sch or due,duration)):
                raise Exception("valeur nulle")
        except Exception:
            table.add_row(f"│[dark_red]!!!", "", "", "   [red3]↳ Ligne incorrecte[/red3] - Commande `tr` nécessaire")
    if not tasks:
        table.add_row("", "", "", "[dim]Aucune tâche[/dim]")

    return table

def display_matrix(quadrants, sort_by_duration=False, show_blocked=True):
    def ensure_table_or_placeholder(tasks, title, color):
        if tasks:
            return build_table(tasks, title, color,sort_by_duration)
        else:
            # Crée une table vide avec une largeur minimale pour garder l’alignement
            table = Table(expand=True, box=None, show_header=False)
            table.add_column(" ", width=50)
            table.add_row(" ")
            return table
    if not show_blocked:
        for k in ("IU","INU","NIU","NINU"):
            quadrants[k] = [t for t in quadrants[k] if not t[6]] # t[6] = blocked

    grid = Table(expand=True, show_header=False, show_lines=True, box=box.MINIMAL, padding=(0,0))
    grid.add_column(ratio=1)
    grid.add_column(ratio=1)

    grid.add_row(
        ensure_table_or_placeholder(quadrants["IU"], "🔥 [underline]IMPORTANT & URGENT[/underline]", "bold green"),
        ensure_table_or_placeholder(quadrants["INU"], "📅 [underline]IMPORTANT & NON URGENT[/underline]", "dark_orange")
    )

    grid.add_row(
        ensure_table_or_placeholder(quadrants["NIU"], "🎯 [underline]NON IMPORTANT & URGENT[/underline]", "bold blue"),
        ensure_table_or_placeholder(quadrants["NINU"], "💤 [underline]NON IMPORTANT & NON URGENT[/underline]", "white")
    )

    console.print(Panel(grid, title=f"Matrice d’Eisenhower{' ([red]Dur[/red] ↓)'if sort_by_duration else ''}{'[grey](-blocked)[/grey]' if not show_blocked else ''}", padding=(0, 0)))

if __name__ == "__main__":
    #user_filter = sys.argv[1:]
    #use_duration_sort = any(opt in ("-e","--duration") for opt in user_filter)
    #user_filter = [opt for opt in user_filter if opt not in ("-e","--duration")]
    args = sys.argv[1:]

    state = load_state()
    last_sort = state.get("sort", "natural")  # défaut historique
    last_block = state.get("blocked", "show")

    force_duration = any(opt in ("-d", "--duration") for opt in args)
    force_natural  = any(opt in ("-n", "--natural") for opt in args)
    force_show_blocked = any(opt in ("-b", "--blocked") for opt in args)
    force_hide_blocked = any(opt in ("-f", "--free") for opt in args)

    # Nettoyage des args pour task
    user_filter = [
                opt for opt in args
                if opt not in ("-d", "--duration", "-n", "--natural",
                               "-b", "--blocked", "-f", "--free")
                ]

    if force_duration:
        use_duration_sort = True
        state["sort"] = "duration"
    elif force_natural:
        use_duration_sort = False
        state["sort"] = "natural"
    else:
        use_duration_sort = (last_sort == "duration")

    if force_show_blocked:
        show_blocked = True
        state["blocked"] = "show"
    elif force_hide_blocked:
        show_blocked = False
        state["blocked"] = "hide"
    else:
        show_blocked = (last_block == "show")


    save_state(state)

    all_tasks = get_tasks(user_filter)

    #if not show_blocked:
    #    all_tasks = [t for t in all_tasks if not is_blocked(t)]

    quadrants = classify_tasks(all_tasks,sort_by_duration=use_duration_sort)
    display_matrix(quadrants, sort_by_duration=use_duration_sort, show_blocked=show_blocked)
