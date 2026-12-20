#!/bin/sh
# Live demo entry point (InterSystems Developer Cloud): start SCO, install DryShift into it
# with the same install.py as the local edition, then serve the shift board on $PORT.
# The board takes the public web port (52773); IRIS's own web server moves to 52774.
set -e
cd /dryshift
iris start IRIS quietly
export PATH=/dryshift/devcloud/bin:$PATH
export DEVCLOUD_APP=/dryshift
export DEVCLOUD_DESK="python3 -B /dryshift/desk.py"
export DRYSHIFT_SCO_URL=http://127.0.0.1:52774
export DRYSHIFT_IRIS_PORT=52774
export DRYSHIFT_PORT="${PORT:-52773}" DRYSHIFT_LISTEN_PORT="${PORT:-52773}"
echo "Installing DryShift into SCO..."
python3 install.py
# install.py started the board in the background to check it; run it in the foreground now.
kill "$(cat /tmp/desk.pid)" 2>/dev/null || true
sleep 1
set -a; . /dryshift/.env; set +a
exec python3 -B /dryshift/desk.py
