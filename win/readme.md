Script permettant l’execution via powershell dans une tâche planifiée Windows passant par WSL.

### Dans le Planificateur de tâches**, configure l'action ainsi :
- **Programme/script :** `wscript.exe`
- **Arguments :** `<chemin vers tasking>\win\tasksync.vbs`
- **Démarrer dans :** *(laisser vide)*

C’est le meilleur moyen que j’ai trouvé pour éviter l’ouverture d’une fenêtre de terminal intempestive. 

---
