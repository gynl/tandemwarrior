#!/bin/bash
tmux new-session -s tasking \; \
  split-window -v -l 16 \; \
  split-window -v -l 2 \; \
  select-pane -t 1 \; \
  split-window -h -p 35 \; \
  split-window -v -l 6 \; \
  select-pane -t 0 \; \
  send-keys "tt" C-m \; \
  select-pane -t 2 \; \
  send-keys "taskfollow" C-m \; \
  select-pane -t 3 \; \
  send-keys "tclock" C-m \; \
  select-pane -d -t 3 \; \
  select-pane -t 4 \; \
  send-keys "tw2graph --live" C-m \; \
  select-pane -t 1 \; \
  set-hook -g after-resize-window \
  "run-shell 'tmux resizep -t tasking:0.1 -y 3 ; tmux resizep -t tasking:0.2 -y 16 ; tmux resizep -t tasking:0.3 -y 6 ; tmux resizep -t tasking:0.4 -y 6'"

