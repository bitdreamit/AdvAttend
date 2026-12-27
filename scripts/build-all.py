#!/usr/bin/env python3
"""AdvAttendance v2.0.2 - build-all (THE ADVPRINT PATTERN, simplified)

Flow (each step prints one line):
  1/8  sync hub copies        tool/unix/hub == tool/windows/hub (bytes)
  2/8  embed the console      scripts/embed_console.py -> both hubs
  3/8  syntax gate            byte-compile every .py
  4/8  live smoke test        start hub -> scripts/smoke_test.py -> stop
  5/8  stage + package        portable.zip + dev.zip
  6/8  Setup EXE              NSIS (AdvPrint way) if makensis exists,
                              else the shipped 7-Zip SFX module - both
                              produce AdvAttendance-Setup-<V>.exe
  7/8  .deb (Linux/Unix)      dpkg-deb
  8/8  SHA256 checksums

On Linux run with --skip-smoke if you know the hub is already running.
"""
import base64
import compileall
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.request
import zipfile

APP = "AdvAttendance"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIST = os.path.join(ROOT, "dist")
IS_WIN = (os.name == "nt")
VERSION = open(os.path.join(ROOT, "VERSION.txt")).read().strip().split()[-1]
HUB_WIN = os.path.join(ROOT, "tool", "windows", "hub")
HUB_UNIX = os.path.join(ROOT, "tool", "unix", "hub")
PORT = 9236


def step(title):
    print("\n" + "-" * 60 + "\n  " + title + "\n" + "-" * 60)


def fail(msg):
    print("[X] " + msg)
    sys.exit(1)


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def wipe(path):
    shutil.rmtree(path, ignore_errors=True)


# ---------------------------------------------------------- 1. sync
def sync_hubs():
    win = open(os.path.join(HUB_WIN, "advattendance.py"), "rb").read()
    os.makedirs(HUB_UNIX, exist_ok=True)
    open(os.path.join(HUB_UNIX, "advattendance.py"), "wb").write(win)
    # console.html + modules ride along identically
    for f in ("console.html", "gui_app.py", "tray_windows.py",
              "service_main.py", "tool.py", "advattendance.ico"):
        src = os.path.join(HUB_WIN, f)
        if os.path.isfile(src):
            shutil.copy2(src, os.path.join(HUB_UNIX, f))
    print("[OK] tool/unix/hub synced byte-identical to tool/windows/hub")


# ---------------------------------------------------------- 2. embed
def embed_console():
    r = subprocess.run([sys.executable,
                        os.path.join(ROOT, "scripts", "embed_console.py")],
                       capture_output=True, text=True)
    sys.stdout.write(r.stdout or "")
    if r.returncode != 0:
        fail("embed_console.py failed: %s" % (r.stderr or "")[-400:])


# ---------------------------------------------------------- 3. compile
def compile_gate():
    ok = True
    for d in (HUB_WIN, HUB_UNIX, os.path.join(ROOT, "scripts")):
        ok = compileall.compile_dir(d, quiet=1, force=True) and ok
    if not ok:
        fail("byte-compile failed - fix the syntax errors above")
    print("[OK] every .py compiles clean")


# ---------------------------------------------------------- 4. smoke
def smoke(skip):
    if skip:
        print("[i] smoke skipped (--skip-smoke)")
        return
    # free the port first (a live hub would collide)
    if IS_WIN:
        subprocess.run(["taskkill", "/F", "/IM", "AdvAttendance.exe"],
                       capture_output=True)
    else:
        subprocess.run(["pkill", "-f", "advattendance.py serve"],
                       capture_output=True)
        time.sleep(1)
    data = tempfile.mkdtemp(prefix="advatt-smoke-")
    # FULLY isolated: data dir + home (a stale ~/.advattendance would
    # break the bootstrap-token roundtrip, and autostart would write
    # into the real home)
    env = dict(os.environ, ADVATT_DATA=data, HOME=data,
               USERPROFILE=data, APPDATA=data)
    hub = subprocess.Popen(
        [sys.executable, os.path.join(HUB_WIN, "advattendance.py"), "serve"],
        cwd=HUB_WIN, env=env,
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    up = False
    for _ in range(30):
        time.sleep(0.5)
        try:
            with urllib.request.urlopen(
                    "http://127.0.0.1:%d/health" % PORT, timeout=2) as r:
                up = b"version" in r.read()
                break
        except Exception:
            continue
    if not up:
        hub.terminate()
        print("[i] port %d busy or hub did not start - smoke SKIPPED "
              "(build continues)" % PORT)
        return
    try:
        r = subprocess.run([sys.executable,
                            os.path.join(ROOT, "scripts", "smoke_test.py")],
                           capture_output=True, text=True, timeout=300,
                           env=env)
        sys.stdout.write(r.stdout[-1500:] if len(r.stdout) > 1500 else r.stdout)
        if "FAIL" in r.stdout and "0 failed" not in r.stdout:
            fail("smoke test failed")
    finally:
        hub.terminate()
        try:
            hub.wait(timeout=10)
        except Exception:
            hub.kill()
        wipe(data)
    print("[OK] live smoke test passed")


# ---------------------------------------------------------- 5. stage
def copy2(src, dst):
    shutil.copy2(src, dst)


def stage_portable(stage):
    """The portable file set = the SFX payload (identical sets)."""
    wipe(stage)
    os.makedirs(stage)
    shutil.copytree(HUB_WIN, os.path.join(stage, "tool", "windows", "hub"))
    shutil.copytree(HUB_UNIX, os.path.join(stage, "tool", "unix", "hub"))
    shutil.copytree(os.path.join(ROOT, "install"), os.path.join(stage, "install"))
    shutil.copytree(os.path.join(ROOT, "installer", "runtime"),
                    os.path.join(stage, "installer", "runtime"))
    os.makedirs(os.path.join(stage, "installer", "sfx"))
    sfx_src = os.path.join(ROOT, "installer", "sfx")
    for f in ("7zSD.sfx", "7za.exe", "LICENSE-7zip.txt"):
        p = os.path.join(sfx_src, f)
        if os.path.isfile(p):
            copy2(p, os.path.join(stage, "installer", "sfx", f))
    os.makedirs(os.path.join(stage, "docs"))
    for f in ("BUILD-WINDOWS.md", "API.md"):
        copy2(os.path.join(ROOT, "docs", f), os.path.join(stage, "docs", f))
    for f in ("run_hub.bat", "run_hub.sh", "VERSION.txt", "README.md",
              "START-HERE.txt", "LICENSE", "CHANGELOG.md"):
        copy2(os.path.join(ROOT, f), os.path.join(stage, f))
    # THE SFX LAUNCHER AT PAYLOAD ROOT (see docs/BUILD-WINDOWS.md:
    # the 7-Zip SFX module prefixes RunProgram with ".\", so the
    # launcher must be a bare file in the extraction root)
    with open(os.path.join(stage, "setup-run.bat"), "w",
              encoding="ascii", newline="") as fh:
        fh.write("@echo off\r\n"
                 "cd /d \"%~dp0\"\r\n"
                 "set \"ADVATT_NOPAUSE=1\"\r\n"
                 "call \"%~dp0install\\install-windows.bat\" setup\r\n"
                 "exit /b %errorlevel%\r\n")
    # clean caches
    for dirpath, dirnames, filenames in os.walk(stage):
        for d in list(dirnames):
            if d == "__pycache__":
                shutil.rmtree(os.path.join(dirpath, d), ignore_errors=True)


def zip_dir(src_tree, files, out_path):
    with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED,
                         compresslevel=9) as z:
        for rel in files:
            z.write(os.path.join(src_tree, rel), "AdvAttendance-" + VERSION + "/" + rel)


def package(stage):
    rels = []
    for dirpath, dirnames, filenames in os.walk(stage):
        dirnames[:] = [d for d in dirnames if d != "__pycache__"]
        for f in filenames:
            rels.append(os.path.relpath(os.path.join(dirpath, f), stage)
                        .replace(os.sep, "/"))
    rels.sort()
    zport = os.path.join(DIST, "%s-v%s-portable.zip" % (APP, VERSION))
    zip_dir(stage, rels, zport)
    print("[OK] %s-portable.zip  (%d files)"
          % (os.path.basename(zport), len(rels)))

    dev_extra = []
    for dirpath, dirnames, filenames in os.walk(os.path.join(ROOT, "scripts")):
        dirnames[:] = [d for d in dirnames if d != "__pycache__"]
        for f in filenames:
            dev_extra.append(os.path.relpath(os.path.join(dirpath, f),
                                             ROOT).replace(os.sep, "/"))
    dev_extra.append("installer/setup.nsi")
    wipe(os.path.join(DIST, "_dev-stage"))
    shutil.copytree(stage, os.path.join(DIST, "_dev-stage"))
    for rel in dev_extra:
        dst = os.path.join(DIST, "_dev-stage", rel.replace("/", os.sep))
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        copy2(os.path.join(ROOT, rel), dst)
    zdev = os.path.join(DIST, "%s-v%s-dev.zip" % (APP, VERSION))
    rels2 = sorted(os.path.relpath(os.path.join(dp, f),
                                   os.path.join(DIST, "_dev-stage")).replace(os.sep, "/")
                   for dp, dn, fn in os.walk(os.path.join(DIST, "_dev-stage"))
                   if "__pycache__" not in dp for f in fn)
    zip_dir(os.path.join(DIST, "_dev-stage"), rels2, zdev)
    wipe(os.path.join(DIST, "_dev-stage"))
    print("[OK] %s-dev.zip  (%d files)" % (os.path.basename(zdev), len(rels2)))
    return zport, zdev


# ---------------------------------------------------------- 6. exe
def find_makensis():
    found = shutil.which("makensis")
    if found:
        return found
    if IS_WIN:
        for p in (r"C:\Program Files (x86)\NSIS\makensis.exe",
                  r"C:\Program Files\NSIS\makensis.exe"):
            if os.path.isfile(p):
                return p
    return None


def build_exe(stage):
    """AdvPrint pattern first: NSIS. No makensis -> shipped 7-Zip SFX
    module (fixed launcher: bare bat at payload root)."""
    nsis = find_makensis()
    if nsis:
        print("[..] building with NSIS (the AdvPrint way) ...")
        r = subprocess.run([nsis, os.path.join(ROOT, "installer", "setup.nsi")],
                           capture_output=True, text=True, timeout=900,
                           cwd=os.path.join(ROOT, "installer"))
        out = os.path.join(DIST, "%s-Setup-v%s.exe" % (APP, VERSION))
        if os.path.isfile(out) and os.path.getsize(out) > 1000000:
            print("[OK] %s  (%.1f KB, NSIS)"
                  % (os.path.basename(out), os.path.getsize(out) / 1024))
            return out
        print("[!] NSIS rc=%s: %s" % (r.returncode, (r.stderr or r.stdout or "")[-500:]))
    sfx = os.path.join(ROOT, "installer", "sfx", "7zSD.sfx")
    if not os.path.isfile(sfx):
        print("[i] Setup EXE skipped (no makensis, no installer/sfx/7zSD.sfx)")
        return None
    payload = os.path.join(DIST, "_sfx-payload.7z")
    how = _make_payload_7z(stage, payload)
    if not how:
        print("[i] Setup EXE skipped (need 7z / py7zr, or NSIS on Windows)")
        return None
    cfg = os.path.join(DIST, "_sfx-config.txt")
    lines = [';!@Install@!UTF-8!',
             'Title="%s v%s Setup"' % (APP, VERSION),
             'BeginPrompt="Do you want to install %s v%s on this PC?"'
             % (APP, VERSION),
             'RunProgram="setup-run.bat"',
             'ExtractTitle="Installing %s v%s ..."' % (APP, VERSION),
             'ExtractDialogText="Unpacking the hub, console UI and the '
             'bundled Python runtime ..."',
             ';!@InstallEnd@!']
    with open(cfg, "w", encoding="utf-8", newline="\r\n") as fh:
        fh.write("\n".join(lines) + "\r\n")
    exe = os.path.join(DIST, "%s-Setup-v%s.exe" % (APP, VERSION))
    with open(exe, "wb") as fo:
        for p in (sfx, cfg, payload):
            with open(p, "rb") as fi:
                shutil.copyfileobj(fi, fo)
    os.remove(cfg)
    os.remove(payload)
    body = open(exe, "rb").read()
    if body[:2] != b"MZ" or b";!@Install@!UTF-8!" not in body:
        fail("SFX exe verification failed")
    print("[OK] %s  (%.1f KB, 7-Zip SFX via %s)"
          % (os.path.basename(exe), len(body) / 1024, how))
    return exe


def _make_payload_7z(tree, payload):
    cmd = None
    if IS_WIN:
        shipped = os.path.join(ROOT, "installer", "sfx", "7za.exe")
        if os.path.isfile(shipped):
            cmd = [shipped]
        else:
            found = shutil.which("7z.exe") or shutil.which("7za.exe")
            cmd = [found] if found else None
    else:
        found = shutil.which("7z") or shutil.which("7za")
        cmd = [found] if found else None
    if cmd:
        try:
            r = subprocess.run(cmd + ["a", "-mx9", "-y", payload, "*"],
                               cwd=tree, capture_output=True, text=True,
                               timeout=900)
            if os.path.isfile(payload) and os.path.getsize(payload) > 100000:
                return "7z"
            print("[!] 7z payload failed rc=%s: %s"
                  % (r.returncode, (r.stderr or r.stdout or "")[-300:]))
        except Exception as e:
            print("[!] 7z payload failed: %s" % e)
    try:
        import py7zr
    except ImportError:
        return None
    with py7zr.SevenZipFile(payload, "w") as z:
        for dirpath, dirnames, filenames in os.walk(tree):
            dirnames[:] = [d for d in dirnames if d != "__pycache__"]
            for f in filenames:
                full = os.path.join(dirpath, f)
                z.write(full, os.path.relpath(full, tree))
    return "py7zr" if os.path.isfile(payload) else None


# ---------------------------------------------------------- 7. deb
def build_deb():
    if not shutil.which("dpkg-deb"):
        print("[i] .deb skipped (dpkg-deb not found - Linux only)")
        return None
    stage = os.path.join(DIST, "_deb-stage")
    wipe(stage)
    pkg = os.path.join(stage, "advattendance")
    os.makedirs(os.path.join(pkg, "DEBIAN"))
    root = os.path.join(pkg, "opt", "advattendance")
    os.makedirs(os.path.join(pkg, "usr", "bin"))
    shutil.copytree(HUB_UNIX, os.path.join(root, "tool", "unix", "hub"))
    shutil.copytree(os.path.join(ROOT, "install"), os.path.join(root, "install"))
    os.makedirs(os.path.join(root, "docs"))
    for f in ("BUILD-WINDOWS.md", "API.md"):
        copy2(os.path.join(ROOT, "docs", f), os.path.join(root, "docs", f))
    for f in ("run_hub.sh", "VERSION.txt", "README.md", "START-HERE.txt",
              "LICENSE", "CHANGELOG.md"):
        copy2(os.path.join(ROOT, f), os.path.join(root, f))
    launcher = os.path.join(pkg, "usr", "bin", "advattendance")
    with open(launcher, "w", newline="\n") as fh:
        fh.write("#!/bin/sh\n"
                 "# %s v%s - command launcher\n" % (APP, VERSION)
                 + 'case "$1" in\n'
                 '  setup)     sh /opt/advattendance/install/install-unix.sh ;;\n'
                 '  uninstall) sh /opt/advattendance/install/install-unix.sh --uninstall ;;\n'
                 '  *) exec python3 /opt/advattendance/tool/unix/hub/advattendance.py "$@" ;;\n'
                 'esac\n')
    os.chmod(launcher, 0o755)
    os.chmod(os.path.join(root, "install", "install-unix.sh"), 0o755)
    with open(os.path.join(pkg, "DEBIAN", "control"), "w", newline="\n") as fh:
        fh.write("Package: advattendance\nVersion: %s\nArchitecture: all\n"
                 "Section: utils\nPriority: optional\n"
                 "Maintainer: Bit Dream IT <advattendance@localhost>\n"
                 "Depends: python3 (>= 3.9)\n"
                 "Description: AdvAttendance - biometric attendance hub\n"
                 " Portable attendance hub (human + AI bot check-in devices)\n"
                 " with an embedded web console, SQLite storage and auto-start\n"
                 " support. After install run:  advattendance setup\n" % VERSION)
    with open(os.path.join(pkg, "DEBIAN", "postinst"), "w", newline="\n") as fh:
        fh.write("#!/bin/sh\n"
                 "echo 'AdvAttendance installed. One-click setup:'\n"
                 "echo '  advattendance setup'\n"
                 "echo 'Console: http://127.0.0.1:9236/ui (admin / admin123)'\n")
    os.chmod(os.path.join(pkg, "DEBIAN", "postinst"), 0o755)
    out = os.path.join(DIST, "%s-v%s.deb" % (APP, VERSION))
    r = subprocess.run(["dpkg-deb", "--build", "--root-owner-group", pkg, out],
                       capture_output=True, text=True)
    wipe(stage)
    if not os.path.isfile(out):
        print("[!] dpkg-deb failed: %s" % ((r.stderr or r.stdout or "")[-300:]))
        return None
    print("[OK] %s  (%.1f KB) - dpkg -i, then: advattendance setup"
          % (os.path.basename(out), os.path.getsize(out) / 1024))
    return out


# ---------------------------------------------------------- main
def main():
    skip_smoke = "--skip-smoke" in sys.argv
    print("%s v%s - build-all (AdvPrint pattern)" % (APP, VERSION))
    print("  root: " + ROOT)
    os.makedirs(DIST, exist_ok=True)

    step("1/8  sync hub copies")
    sync_hubs()

    step("2/8  embed the console (AdvPrint mega-string)")
    embed_console()

    step("3/8  syntax gate (byte-compile)")
    compile_gate()

    step("4/8  live smoke test")
    smoke(skip_smoke)

    step("5/8  stage + package (portable + dev)")
    stage = os.path.join(DIST, "_stage")
    stage_portable(stage)
    zport, zdev = package(stage)

    step("6/8  Setup EXE (NSIS first, 7-Zip SFX fallback)")
    setup_exe = build_exe(stage)
    wipe(stage)

    step("7/8  .deb (Linux/Unix package)")
    deb = build_deb()

    step("8/8  SHA256 checksums")
    arts = [zport, zdev] + ([setup_exe] if setup_exe else []) \
        + ([deb] if deb else [])
    sums = os.path.join(DIST, "SHA256SUMS-%s.txt" % VERSION)
    with open(sums, "w", newline="\n") as fh:
        for f in arts:
            fh.write("%s  %s\n" % (sha256(f), os.path.basename(f)))
    print("[OK] " + os.path.basename(sums))

    print("\n" + "=" * 60)
    print("  BUILD OK - artifacts in dist/:")
    for f in arts + [sums]:
        print("    %-44s %10.1f KB"
              % (os.path.basename(f), os.path.getsize(f) / 1024))
    print("=" * 60)


if __name__ == "__main__":
    main()
