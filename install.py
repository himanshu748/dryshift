"""Bootstrap the isolated DryShift Community Edition instance with Docker Compose."""

import os
from pathlib import Path
import secrets
import subprocess
import time
import urllib.request

ROOT = Path(__file__).resolve().parent
os.chdir(ROOT)
COMPOSE = ["docker", "compose"]
URL = "http://127.0.0.1:" + os.getenv("DRYSHIFT_PORT", "8094")


def session(namespace, commands):
    result = subprocess.run(
        COMPOSE + ["exec", "-T", "sco", "iris", "session", "IRIS", "-U", namespace],
        input=commands + "\nhalt\n",
        text=True,
        capture_output=True,
        timeout=150,
    )
    return result.stdout + result.stderr


def check(namespace, steps):
    script = []
    for line in steps:
        script.append(line)
        script.append(
            "if $system.Status.IsError(sc) do $system.Status.DisplayError(sc) halt"
        )
    script.append('write "DRYSHIFT-OK",!')
    output = session(namespace, "\n".join(script))
    if "DRYSHIFT-OK" not in output or "ERROR #" in output:
        raise RuntimeError(output.replace(password, "***"))


if __name__ == "__main__":
    config = ROOT / ".env"
    if not config.exists() or not config.stat().st_size:
        config.touch(mode=0o600, exist_ok=True)
        config.chmod(0o600)
        config.write_text("DRY_KEY=Ds7!" + secrets.token_hex(20) + "\n")
    password = config.read_text().strip().split("=", 1)[1]
    if not password.startswith("Ds7!") or not password[4:].isalnum():
        raise ValueError("Unexpected DryShift configuration")
    subprocess.run(COMPOSE + ["up", "-d", "sco"], check=True)
    for _ in range(90):
        if "SC READY" in session(
            "SC", 'if ##class(Ens.Director).IsProductionRunning() write "SC READY",!'
        ):
            break
        time.sleep(2)
    else:
        raise RuntimeError(
            "SCO production did not start. Inspect docker compose logs sco."
        )
    print("Loading SCO data and compiling IRIS classes...", flush=True)
    check(
        "SC",
        [
            'set sc=$system.OBJ.LoadDir("/dryshift/iris","ck",,1)',
            "set sc=##class(Dry.Setup).Install()",
        ],
    )
    check(
        "%SYS",
        [
            'set sc=1 if \'##class(Security.Users).Exists("DryDesk") set sc=##class(Security.Users).Create("DryDesk","%All","'
            + password
            + '","Local DryShift","SC")',
            'set app="/dryshift",p("NameSpace")="SC",p("DispatchClass")="Dry.Api",p("AutheEnabled")=32,p("Enabled")=1,p("IsNameSpaceDefault")=0,sc=1',
            "if '##class(Security.Applications).Exists(app) set sc=##class(Security.Applications).Create(app,.p)",
        ],
    )
    subprocess.run(
        COMPOSE + ["run", "--rm", "--no-deps", "desk", "bootstrap"], check=True
    )
    subprocess.run(
        COMPOSE + ["up", "-d", "--no-deps", "--force-recreate", "desk"], check=True
    )
    for _ in range(20):
        try:
            with urllib.request.urlopen(URL + "/api/board", timeout=10):
                print("DryShift ready at", URL)
                break
        except OSError:
            time.sleep(1)
    else:
        raise RuntimeError("Check docker compose logs desk")
