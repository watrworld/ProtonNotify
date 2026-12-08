#!/data/data/com.termux/files/usr/bin/bash

set -e
cd "$HOME/protonnotify"

export GPG_TTY=$(tty)
gpg-connect-agent updatestartuptty /bye

echo "Unlocking password store..."
pass show protonnotify/bridge > /dev/null

termux-wake-lock

if ! tmux has-session -t bridge 2>/dev/null; then
    echo "Starting Proton Bridge..."
    tmux new-session -d -s bridge 'proton-bridge --cli'
fi

if ! tmux has-session -t protonnotify 2>/dev/null; then
    echo "Waiting for Proton Bridge synchronization..."

    READY=0

    for ((i=0; i<300; i++)); do
        if tmux capture-pane -p -S -200 -t bridge 2>/dev/null |
            grep -q "A sync has finished"; then
            READY=1
            break
        fi
        sleep 2
    done

    if [ "$READY" -ne 1 ]; then
        echo "Synchronization not confirmed. Startup aborted."
        exit 1
    fi

    echo "Bridge synchronization complete."
    echo "Starting ProtonNotify..."

    tmux new-session -d -s protonnotify \
        "cd '$HOME/protonnotify' && python proton_notify.py"
fi

echo "Startup complete. Sessions:"
tmux ls
