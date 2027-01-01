#!/usr/bin/env python3
"""AdvAttend v2.0.2 - build-all (THE ADVPRINT PATTERN, simplified)

Flow (each step prints one line):
  1/8  sync hub copies        tool/unix/hub == tool/windows/hub (bytes)
  2/8  embed the console      scripts/embed_console.py -> both hubs
  3/8  syntax gate            byte-compile every .py
  4/8  live smoke test        start hub -> scripts/smoke_test.py -> stop
  5/8  stage + package        portable.zip + dev.zip
  6/8  Setup EXE              NSIS (AdvPrint way) if makensis exists,
                              else the shipped 7-Zip SFX module - both
                              produce AdvAttend-Setup-<V>.exe
  7/8  .deb (Linux/Unix)      dpkg-deb
  8/8  SHA256 checksums

On Linux run with --skip-smoke if you know the hub is already running.
"""
import base64
import compileall
import hashlib
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
import re
import tarfile
import zipfile

APP = "AdvAttend"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIST = os.path.join(ROOT, "dist")
IS_WIN = (os.name == "nt")
VERSION = open(os.path.join(ROOT, "VERSION.txt")).read().strip().split()[-1]
HUB_WIN = os.path.join(ROOT, "tool", "windows", "hub")
HUB_UNIX = os.path.join(ROOT, "tool", "unix", "hub")
PORT = 9236


def sync_nsis_version():
    """Keep installer/setup.nsi !define VER in sync with VERSION.txt."""
    p = os.path.join(ROOT, "installer", "setup.nsi")
    if not os.path.isfile(p):
        return
    for attempt in range(5):
        try:
            s = open(p, encoding="utf-8", newline="").read()
            n = re.sub(r'!define VER "[^"]*"', '!define VER "%s"' % VERSION, s)
            if n != s:
                open(p, "w", encoding="utf-8", newline="").write(n)
                print("[OK] setup.nsi VER synced to %s" % VERSION)
            return
        except OSError as e:
            if _locked(e) and attempt < 4:
                print("[i] setup.nsi is locked (open editor?) - retry"
                      " %d/5 in 2 s ..." % (attempt + 1))
                time.sleep(2)
                continue
            raise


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


# ---------------------------------------------------------- copy
# v2.3.0 build-fix (2026-12-30 build log): Windows antivirus (Defender)
# holds freshly extracted .bat/.ps1 files for a moment while scanning
# them, and an open editor does the same - a plain copy then dies with
# "[Errno 13] Permission denied" and the whole build fails at step 5/8.
# Every file copy in this build now RETRIES with a growing wait and
# names the file it is waiting for, and a pre-flight check warns about
# locked files before the build even starts.
def _locked(e):
    """Errno 13 permission denied / Errno 32 sharing violation."""
    return isinstance(e, OSError) and e.errno in (13, 32)


_COPY_WAITS = (1.0, 2.0, 3.0, 5.0)     # ~11 s total patience per file


def _copy_with_retry(src, dst):
    for attempt in range(len(_COPY_WAITS) + 1):
        try:
            shutil.copy2(src, dst)
            if attempt:
                print("[OK] %s copied after %d retry(ies)"
                      % (os.path.relpath(src, ROOT), attempt))
            return
        except OSError as e:
            if not _locked(e) or attempt == len(_COPY_WAITS):
                if _locked(e):
                    print("")
                    print("[X] %s is STILL locked after %d tries"
                          " (~%.0f s)." % (src, len(_COPY_WAITS) + 1,
                                           sum(_COPY_WAITS)))
                    print("    Close any editor holding that file, or"
                          " add the project folder to your antivirus")
                    print("    exclusion list (Windows Security >"
                          " Virus & threat protection > Manage settings")
                    print("    > Exclusions), then run the build again.")
                raise
            print("[i] %s is locked (antivirus scan or open editor?)"
                  " - retry %d/%d in %.0f s ..."
                  % (os.path.relpath(src, ROOT), attempt + 1,
                     len(_COPY_WAITS), _COPY_WAITS[attempt]))
            time.sleep(_COPY_WAITS[attempt])


def preflight_locks():
    """Warn (never fail) when a file this build must read is locked
    right now - names it BEFORE minutes of build work are spent."""
    locked = []
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = [d for d in dirnames
                      if d not in ("dist", "__pycache__", ".git")]
        for f in filenames:
            p = os.path.join(dirpath, f)
            try:
                with open(p, "rb"):
                    pass
            except OSError as e:
                if _locked(e):
                    locked.append(os.path.relpath(p, ROOT))
    if locked:
        print("[!] WARNING: %d file(s) are locked right now:"
              % len(locked))
        for f in locked[:8]:
            print("      " + f)
        if len(locked) > 8:
            print("      ... and %d more" % (len(locked) - 8))
        print("    Copies retry locked files automatically (~11 s each),"
              " but an antivirus exclusion for the project folder")
        print("    (or closing the editor holding them) makes the build"
              " instant. Continuing ...")


# ---------------------------------------------------------- 1. sync
def sync_hubs():
    win = open(os.path.join(HUB_WIN, "advattend.py"), "rb").read()
    os.makedirs(HUB_UNIX, exist_ok=True)
    open(os.path.join(HUB_UNIX, "advattend.py"), "wb").write(win)
    # console.html + modules ride along identically
    for f in ("console.html", "gui_app.py", "tray_windows.py",
              "service_main.py", "tool.py", "advattend.ico"):
        srcf = os.path.join(HUB_WIN, f)
        if os.path.isfile(srcf):
            _copy_with_retry(srcf, os.path.join(HUB_UNIX, f))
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
        subprocess.run(["taskkill", "/F", "/IM", "AdvAttend.exe"],
                       capture_output=True)
    else:
        subprocess.run(["pkill", "-f", "advattend.py serve"],
                       capture_output=True)
        time.sleep(1)
    data = tempfile.mkdtemp(prefix="advatt-smoke-")
    # FULLY isolated: data dir + home (a stale ~/.advattend would
    # break the bootstrap-token roundtrip, and autostart would write
    # into the real home)
    env = dict(os.environ, ADVATT_DATA=data, HOME=data,
               USERPROFILE=data, APPDATA=data)
    # v2.2.5 build-fix: RANDOM FREE PORT. The installed hub may already
    # own 9236 - our boot-guarded temp hub would then exit quietly and
    # the smoke would silently test the REAL hub (wrong data + wrong
    # bootstrap token + a UNIQUE(sn)/persons crash on the second build).
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    env["ADVATT_BASE"] = "http://127.0.0.1:%d" % port
    errf = tempfile.TemporaryFile()
    hub = subprocess.Popen(
        [sys.executable, os.path.join(HUB_WIN, "advattend.py"), "serve",
         str(port)],
        cwd=HUB_WIN, env=env,
        stdout=subprocess.DEVNULL, stderr=errf)
    up, info = False, {}
    for _ in range(40):
        if hub.poll() is not None:      # died early - diagnose below
            break
        time.sleep(0.5)
        try:
            with urllib.request.urlopen(
                    "http://127.0.0.1:%d/health" % port, timeout=2) as r:
                info = json.loads(r.read().decode() or "{}")
                up = "version" in info
                break
        except Exception:
            continue
    if not up:
        errf.seek(0)
        tail = (errf.read().decode("utf-8", "replace") or "")[-500:]
        errf.close()
        try:
            hub.terminate()
        except Exception:
            pass
        wipe(data)
        if "already in use" in tail:
            fail("port %d is owned by another AdvAttend hub - stop it "
                 "first (tray icon -> Exit, or: python tool/tool.py stop)"
                 % port)
        fail("smoke hub did not start on port %d: %s"
             % (port, tail.strip()[-400:]))
    # identity check: /health must report THIS process (pid) and THIS
    # temp data dir - never a leftover or installed hub that happens
    # to answer on the port
    if info.get("pid") != hub.pid or os.path.normpath(
            str(info.get("data_dir") or "")) != os.path.normpath(data):
        try:
            hub.terminate()
        except Exception:
            pass
        errf.close()
        wipe(data)
        fail("port %d answers with a DIFFERENT hub (pid %s, data %s) - "
             "another AdvAttend instance is running. Stop it and rebuild."
             % (port, info.get("pid"), info.get("data_dir")))
    try:
        r = subprocess.run([sys.executable,
                            os.path.join(ROOT, "scripts", "smoke_test.py")],
                           capture_output=True, text=True, timeout=300,
                           env=env)
        sys.stdout.write(r.stdout[-1500:] if len(r.stdout) > 1500 else r.stdout)
        if r.returncode != 0:
            tail = (r.stderr or "")[-600:]
            fail("smoke test crashed (rc=%d): %s" % (r.returncode, tail))
        if "FAIL" in r.stdout and "0 failed" not in r.stdout:
            fail("smoke test failed")
    finally:
        hub.terminate()
        try:
            hub.wait(timeout=10)
        except Exception:
            hub.kill()
        errf.close()
        wipe(data)
    print("[OK] live smoke test passed (port %d, isolated data dir)" % port)


# ---------------------------------------------------------- 5. stage
def copy2(src, dst):
    _copy_with_retry(src, dst)


def stage_portable(stage):
    """The portable file set = the SFX payload (identical sets)."""
    wipe(stage)
    os.makedirs(stage)
    shutil.copytree(HUB_WIN, os.path.join(stage, "tool", "windows", "hub"),
                    copy_function=_copy_with_retry)
    shutil.copytree(HUB_UNIX, os.path.join(stage, "tool", "unix", "hub"),
                    copy_function=_copy_with_retry)
    ds = os.path.join(ROOT, "tool", "devicesync.py")
    if os.path.isfile(ds):
        copy2(ds, os.path.join(stage, "tool", "devicesync.py"))
    shutil.copytree(os.path.join(ROOT, "install"),
                    os.path.join(stage, "install"),
                    copy_function=_copy_with_retry)
    rt = os.path.join(ROOT, "installer", "runtime")
    if os.path.isdir(rt):
        shutil.copytree(rt, os.path.join(stage, "installer", "runtime"),
                        copy_function=_copy_with_retry)
    else:
        # v2.2.5 build-fix: a pure source tree may not carry the bundled
        # Windows Python - say so and keep building (NSIS still packages
        # it straight from installer/ when present)
        print("[i] installer/runtime not in this tree - SFX payload "
              "skips the bundled Python (NSIS builds from installer/)")
    os.makedirs(os.path.join(stage, "installer", "sfx"))
    sfx_src = os.path.join(ROOT, "installer", "sfx")
    for f in ("7zSD.sfx", "7za.exe", "LICENSE-7zip.txt"):
        p = os.path.join(sfx_src, f)
        if os.path.isfile(p):
            copy2(p, os.path.join(stage, "installer", "sfx", f))
    os.makedirs(os.path.join(stage, "docs"))
    for f in ("BUILD-WINDOWS.md", "API.md", "CONNECT-SOFTWARE.md", "ADVANCED-SCHOOL-GUIDE.md", "ADVANCED-SCHOOL-INTEGRATION.md", "user-guide.html"):
        p = os.path.join(ROOT, "docs", f)
        if os.path.isfile(p):
            copy2(p, os.path.join(stage, "docs", f))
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
            z.write(os.path.join(src_tree, rel), "AdvAttend-" + VERSION + "/" + rel)


def package(stage):
    """v2.1.0: NO zips in dist - build.cmd auto-produces exactly two
    executables: the Windows Setup EXE and the Linux .deb."""
    rels = []
    for dirpath, dirnames, filenames in os.walk(stage):
        dirnames[:] = [d for d in dirnames if d != "__pycache__"]
        for f in filenames:
            rels.append(os.path.relpath(os.path.join(dirpath, f), stage)
                        .replace(os.sep, "/"))
    rels.sort()
    print("[OK] staged %d files (Setup EXE payload = .deb payload)" % len(rels))
    return rels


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
AR_MAGIC = b"!<arch>\n"


def _ar_member(name, data):
    hdr = "{:<16}{:<12}{:<6}{:<6}{:<8}{:<10}".format(
        name, "0", "0", "0", "100644", str(len(data)))
    hdr += "`\n"
    assert len(hdr) == 60
    out = hdr.encode("ascii") + data
    if len(out) % 2:
        out += b"\n"
    return out


def _gz_bytes(mode_tree):
    """mode_tree: list of (tar_path, mode, kind, src_bytes|src_path)."""
    import io
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tf:
        for path, mode, kind, src in mode_tree:
            ti = tarfile.TarInfo(path)
            ti.mode = mode
            ti.uid = ti.gid = 0
            ti.uname = ti.gname = "root"
            ti.mtime = 0
            if kind == "dir":
                ti.type = tarfile.DIRTYPE
                ti.size = 0
                tf.addfile(ti)
            else:
                if kind == "file":
                    data = open(src, "rb").read()
                else:
                    data = src if isinstance(src, bytes) else src.encode("utf-8")
                ti.size = len(data)
                tf.addfile(ti, io.BytesIO(data))
    return buf.getvalue()


def build_deb():
    """Pure-Python .deb (ar + tar.gz) - no dpkg-deb needed, so
    build.cmd works on Windows, macOS and Linux alike."""
    stage = os.path.join(DIST, "_deb-stage")
    wipe(stage)
    os.makedirs(stage)
    files = []          # (tar_path, fs_path)
    text = {}           # tar_path -> bytes (generated files)

    def add_tree(base_fs, base_tar):
        for dirpath, dirnames, filenames in os.walk(base_fs):
            dirnames[:] = [d for d in dirnames if d != "__pycache__"]
            for f in filenames:
                full = os.path.join(dirpath, f)
                rel = os.path.relpath(full, base_fs).replace(os.sep, "/")
                files.append((base_tar + "/" + rel if base_tar else rel, full))
            # parent dirs are derived from file paths below

    add_tree(HUB_UNIX, "opt/advattend/tool/unix/hub")
    ds = os.path.join(ROOT, "tool", "devicesync.py")
    if os.path.isfile(ds):
        files.append(("opt/advattend/tool/devicesync.py", ds))
    add_tree(os.path.join(ROOT, "install"), "opt/advattend/install")
    for f in ("BUILD-WINDOWS.md", "API.md", "CONNECT-SOFTWARE.md", "ADVANCED-SCHOOL-GUIDE.md", "ADVANCED-SCHOOL-INTEGRATION.md", "user-guide.html"):
        p = os.path.join(ROOT, "docs", f)
        if os.path.isfile(p):
            files.append(("opt/advattend/docs/" + f, p))
    for f in ("run_hub.sh", "VERSION.txt", "README.md", "START-HERE.txt",
              "LICENSE", "CHANGELOG.md"):
        files.append(("opt/advattend/" + f, os.path.join(ROOT, f)))
    text["usr/bin/advattend"] = (
        "#!/bin/sh\n"
        "# %s v%s - command launcher\n" % (APP, VERSION)
        + 'case "$1" in\n'
        '  setup)     sh /opt/advattend/install/install-unix.sh ;;\n'
        '  uninstall) sh /opt/advattend/install/install-unix.sh --uninstall ;;\n'
        '  *) exec python3 /opt/advattend/tool/unix/hub/advattend.py "$@" ;;\n'
        'esac\n')
    text["DEBIAN/control"] = (
        "Package: advattend\nVersion: %s\nArchitecture: all\n"
        "Section: utils\nPriority: optional\n"
        "Maintainer: Bit Dream IT <advattend@localhost>\n"
        "Depends: python3 (>= 3.9)\n"
        "Description: AdvAttend - biometric attendance hub\n"
        " Portable attendance hub (human + AI bot check-in devices)\n"
        " with an embedded web console, SQLite storage and auto-start\n"
        " support. After install run:  advattend setup\n" % VERSION)
    text["DEBIAN/postinst"] = (
        "#!/bin/sh\n"
        "echo 'AdvAttend installed. One-click setup:'\n"
        "echo '  advattend setup'\n"
        "echo 'Console: http://127.0.0.1:9236/ui (admin / admin123)'\n")

    dirs = {"opt", "opt/advattend", "usr"}
    for tp, _ in files:
        parts = tp.split("/")
        for i in range(1, len(parts)):
            dirs.add("/".join(parts[:i]))
    dirs |= {"opt/advattend/tool", "opt/advattend/docs", "opt/advattend/install"}
    dirs.discard("")

    data_tree = [(d, 0o755, "dir", None) for d in sorted(dirs)]
    for tp, fs in files:
        mode = 0o755 if tp.endswith(".sh") else 0o644
        data_tree.append((tp, mode, "file", fs))
    for tp, content in text.items():
        mode = 0o755 if tp in ("usr/bin/advattend", "DEBIAN/postinst") \
            else 0o644
        data_tree.append((tp, mode, "bytes", content))

    control_tree = [("control", 0o644, "bytes", text["DEBIAN/control"]),
                    ("postinst", 0o755, "bytes", text["DEBIAN/postinst"])]

    out = os.path.join(DIST, "%s-v%s.deb" % (APP, VERSION))
    with open(out, "wb") as fo:
        fo.write(AR_MAGIC)
        fo.write(_ar_member("debian-binary", b"2.0\n"))
        fo.write(_ar_member("control.tar.gz", _gz_bytes(control_tree)))
        fo.write(_ar_member("data.tar.gz", _gz_bytes(data_tree)))
    wipe(stage)
    print("[OK] %s  (%.1f KB) - dpkg -i, then: advattend setup  "
          "(pure-Python deb, no dpkg-deb needed)"
          % (os.path.basename(out), os.path.getsize(out) / 1024))
    return out


# ------------------------------------------------- android (v2.3.16)
def build_android():
    """Stage the Android APK project (tool/android + the current hub)
    into dist/android/, and - when buildozer is installed - build the
    real APK into dist/. The Android app IS the same stdlib hub."""
    import shutil
    src = os.path.join(ROOT, "tool", "android")
    if not os.path.isdir(src):
        print("[skip] tool/android missing")
        return None
    stage = os.path.join(DIST, "android")
    if os.path.isdir(stage):
        shutil.rmtree(stage)
    shutil.copytree(src, stage, ignore=shutil.ignore_patterns("__pycache__"))
    # the CURRENT hub + console (byte-identical to the shipped builds)
    shutil.copy2(os.path.join(ROOT, "tool", "unix", "hub", "advattend.py"),
                 os.path.join(stage, "advattend.py"))
    shutil.copy2(os.path.join(ROOT, "tool", "unix", "hub", "console.html"),
                 os.path.join(stage, "console.html"))
    # version pin in buildozer.spec
    spec = os.path.join(stage, "buildozer.spec")
    if os.path.isfile(spec):
        txt = open(spec, encoding="utf-8").read()
        import re as _re
        txt = _re.sub(r"(?m)^version\s*=.*$", "version = %s" % VERSION, txt)
        open(spec, "w", encoding="utf-8").write(txt)
    print("[OK] android project staged -> dist/android/ "
          "(hub + console + main.py + buildozer.spec)")

    # build the APK when buildozer is available (Linux/macOS build host)
    import subprocess as _sp
    from shutil import which as _which
    if _which("buildozer"):
        try:
            r = _sp.run(["buildozer", "android", "debug"], cwd=stage,
                        capture_output=True, text=True, timeout=3600)
            binp = os.path.join(stage, "bin")
            if r.returncode == 0 and os.path.isdir(binp):
                apks = [f for f in os.listdir(binp) if f.endswith(".apk")]
                if apks:
                    apk = os.path.join(DIST, "AdvAttend-v%s.apk" % VERSION)
                    shutil.copy2(os.path.join(binp, sorted(apks)[-1]), apk)
                    print("[OK] AdvAttend-v%s.apk (%.1f KB) - adb install "
                          "it on any Android 7+ phone"
                          % (VERSION, os.path.getsize(apk) / 1024))
                    return apk
            print("[warn] buildozer ran but produced no APK "
                  "(see dist/android/): %s" % r.stdout[-300:])
        except Exception as e:
            print("[warn] buildozer failed (%s) - the staged project in "
                  "dist/android/ is still complete; run 'buildozer "
                  "android debug' there on a Linux/macOS host" % e)
    else:
        print("[info] buildozer not installed here - the complete APK "
              "project is in dist/android/; to build the APK on any "
              "Linux/WSL/macOS host:  cd dist/android && buildozer "
              "android debug")
    return None


# ---------------------------------------------------------- main
def main():
    skip_smoke = "--skip-smoke" in sys.argv
    print("%s v%s - build-all (AdvPrint pattern)" % (APP, VERSION))
    print("  root: " + ROOT)
    os.makedirs(DIST, exist_ok=True)
    preflight_locks()

    step("1/8  sync hub copies")
    sync_hubs()

    step("2/8  embed the console (AdvPrint mega-string)")
    embed_console()

    step("3/8  syntax gate (byte-compile)")
    compile_gate()

    step("4/8  live smoke test")
    smoke(skip_smoke)

    step("5/8  stage payload (Setup EXE + .deb file set)")
    stage = os.path.join(DIST, "_stage")
    stage_portable(stage)
    package(stage)

    step("6/8  Setup EXE (NSIS first, 7-Zip SFX fallback)")
    sync_nsis_version()
    setup_exe = build_exe(stage)
    wipe(stage)

    step("7/8  .deb (Linux/Unix package)")
    deb = build_deb()

    step("8/8  SHA256 checksums")
    arts = ([setup_exe] if setup_exe else []) + ([deb] if deb else [])
    sums = os.path.join(DIST, "SHA256SUMS-%s.txt" % VERSION)
    with open(sums, "w", newline="\n") as fh:
        for f in arts:
            fh.write("%s  %s\n" % (sha256(f), os.path.basename(f)))
    print("[OK] " + os.path.basename(sums))

    # 9. ANDROID (v2.3.16): stage the APK project with the CURRENT hub;
    #    build the APK too when buildozer is installed
    apk = build_android()
    if apk:
        arts.append(apk)
        with open(sums, "a", newline="\n") as fh:
            fh.write("%s  %s\n" % (sha256(apk), os.path.basename(apk)))

    print("\n" + "=" * 60)
    print("  BUILD OK - artifacts in dist/:")
    for f in arts + [sums]:
        print("    %-44s %10.1f KB"
              % (os.path.basename(f), os.path.getsize(f) / 1024))
    print("=" * 60)


if __name__ == "__main__":
    main()
