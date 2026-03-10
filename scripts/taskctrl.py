#!/usr/bin/env python3
import subprocess
import json
from rich import print
from rich.prompt import Prompt

def get_tasks():
    context = subprocess.run(["task","_get","rc.context"], capture_output=True, text=True).stdout.strip()

    cmd = ["task"]
    if context and context.lower() != "none":
        cmd.extend([f"+"+context[0]])

    cmd.extend(["((status:pending or status:waiting)  )", "export"])

    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        print(f"[red]Erreur à l’execution de task export:[/red] {result.stderr}")
        return []
    if not result.stdout.strip():
        print("[yellow]Aucune tâche récupérée. Contexte actif ?[/yellow]")

    try:
        tasks = json.loads(result.stdout)
    except json.JSONDecodeError as e:
       print("[red]Erreur de décodage JSON:[/red]",e)
       return []

    print(f"[green]Chargé {len(tasks)} tâches[/]")
    return tasks

def show_task(tid):
    subprocess.run(["task", str(tid)], check=False)

def task_mod(tid, correction):
    subprocess.run(["task", str(tid), "mod"] + correction.split(), check=False)

def check_task(task):
    issues = []
    tid = task["id"]

    # 1. Vérifie le contexte
    tags = task.get("tags", [])
    if not (any(len(tag) == 1 for tag in tags) or "sam" in tags):
        issues.append("[orange3][reverse] → [/reverse] Contexte manquant[/] +p +h")

    # 2. Vérifie la date
    if "due" not in task and "scheduled" not in task:
        issues.append("[red][reverse] → [/reverse] Date de fin manquante[/] sch: due:")


    # 3. Vérifie la durée
    if "duration" not in task:
        issues.append("[slate_blue1][reverse] → [/reverse] durée manquante[/] dur:")

    # 4. Vérifie da priorité
    if "priority" not in task:
        issues.append("[chartreuse4][reverse] → [/reverse] Priorité manquante[/] pri:")


    return issues


def main():
    tasks = get_tasks()
    for task in tasks:
        tid = task["id"]
        issues = check_task(task)
        if issues:
            print(f"\n[bold yellow]Tâche {tid} à corriger[/bold yellow]")
            show_task(tid)
            for issue in issues:
                print(issue)
            correction = Prompt.ask(f"[cyan]Commande `mod` à exécuter pour la tâche {tid}[/cyan] (laisser vide pour passer)")
            if correction.strip():
                task_mod(tid, correction)


if __name__ == "__main__":
    main()

