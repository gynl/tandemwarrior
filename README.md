# tasking

Configuration personnelle et outils pour [Taskwarrior](https://taskwarrior.org/) et [Timewarrior](https://timewarrior.net/) : configs, hooks, scripts et alias shell.

---

## Prérequis

- **[Taskwarrior](https://taskwarrior.org/)** ≥ 3.x  
- **[Timewarrior](https://timewarrior.net/)** ≥ 1.x  
- **Python 3** avec les dépendances suivantes :
  ```
  pip install rich isodate python-dateutil icalendar
  ```
- **[Taskwarrior Nautical](https://github.com/catanadj/taskwarrior-nautical)** (pour `config-nautical.toml`) — optionnel
- **tmux** — optionnel, utilisé par `start.sh` et plusieurs scripts
- **jq** — utilisé par `tren` dans `task_functions.sh`

---

## Installation

```bash
git clone https://github.com/gynl/tasking.git ~/tasking
```

### 1. Symlinks de configuration

```bash
ln -sf ~/tasking/configs/taskrc ~/.taskrc 
ln -sf ~/tasking/configs/config-nautical.toml ~/config-nautical.toml
ln -sf ~/tasking/shell/start.sh ~/start.sh
```

> ⚠️ `taskrc` référence `~/.taskrc_credentials` (ligne `include ~/.taskrc_credentials`).  
> Créez ce fichier séparément pour y placer vos identifiants de synchronisation (ex. Taskserver). Il ne doit **pas** être versionné.

### 2. Hooks Taskwarrior

Créer des liens symboliques ou copiez les hooks dans le répertoire de hooks de Taskwarrior (`~/.task/hooks/`) et rendez-les exécutables :

```bash
chmod +x ~/.task/hooks/*.py
ln -sf ~/tasking/hooks/on-addORmodify.normalize-priority.py ~/.task/hooks/on-add.normalize-priority.py
ln -sf ~/tasking/hooks/on-addORmodify.normalize-priority.py ~/.task/hooks/on-modify.normalize-priority.py
ln -sf ~/tasking/hooks/on-addOrModify.est-to-duration.py ~/.task/hooks/on-add.est-to-duration.py
ln -sf ~/tasking/hooks/on-addOrModify.est-to-duration.py ~/.task/hooks/on-modify.est-to-duration.py

```

### 3. PATH et sources shell

Ajoutez ces lignes à votre `~/.bashrc` (ou `~/.zshrc`) :

```bash
export PATH="$HOME/tasking/scripts:$PATH"
source "$HOME/tasking/shell/aliases"
source "$HOME/tasking/shell/task_functions.sh"
```

### 4. Variable d'environnement (optionnel)

`TASKW_PC_TAG` est utilisé par `taskw` et `task_functions.sh` pour taguer les sessions Timewarrior avec un identifiant machine. Définissez-la si vous synchronisez Timewarrior entre plusieurs postes :

```bash
export TASKW_PC_TAG="desktop"   # ou "laptop", etc.
```

---

## Structure

```
tasking/
├── configs/
│   ├── taskrc              # Configuration Taskwarrior principale
│   ├── taskrc_mobile       # Variante mobile (allégée)
│   └── config-nautical.toml
├── hooks/
│   ├── on-addORmodify-normalize-priority.py  # Normalise la casse de la priorité
│   └── on-addORmodify.est-to-duration.py     # Convertit l'UDA `est` (×15 min) en `duration` ISO 8601
├── scripts/
│   ├── eisenhower      # Affichage matriciel des tâches (priorité × urgence)
│   ├── taskctrl        # Vérification interactive de la qualité des tâches (priorité, échéance, &c.)
│   ├── taskfollow      # Suivi en temps réel des tâches actives (rich + live)
│   ├── taskw           # Wrapper task + timew (start/stop synchronisés)
│   ├── tpurge          # Suppression + purge de tâches en une commande
│   ├── tw2graph        # Export Timewarrior → graphique (gnuplot/terminal)
│   ├── tw2ics          # Export Timewarrior → fichier .ics (calendrier)
│   └── tws             # Export/import de sessions Timewarrior (.tws)
├── shell/
│   ├── aliases         # Alias Taskwarrior/Timewarrior
│   ├── task_functions.sh  # Fonctions shell (tt, twait, tbef, turg, tren…)
│   └── start.sh        # Lancement d'une session tmux préconfigurée
└── install             # Notes d'installation (ce fichier)
```

---

## Utilisation rapide

| Commande | Description |
|----------|-------------|
| `tt`               | Affiche la matrice Eisenhower + résumé |
| `t <id>`           | Alias pour `taskw` (start/stop avec sync Timewarrior) |
| `ta <desc>`        | Ajouter une tâche |
| `tr`               | Lancer `taskctrl` (vérification qualité des tâches) |
| `tpurge <id>`      | Supprimer et purger une tâche définitivement |
| `turg <desc>`      | Créer une tâche urgente et la démarrer immédiatement |
| `tren <id> <desc>` | Renomme une tâche dans taskwarrior et timewarrior |
| `tws --date today` | Exporter la session Timewarrior du jour |
| `tw2ics --date YYYY-MM-DD` | Générer un `.ics` depuis Timewarrior |
| `start.sh`         | Ouvrir la session tmux de travail |

---

## Licence

Voir [LICENSE](LICENSE).
