#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# ============================================================
#  AdvAttendance v1.0.0 - build EVERYTHING from this repo, on ANY OS.
#  Windows / Linux / macOS - needs ONLY Python 3.9+ (no pip, no NSIS)
#
#     python scripts/build-all.py          (or:  build.cmd  on Windows)
#
# Produces in dist/:
#   AdvAttendance-v<V>-portable.zip       portable tree (hub + console +
#                                         run_hub scripts + docs)
#   AdvAttendance-v<V>-source.zip         clean source snapshot
#   SHA256SUMS-<V>.txt                    checksums of everything
#
# The build is deliberately BORING and therefore RELIABLE:
#   1. verifies the COMPLETE file list first (fails loudly, names files)
#   2. compiles every .py (byte-compile = syntax gate)
#   3. sanity-parses console.html (THE ONE UI must exist and be complete)
#   4. smoke-imports the hub module and runs the doctor checks that do
#      not need a live port
#   5. stages + zips with retries; wipes dist/ with a lock-aware wipe
#      (old builds died on Windows when a handle was held briefly)
# ============================================================
import gc
import hashlib
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import time
import zipfile
import py_compile  # noqa: F401  (imported to guarantee presence)
import compileall

VERSION = "2.0.0"
APP = "AdvAttendance"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIST = os.path.join(ROOT, "dist")

REQUIRED = [
    "tool/advattendance.py",
    "tool/console.html",
    "tool/gui_app.py",
    "tool/tool.py",
    "tool/tray_windows.py",
    "tool/service_main.py",
    "tool/advattendance.ico",
    "install/install-windows.bat",
    "install/UNINSTALL-WINDOWS.bat",
    "install/START-ADVATTENDANCE.vbs",
    "install/START-CONSOLE.vbs",
    "install/hub-stop.ps1",
    "run_hub.bat",
    "run_hub.sh",
    "build.cmd",
    "scripts/build-all.py",
    "scripts/smoke_test.py",
    "scripts/embed_shots.py",
    "VERSION.txt",
    "README.md",
    "START-HERE.txt",
    "LICENSE",
    "CHANGELOG.md",
    "docs/BUILD-WINDOWS.md",
    "docs/API.md",
]


def _force_del(fn, p, exc):
    """rmtree onerror handler: clear the read-only bit, retry once."""
    try:
        os.chmod(p, stat.S_IWRITE | stat.S_IREAD)
        fn(p)
    except Exception:
        raise


def rmtree_soft(path):
    """Best-effort delete of a SCRATCH dir. Never fatal: a leftover in
    the system temp folder is harmless (Windows purges %TEMP% on its own),
    so a locked file here must never fail the build."""
    if not os.path.exists(path):
        return True
    for attempt in range(5):
        try:
            if os.path.isfile(path) or os.path.islink(path):
                os.remove(path)
            else:
                shutil.rmtree(path, onerror=_force_del)
            return True
        except Exception:
            time.sleep(0.4 * (attempt + 1))
    if os.path.exists(path):
        print("[W] scratch dir could not be fully removed (harmless): %s"
              % path)
    return not os.path.exists(path)


def wipe(path):
    """Delete a tree even when a scanner/indexer briefly holds a handle."""
    if not os.path.exists(path):
        return
    for attempt in range(6):
        try:
            if os.path.isfile(path) or os.path.islink(path):
                os.remove(path)
            else:
                shutil.rmtree(path, onerror=_force_del)
            return
        except Exception:
            time.sleep(0.4 * (attempt + 1))
    # last resort on Windows: clear read-only attrs tree-wide, then rmdir
    if os.name == "nt" and os.path.isdir(path):
        try:
            subprocess.run(["attrib", "-R", os.path.join(path, "*"),
                            "/S", "/D"], capture_output=True)
        except Exception:
            pass
        try:
            subprocess.run(["cmd", "/c", "rmdir", "/s", "/q", path],
                           capture_output=True)
        except Exception:
            pass
        if not os.path.exists(path):
            return
    if os.path.exists(path):
        print("[X] could not delete %s - close any window using it "
              "(Explorer, terminal, 7-Zip preview) and re-run." % path)
        sys.exit(1)


def fail(msg):
    print("")
    print("[X] BUILD FAILED: " + msg)
    sys.exit(1)


def step(title):
    print("")
    print("-" * 60)
    print("  " + title)
    print("-" * 60)


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


IS_WIN = sys.platform == "win32"


def win_unblock_tree():
    """Remove Mark-of-the-Web (Zone.Identifier ADS) from every file.
    Zips downloaded with a browser carry MotW; Windows Defender /
    SmartScreen then BLOCKS reading the .vbs files during staging
    ("[Errno 13] Permission denied on START-*.vbs"). Unblock-File is
    the same thing install-windows.bat does - the build now self-heals.
    Best-effort: never fatal."""
    if not IS_WIN:
        return
    try:
        subprocess.run(
            ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass",
             "-Command",
             "Get-ChildItem -LiteralPath '%s' -Recurse -File "
             "| Unblock-File" % ROOT.replace("'", "''")],
            capture_output=True, timeout=120)
        print("[OK] Mark-of-the-Web removed from the source tree "
              "(no more .vbs Permission denied)")
    except Exception as e:
        print("[!] self-unblock skipped (%s) - if staging still fails "
              "with Permission denied, copy this folder to a local "
              "disk path first" % e)


def copy2_safe(src, dst):
    """shutil.copy2 that survives Windows file locks: Defender holds a
    freshly-extracted .vbs/.exe for a moment, Explorer blocks MotW
    files - a plain copy2 raises PermissionError and killed the whole
    build. Fallback ladder: retry -> unblock (Windows) -> raw byte copy.
    Raises only when the file is truly unreadable."""
    try:
        shutil.copy2(src, dst)
        return
    except (PermissionError, OSError):
        pass
    time.sleep(0.4)                                # scanner holds it briefly
    if IS_WIN:
        try:
            subprocess.run(
                ["powershell", "-NoProfile", "-Command",
                 "Unblock-File -LiteralPath '%s'" % str(src).replace("'", "''")],
                capture_output=True, timeout=30)
            os.chmod(str(src), 0o666)
        except Exception:
            pass
    for attempt in range(3):
        try:
            with open(src, "rb") as fsrc, open(dst, "wb") as fdst:
                fdst.write(fsrc.read())
            try:
                shutil.copystat(src, dst)
            except Exception:
                pass
            return
        except PermissionError:
            time.sleep(0.8 * (attempt + 1))
    raise IOError("cannot copy %s -> %s (Permission denied after unblock "
                  "+ 3 retries - Windows Defender is quarantining this "
                  "file; check Defender protection history)" % (src, dst))


def main():
    print("%s v%s - build-all" % (APP, VERSION))
    print("  root: " + ROOT)

    # 0. self-unblock (Windows: downloaded-zip MotW blocks the .vbs files)
    if IS_WIN:
        step("0/6  self-unblock (Mark-of-the-Web / Defender)")
        win_unblock_tree()

    # 1. manifest check ------------------------------------
    step("1/6  verify the complete file list")
    missing = [r for r in REQUIRED
               if not os.path.exists(os.path.join(ROOT, r.replace("/", os.sep)))]
    if missing:
        fail("your source tree is MISSING %d file(s):\n    " % len(missing) +
             "\n    ".join(missing))
    print("[OK] all %d required files present" % len(REQUIRED))

    # 2. byte-compile every python file --------------------
    step("2/6  byte-compile every .py (syntax gate)")
    ok = compileall.compile_dir(os.path.join(ROOT, "tool"), quiet=1, force=True)
    ok = compileall.compile_file(os.path.join(ROOT, "scripts", "build-all.py"),
                                 quiet=1, force=True) and ok
    ok = compileall.compile_file(os.path.join(ROOT, "scripts", "smoke_test.py"),
                                 quiet=1, force=True) and ok
    if not ok:
        fail("byte-compilation failed - fix the syntax error above")
    print("[OK] tool/, scripts/ compile clean")

    # 3. console sanity ------------------------------------
    step("3/6  sanity-parse console.html (THE ONE UI)")
    with open(os.path.join(ROOT, "tool", "console.html"),
              encoding="utf-8") as fh:
        html = fh.read()
    need = ['id="panel-dashboard"', 'id="panel-guide"', "GUIDE_SHOTS",
            "data-docs", "/api/login", "data-theme"]
    gone = [m for m in need if m not in html]
    if gone:
        fail("console.html is missing markers: " + ", ".join(gone))
    if len(html) < 60000:
        fail("console.html looks truncated (%d bytes)" % len(html))
    print("[OK] console.html complete (%d KB)" % (len(html) // 1024))

    # 4. hub self-check ------------------------------------
    # NOTE: the scratch data dir lives in the SYSTEM temp folder, never in
    # dist/. The v1.0.0 build used dist/doctor-tmp and died on Windows when
    # the sqlite handle was still open; now the DB is closed explicitly and
    # the scratch wipe is best-effort, so neither can block the build.
    step("4/6  hub self-check (doctor, offline checks)")
    sys.path.insert(0, os.path.join(ROOT, "tool"))
    scratch = tempfile.mkdtemp(prefix="advatt-doctor-")
    os.environ["ADVATT_DATA"] = scratch
    import importlib
    import advattendance
    importlib.reload(advattendance)
    advattendance.DBH = advattendance.DB()
    advattendance.seed_demo_data()
    r = advattendance.run_doctor()
    for c in r["checks"]:
        if c["name"].startswith("hub answering"):
            continue  # hub intentionally not running during build
        if not c["ok"]:
            fail("doctor check failed: %s (%s)" % (c["name"], c["detail"]))
    print("[OK] doctor: %d checks green" % (len(r["checks"]) - 1))
    # release every handle BEFORE any cleanup (Windows: an open sqlite file
    # makes its folder undeletable)
    try:
        advattendance.DBH.close()
    except Exception:
        pass
    advattendance.DBH = None
    gc.collect()
    rmtree_soft(scratch)

    # 5. stage + zip ---------------------------------------
    # (also clears leftovers of any earlier failed run, e.g. an old
    # dist/doctor-tmp - by now no process holds handles to those files)
    step("5/6  stage + package")
    wipe(DIST)
    os.makedirs(DIST, exist_ok=True)

    portable = os.path.join(DIST, "AdvAttendance-v%s-portable" % VERSION)
    source = os.path.join(DIST, "AdvAttendance-v%s-source" % VERSION)
    for d in (portable, source):
        wipe(d)
        os.makedirs(d)

    # portable tree = what users RUN (no scripts/, no docs internals)
    runtime_dir = os.path.join(ROOT, "installer", "runtime")
    full = os.path.isdir(runtime_dir)
    for rel in ("tool", "install"):
        shutil.copytree(os.path.join(ROOT, rel),
                        os.path.join(portable, rel),
                        copy_function=copy2_safe)
    # v2.0.0 FULL portable: the embedded Python runtime ships inside
    # installer/runtime/ (python.exe, pythonw.exe, AdvAttendance.exe,
    # python311.zip, DLLs) - the target PC needs NO Python install.
    # Present in the delivered zips; optional when you build yourself.
    if full:
        print("[..] bundling the embedded Python runtime (installer/runtime) ...")
        shutil.copytree(os.path.join(ROOT, "installer"),
                        os.path.join(portable, "installer"),
                        copy_function=copy2_safe)
    else:
        print("[i] no installer/runtime found - regular portable build "
              "(target PC needs Python 3.9+; the FULL ready-to-run zip "
              "already ships the runtime)")
    for rel in ("run_hub.bat", "run_hub.sh", "build.cmd", "VERSION.txt",
                "README.md", "START-HERE.txt", "LICENSE", "CHANGELOG.md"):
        copy2_safe(os.path.join(ROOT, rel), os.path.join(portable, rel))
    os.makedirs(os.path.join(portable, "docs"), exist_ok=True)
    for rel in ("docs/BUILD-WINDOWS.md", "docs/API.md"):
        copy2_safe(os.path.join(ROOT, rel), os.path.join(portable, rel))
    # clean pyc caches from the copies
    for base in (portable, source):
        for dirpath, dirnames, filenames in os.walk(base):
            for d in list(dirnames):
                if d == "__pycache__":
                    shutil.rmtree(os.path.join(dirpath, d), ignore_errors=True)

    for rel in REQUIRED:
        dst = os.path.join(source, rel.replace("/", os.sep))
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        copy2_safe(os.path.join(ROOT, rel), dst)
    if full:
        # keep the runtime in the source tree too, so the NEXT build on
        # this machine is a FULL portable again (self-contained)
        shutil.copytree(os.path.join(ROOT, "installer"),
                        os.path.join(source, "installer"),
                        copy_function=copy2_safe)

    zport = os.path.join(DIST, "AdvAttendance-v%s-portable.zip" % VERSION)
    zsrc = os.path.join(DIST, "AdvAttendance-v%s-source.zip" % VERSION)
    for zdir, zout in ((portable, zport), (source, zsrc)):
        with zipfile.ZipFile(zout, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
            for dirpath, dirnames, filenames in os.walk(zdir):
                for f in filenames:
                    fp = os.path.join(dirpath, f)
                    rel = os.path.relpath(fp, zdir)
                    # retry the read once - scanners hide files for moments
                    try:
                        zf.write(fp, rel)
                    except FileNotFoundError:
                        time.sleep(0.5)
                        zf.write(fp, rel)
        wipe(zdir)
        print("[OK] packaged " + os.path.basename(zout))

    # 6. checksums -----------------------------------------
    step("6/6  SHA256 checksums")
    lines = []
    for f in (zport, zsrc):
        lines.append("%s  %s" % (sha256(f), os.path.basename(f)))
    sums = os.path.join(DIST, "SHA256SUMS-%s.txt" % VERSION)
    with open(sums, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")
    print("[OK] " + os.path.basename(sums))

    print("")
    print("=" * 60)
    print("  BUILD OK%s - artifacts in dist/:"
          % (" (FULL - embedded Python runtime bundled)" if full else ""))
    for f in (zport, zsrc, sums):
        print("    %-44s %8.1f KB" % (os.path.basename(f),
                                      os.path.getsize(f) / 1024))
    print("=" * 60)
    return 0


if __name__ == "__main__":
    sys.exit(main())
