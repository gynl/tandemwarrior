# taskwarrior #
###############
tt() {
  if [ -n "$TMUX" ]; then
      current_session=$(tmux display-message -p "#{session_name}")
      current_window=$(tmux display-message -p "#{window_index}")
      current_pane=$(tmux display-message -p "#{pane_index}")
      if [ "$current_session" = "tasking" ] && [ "$current_window" = "0" ] && [ "$current_pane" = "1" ]; then
          local cmd
          cmd=$(printf '%q ' "$@")
          tmux send-keys -t tasking:0.0 C-u "clear -x" C-m
          tmux send-keys -t tasking:0.0 C-u "eisenhower ${cmd% }" C-m
          return
      fi
  fi
  clear -x
  eisenhower "$@"
  task _summary
}

twait() {
  child_id=$1
  shift

  task_output=$(task add "$@" +⇻ pri:L dur:1s sch:later)
  echo "$task_output"

  # Extraire l'ID depuis la sortie (ex: "Created task 42.")
  new_id=$(echo "$task_output" | grep -oP 'Created task\s+\K\d+')

  if [ -z "$new_id" ]; then
    echo "❌ Impossible de trouver l'ID de la nouvelle tâche."
    return 1
  fi

  echo "Ajout de la dépendance : tâche $child_id dépend de $new_id"

  task "$child_id" modify dep:$new_id
  if [ -n "$TMUX" ]; then
      tt
  fi
}

tbef() {
  child_id=$1
  shift

  task_output=$(task add "$@")
  echo "$task_output"

  # Extraire l'ID depuis la sortie (ex: "Created task 42.")
  new_id=$(echo "$task_output" | grep -oP 'Created task\s+\K\d+')

  if [ -z "$new_id" ]; then
    echo "❌ Impossible de trouver l'ID de la nouvelle tâche."
    return 1
  fi

  echo "Ajout de la dépendance : tâche $child_id dépend de $new_id"

  task "$child_id" modify dep:$new_id
  if [ -n "$TMUX" ]; then
      tt
  fi
}

# Récupérer les tâches blockée par id (≍ task depends:$(task _get XX.uuid) ids)
# tblb<id|uuid>
# Exemple : tblb 12
tblb() {
  local ref="$1"
  if [[ -z "$ref" ]]; then
    echo "Usage : tblb <id|uuid>" >&2
    return 2
  fi

  # Si c'est un ID numérique, on récupère l'UUID correspondant
  if [[ "$ref" =~ ^[0-9]+$ ]]; then
    local uuid
    uuid="$(task _get "$ref.uuid" 2>/dev/null)"
    if [[ -z "$uuid" ]]; then
      echo "Impossible de résoudre l'ID $ref en UUID (tâche introuvable ?)" >&2
      return 1
    fi
    ref="$uuid"
  fi

  # Exécute le rapport demandé (ls) avec les overrides fournis
  task "depends.contains:$ref" \
    rc.report.ls.columns=id,description \
    rc.report.ls.labels=id,desc \
    rc.report.ls.filter= \
    rc.color:0 \
    rc.verbose=nothing \
    ls
}


tdead() {
    local id=$1
    shift
    output=$(task "$id" modify +dead due: sch:later pri:L)
    echo "$local_id modifiée"
}
turg() {
    # Récupérer l’ID de la tâche active
    local current_id
    current_id=$(task +ACTIVE _ids)
    local ctx
    ctx=$(task _get rc.context)
    local ctx_tag
    [[ -n "$ctx" && "$ctx" != "none" ]] && ctx_tag="..${ctx}"
    # Stopper la tâche actuelle
    # task "$current_id" stop >/dev/null ## Je préfère continuer à voir qu’elle est démarrée dans taskwarrior
    timew stop >/dev/null

    # Créer la tâche urgence
    local new_id
    new_id=$(task add "${1:-interruption}" +intb pri:M due:now | grep -oP '(?<=Created task )[0-9]+')


    # La démarrer
    task "$new_id" start >/dev/null
    # Synchroniser Timewarrior (tag = TWXXXX par exemple)
    local uuid
    uuid=$(task "$new_id" _uuid | cut -d - -f1)
    # Projet éventuel (posé par le contexte) : tag .P.<projet>
    local prj
    prj=$(task _get "$new_id.project")

    timew start ${ctx_tag:+"$ctx_tag"} ${prj:+".P.$prj"} ".TW.$uuid" >/dev/null

    echo "🚨 Nouvelle tâche urgence créée : ID $new_id"
    echo "Timewarrior tag .TW.$uuid"
  if [ -n "$TMUX" ]; then
      tt
  fi
}

tren() {
    local id="$1"
    shift
    local new_desc="$*"

    #Vérifier présence ID
    if [[ -z "$id" || ! "$id" =~ ^[0-9]+$ || -z "$new_desc" ]]; then
        echo "Manque l’ID !"
        return 1
    fi

    local uuid=$(task $id _uuid | cut -d - -f1)
    local current_desc=$(task _get "$uuid".description)

    if [[ "$current_desc" != "interruption" ]]; then
        echo "La tâche actuelle est : \"$current_desc\""
        read -p "Voulez-vous vraiment la renommer ? (o/[N])" confirm
        if [[ "$confirm" != "o" && "$confirm" != "O" ]]; then
            echo "Opération annulée."
            return 1
        fi
    fi


    if [[ -z "$id" || -z "$new_desc" ]]; then
        echo "Usage: tren <id> <nouvelle description>"
        return 1
    fi

    # Modifier la tâche Taskwarrior
    task "$id" modify "$new_desc"

    # Exporter tous les intervalles en JSON
    local tmpfile=$(mktemp)
    timew export :ids > "$tmpfile"

    # Intervalles portant .TW.$uuid : on remplace la description (tags libres)
    # en gardant les tags préfixés (.., .P., .TW.)
    local interval_id free_tags
    for interval_id in $(jq -r --arg t ".TW.$uuid" '.[] | select(any(.tags[]?; . == $t)) | .id' "$tmpfile"); do
        mapfile -t free_tags < <(jq -r --argjson i "$interval_id" \
            '.[] | select(.id == $i) | .tags[] | select(startswith(".") | not)' "$tmpfile")
        (( ${#free_tags[@]} )) && timew untag @"$interval_id" "${free_tags[@]}"
        timew tag @"$interval_id" "$new_desc"
    done

    rm -f "$tmpfile"

    echo "✏️ Tâche $id renommée et synchronisée avec Timewarrior (.TW.$uuid)."
  if [ -n "$TMUX" ]; then
      tt
  fi
}
twreg() {
    local search="${!#}"
    local range=""

    if [ "$#" -gt 1 ]; then
        range="${@:1:(($#-1))}"
    fi

    # 1. Extraction des IDs (on filtre strictement ceux qui commencent par @)
    local ids=$(timew summary $range :ids 2>/dev/null | grep -i "$search" | awk '{print $1}' | grep '^@')

    if [ -z "$ids" ]; then
        # Ici on utilise des doubles guillemets et on évite l'apostrophe piégeuse
        echo "Aucun intervalle trouvé pour [$search] dans la plage sélectionnée."
    else
        # 2. Affichage final (uniquement les IDs pour éviter le conflit de filtre)
        timew summary $ids
    fi
}
