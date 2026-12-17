"""Bootstrap the isolated DryShift Community Edition instance with Docker Compose."""

import hashlib
import io
import os
from pathlib import Path
import secrets
import subprocess
import time
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parent
os.chdir(ROOT)
COMPOSE = ["docker", "compose"]
URL = "http://127.0.0.1:" + os.getenv("DRYSHIFT_PORT", "8094")
SNAPSHOT = "90f15b90705043aab2cd79092db925acc3604a62"
REPO = "isc-chlangle/sc-developer-contest-setup"
IPM = "https://pm.community.intersystems.com/packages/zpm/0.10.11/installer"
IPM_HASH = "dd992e92e0958c5cbcb304d7cb73abece561a1b35e76bf1e83746e5fdc070908"


def fetch_data():
    target = ROOT / "data/crunchco.zip"
    checksums = [
        line.split() for line in (ROOT / "data/source.sha256").read_text().splitlines()
    ]
    if target.exists():
        try:
            with zipfile.ZipFile(target) as existing:
                if all(
                    hashlib.sha256(existing.read(name)).hexdigest() == digest
                    for digest, name in checksums
                ):
                    return
        except (KeyError, zipfile.BadZipFile):
            pass
    try:
        with urllib.request.urlopen(
            f"https://codeload.github.com/{REPO}/zip/{SNAPSHOT}", timeout=90
        ) as response:
            archive = zipfile.ZipFile(io.BytesIO(response.read()))

        def read(path):
            return archive.read(f"sc-developer-contest-setup-{SNAPSHOT}/{path}")

    except OSError as error:
        # Some networks block codeload.github.com. Fall back to the same pinned
        # commit file by file; the SHA-256 check below still applies.
        print(f"Archive download failed ({error}); fetching files one by one")

        def read(path):
            url = f"https://raw.githubusercontent.com/{REPO}/{SNAPSHOT}/{path}"
            with urllib.request.urlopen(url, timeout=90) as response:
                return response.read()

    temporary = target.with_suffix(".part")
    with zipfile.ZipFile(temporary, "w", zipfile.ZIP_DEFLATED) as dest:
        for digest, name in checksums:
            path = name if name == "LICENSE" else "dataset/" + name
            content = read(path)
            if hashlib.sha256(content).hexdigest() != digest:
                raise RuntimeError(f"Unexpected contest snapshot contents in {name}")
            dest.writestr(name, content)
    temporary.replace(target)


def session(namespace, commands):
    result = subprocess.run(
        COMPOSE + ["exec", "-T", "sco", "iris", "session", "IRIS", "-U", namespace],
        input=commands + "\nhalt\n",
        text=True,
        capture_output=True,
        timeout=300,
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


def install_module():
    probe = 'if ##class(%Dictionary.CompiledClass).%ExistsId("%IPM.Main") write "IPM READY",!'
    if "IPM READY" not in session("%SYS", probe):
        cache = ROOT / "data/source"
        cache.mkdir(exist_ok=True)
        installer = cache / "ipm.xml"
        if (
            not installer.exists()
            or hashlib.sha256(installer.read_bytes()).hexdigest() != IPM_HASH
        ):
            with urllib.request.urlopen(IPM, timeout=90) as response:
                payload = response.read()
            if hashlib.sha256(payload).hexdigest() != IPM_HASH:
                raise RuntimeError("IPM installer checksum mismatch")
            installer.write_bytes(payload)
        check("%SYS", ['set sc=$system.OBJ.Load("/dryshift/data/source/ipm.xml","ck")'])
    session("%SYS", 'zpm "enable -map -globally"')
    # Older containers mount iris and data only. Stage the current manifest
    # alongside the live sources without replacing the container's database.
    subprocess.run(
        COMPOSE
        + [
            "exec",
            "-T",
            "sco",
            "sh",
            "-ec",
            "mkdir -p /tmp/dryshift-ipm && "
            "ln -sfn /dryshift/iris /tmp/dryshift-ipm/iris && "
            "cat > /tmp/dryshift-ipm/module.xml",
        ],
        input=(ROOT / "module.xml").read_bytes(),
        check=True,
    )
    output = session("SC", 'zpm "load /tmp/dryshift-ipm"\nzpm "list"')
    print(output, flush=True)
    if (
        "[SC|dryshift]" not in output
        or "Activate SUCCESS" not in output
        or "ERROR" in output
    ):
        raise RuntimeError("IPM module install failed")


if __name__ == "__main__":
    fetch_data()
    config = ROOT / ".env"
    if not config.exists() or not config.stat().st_size:
        config.touch(mode=0o600, exist_ok=True)
        config.chmod(0o600)
        config.write_text("DRY_KEY=Ds7!" + secrets.token_hex(20) + "\n")
    password = config.read_text().strip().split("=", 1)[1]
    if not password.startswith("Ds7!") or not password[4:].isalnum():
        raise ValueError("Unexpected DryShift configuration")
    subprocess.run(COMPOSE + ["up", "-d", "--no-recreate", "sco"], check=True)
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
    install_module()
    check("SC", ["set sc=##class(Dry.Setup).Install()"])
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
    check("SC", ["set sc=##class(Dry.Briefing).Install()"])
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
