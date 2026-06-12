#!/usr/bin/env python3
# Hook Taskwarrior on-exit — enregistre le timestamp de la dernière synchro
# Installer dans : ~/.task/hooks/on-exit-lastsync
# chmod +x ~/.task/hooks/on-exit-lastsync

import os
import sys
import json

# Lire les données passées par Taskwarrior sur stdin (obligatoire pour les hooks)
input_data = sys.stdin.read()

# Détecter si la commande exécutée était `task sync`
# Taskwarrior passe la commande dans la première ligne JSON (clé "command")
command = ""
for line in input_data.splitlines():
    line = line.strip()
    if not line:
        continue
    try:
        data = json.loads(line)
        command = data.get("command", "")
        break
    except json.JSONDecodeError:
        continue

if command == "sync":
    marker = os.path.expanduser("~/tmp/taskwarriorlastsync")
    os.makedirs(os.path.dirname(marker), exist_ok=True)
    # Touch du fichier — le mtime suffit, contenu vide
    with open(marker, "w") as f:
        pass

# Réémettre les données sur stdout (obligatoire)
print(input_data, end="")
