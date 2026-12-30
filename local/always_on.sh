#!/bin/bash
# Keep the local version open without anyone: starts with the computer, starts again if it stops.
#   local/always_on.sh install | restart | off | log
NAME=hungrygame.local
main() {
  cd "$(dirname "$0")/.." || exit 1
  ROOT=$PWD; PLIST="$HOME/Library/LaunchAgents/$NAME.plist"; LOG="$ROOT/.cache/app.log"; ME="gui/$(id -u)"
  mkdir -p .cache
  case "$1" in
    run)                                                   # what the computer calls
      export PATH="/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin" GIT_TERMINAL_PROMPT=0 PYTHONUNBUFFERED=1
      [ "$(stat -f %z "$LOG" 2>/dev/null || echo 0)" -gt 1000000 ] && : > "$LOG"
      echo "--- $(date '+%F %T') starting"
      git -c http.lowSpeedLimit=1000 -c http.lowSpeedTime=10 pull -q --ff-only || echo "no update, using what is here"
      if ! .cache/venv/bin/python -c "import fastapi, psycopg, uvicorn, markdown, pypdf" 2>/dev/null || ! cmp -s local/requirements.txt .cache/installed; then
        python3 -m venv --clear .cache/venv && .cache/venv/bin/pip install -q -r local/requirements.txt && cp local/requirements.txt .cache/installed || exit 1
      fi
      exec .cache/venv/bin/python local/app.py ;;
    install)
      mkdir -p "$HOME/Library/LaunchAgents"; rm -f "$PLIST.new"
      plutil -create xml1 "$PLIST.new" && plutil -insert Label -string "$NAME" "$PLIST.new" && plutil -insert ProgramArguments -array "$PLIST.new" &&
      for a in /bin/bash "$ROOT/local/always_on.sh" run; do plutil -insert ProgramArguments -string "$a" -append "$PLIST.new" || exit 1; done
      plutil -insert RunAtLoad -bool true "$PLIST.new"; plutil -insert KeepAlive -bool true "$PLIST.new"; plutil -insert ThrottleInterval -integer 15 "$PLIST.new"
      plutil -insert StandardOutPath -string "$LOG" "$PLIST.new"; plutil -insert StandardErrorPath -string "$LOG" "$PLIST.new"
      plutil -lint -s "$PLIST.new" || exit 1
      launchctl bootout "$ME/$NAME" 2>/dev/null && sleep 2
      mv "$PLIST.new" "$PLIST"; launchctl bootstrap "$ME" "$PLIST" && echo "on: http://localhost:8090" ;;
    restart) launchctl kickstart -k "$ME/$NAME" ;;
    off) launchctl bootout "$ME/$NAME"; rm -f "$PLIST"; echo "off" ;;
    log) tail -n 40 "$LOG" ;;
    *) sed -n 2,3p "$ROOT/local/always_on.sh" ;;
  esac
}
main "$@"; exit
