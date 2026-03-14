#!/bin/bash
tmux new-session -s tasking \; \
  split-window -v -l 16 \; \
  split-window -h -p 35 \; \
  select-pane -t 0 \; \
  send-keys "tt" C-m \; \
  select-pane -t 2 \; \
  send-keys "taskfollow" C-m \; \
  split-window -v -l 6 \; \
  select-pane -t 3 \; \
  run-shell "sleep 0.2" \; \
  clock-mode \; \
  select-pane -t 1

