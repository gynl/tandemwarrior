#!/usr/bin/env python3
# Hook Taskwarrior on-exit — enregistre le timestamp de la dernière synchro
# Installer dans : ~/.task/hooks/on-exit-lastsync.py (symlink)
# chmod +x ~/.task/hooks/on-exit-lastsync.py

import os
import sys

# Lire (et jeter) les données passées par Taskwarrior sur stdin. On-exit peut
# recevoir 0 à N lignes JSON de tâches (ex: la tâche modifiée par `task done`
# juste avant sync/exit). Il FAUT les lire pour vider le pipe proprement, mais
# on ne doit PAS les réémettre : un hook on-exit doit produire 0 ligne JSON en
# sortie. Les réémettre casse Taskwarrior avec :
#   "Hook Error: Expected 0 JSON task(s), found N, in hook script: ..."
sys.stdin.read()

# Détecter si la commande exécutée était `task sync`.
# Avec l'API Hooks v2, Taskwarrior NE met PAS la commande dans le JSON de stdin
# (qui ne contient de toute façon que des tâches ajoutées/modifiées, et `sync`
# n'en produit généralement aucune). La commande est passée en argument de la
# ligne de commande du hook, sous la forme "command:<nom>".
# Important : le nom interne de la commande `task sync` est "synchronize",
# pas "sync" (vérifié via `task rc.debug.hooks=2 sync`, Taskwarrior 3.4.1).
# Réf : https://taskwarrior.org/docs/hooks2/
command = ""
for arg in sys.argv[1:]:
    if arg.startswith("command:"):
        command = arg.split(":", 1)[1]
        break

if command == "synchronize":
    marker = os.path.expanduser("~/tmp/taskwarriorlastsync")
    os.makedirs(os.path.dirname(marker), exist_ok=True)
    # Touch du fichier — le mtime suffit, contenu vide
    with open(marker, "w") as f:
        pass

# Pas de sortie : un hook on-exit ne doit émettre aucune ligne JSON de tâche.
sys.exit(0)
