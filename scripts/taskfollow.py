#!/home/geo/.venv/eisenhower/bin/python
# taskfollow.py — version corrigée avec matching UUID robuste et affichage fiable

import subprocess
import json
import time
import re
from rich.console import Console
from rich.table import Table
from rich.live import Live

console = Console()


# --------------------------
#  Fonctions utilitaires
# --------------------------

def get_active_tasks():
    """Renvoie la liste des tâches Taskwarrior actives."""
    result = subprocess.run(["task", "+ACTIVE", "export"], capture_output=True, text=True)
    if result.stdout.strip():
        try:
            return json.loads(result.stdout)
        except json.JSONDecodeError:
            return []
    return []


def timew_get(cmd):
    """Appelle timew get <...> et retourne le résultat nettoyé."""
    r = subprocess.run(cmd, capture_output=True, text=True)
    return r.stdout.strip().strip('"').strip("'")


def get_timewarrior_active():
    """Renvoie 1 si une tâche est active dans Timewarrior, 0 sinon."""
    result = subprocess.run(["timew", "get", "dom.active"], capture_output=True, text=True)
    return int(result.stdout.strip() or 0)


def get_timewarrior_tags():
    """
    Récupère le tag1 et le tag2 de la tâche active.
    tag1 = "-TW-<UUID>" (celui qui nous intéresse)
    tag2 = description (parfois vide)
    """
    tag1 = timew_get(["timew", "get", "dom.active.tag.1"])
    tag2 = timew_get(["timew", "get", "dom.active.tag.2"])
    return tag1, tag2


def get_timewarrior_duration():
    """Renvoie la durée brute PTxxHxxMxxS."""
    return timew_get(["timew", "get", "dom.active.duration"])


def parse_duration(duration):
    """Extrait H M S du format timewarrior PTxxHxxMxxS."""
    if not duration or not duration.startswith("PT"):
        return 0, 0, 0
    match = re.match(r"PT(\d+H)?(\d+M)?(\d+S)?", duration)
    hours = int(match.group(1)[:-1]) if match and match.group(1) else 0
    minutes = int(match.group(2)[:-1]) if match and match.group(2) else 0
    seconds = int(match.group(3)[:-1]) if match and match.group(3) else 0
    return hours, minutes, seconds

def get_task_summary_info():
    """
    Parse `task _summary` pour extraire :
      - context (ou None)
      - local_changes (int)
    """
    result = subprocess.run(["task", "_summary"], capture_output=True, text=True)
    lines = result.stderr.splitlines()

    context = None
    local_changes = 0

    for line in lines:
        # Contexte
        if line.startswith("Context '"):
            # ex: Context 'home' set. Use 'task context none' to remove.
            m = re.search(r"Context '([^']+)'", line)
            if m:
                context = m.group(1)

        # Changements locaux
        if "local changes" in line:
            # ex: "There are 2 local changes.  Sync required."
            m = re.search(r"(\d+)\s+local changes", line)
            if m:
                local_changes = int(m.group(1))

    return context, local_changes


# --------------------------
#  Matching UUID
# --------------------------

def match_task_by_uuid(tasks, uuid_candidate):
    """
    Identifie une tâche Taskwarrior dont l'UUID correspond au préfixe fourni
    (cas typical de Timewarrior qui contient l'UUID tronqué).
    """

    if not uuid_candidate:
        return None

    uuid_candidate = uuid_candidate.lower()

    for t in tasks:
        full_uuid = t.get("uuid", "").lower()
        if full_uuid.startswith(uuid_candidate):
            return t

    return None


# --------------------------
#  Construction du tableau
# --------------------------

def build_table():
    tasks = get_active_tasks()
    active = get_timewarrior_active()

    current_tag1 = None
    current_tag2 = None
    current_uuid = None
    current_task = None
    duration = None

    if active:
        # Tags timewarrior
        current_tag1, current_tag2 = get_timewarrior_tags()
        duration = get_timewarrior_duration()

        # Extraction UUID depuis tag "-TW-<UUID>"
        if current_tag1 and current_tag1.startswith("-TW-"):
            current_uuid = current_tag1[len("-TW-"):].strip().lower()

        # Matching via UUID
        current_task = match_task_by_uuid(tasks, current_uuid)

        # Fallback par description si Timewarrior n'a pas le second tag
        if not current_task and current_tag2:
            for t in tasks:
                if t.get("description", "").strip() == current_tag2.strip():
                    current_task = t
                    break

    # Construction liste tâches "Pause"
    paused_tasks = []
    for t in tasks:
        if current_task and t.get("uuid") == current_task.get("uuid"):
            continue
        paused_tasks.append(t)

    # Tableau Rich
    table = Table(show_header=False)
    table.add_column("ID", style="yellow")
    table.add_column("Statut")
    table.add_column("Description")

    # Ajouter les tâches en pause
    for t in paused_tasks:
        table.add_row(
            str(t.get("id", "-")),
            "[orange1]∥ En pause[/orange1]",
            f"[white]{t.get('description', '')}[/white]"
        )

    # Ajouter la tâche en cours
    if current_task:
        h, m, s = parse_duration(duration)
        table.add_row(
            str(current_task.get("id", "-")),
            "[bold green]▶ En cours[/bold green]",
            f"[bold white]{current_task.get('description','')}[/bold white] "
            f"([green]{h:02d}:{m:02d}:{s:02d}[/green])"
        )
    elif current_tag1:
        h, m, s = parse_duration(get_timewarrior_duration())
        table.add_row(
            f"[bold blue]timew[/bold blue]",
            "[bold blue]▶▶▶ [/bold blue]",
            f"[bold white]{current_tag1}[/bold white] "
            f"([green]{h:02d}:{m:02d}:{s:02d}[/green])"
        )


    if len(paused_tasks) == 0 and not current_task:
        table.add_row("-","🔲","[italic grey]Pas de tâche en cours[/italic grey]")

    # Informations locales
    table.add_section()
    ctx, changes = get_task_summary_info()
    table.add_row(
            "",
            f"[bold yellow]'{ctx if ctx else 'none'}'[/bold yellow]",
            f"[cyan][bold]{changes}[/bold] local changes[/cyan]" if changes > 0 else '')
    return table


# --------------------------
#  Boucle principale
# --------------------------

console.clear()

with Live(build_table(), refresh_per_second=1, console=console) as live:
    while True:
        live.update(build_table())
        time.sleep(1)
