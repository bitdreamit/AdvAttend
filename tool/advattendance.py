#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# ============================================================
#  AdvAttendance v2.0.0  -  Biometric attendance for ANY software
#  by Bit Dream IT  -  MIT licensed, 100% local & open source
# ------------------------------------------------------------
#  ZKTeco devices <-> this hub (localhost) <-> ANY software via REST
#  NO cloud. NO subscription. NO data collection.
#
#  * ZERO pip dependencies - pure Python 3.8+ standard library
#  * Multi-device ZKTeco: pull (TCP 4370) + push (ADMS /iclock) + simulator
#  * Biometrics: fingerprint / face / RFID card / QR-PIN identifiers
#  * Users: student / teacher / staff / visitor + custom categories
#  * Attendance engine: shifts, grace, half-day, holidays, weekends,
#    late / early-out / absent - computed automatically
#  * ONE UI: console.html served at http://127.0.0.1:9236/ui
#  * Connect ANY software: REST API + API keys + webhook out (HMAC)
#    school ERP, HR, payroll... anything that can POST JSON
#  * Security: scrypt logins (admin/operator/viewer), session tokens,
#    API keys, IP lockout, audit log
#  * Storage: SQLite, survives restarts
#  * v2.0.0 THE CONTROLLER RELEASE (the AdvPrint-Pro pattern, complete):
#      - Windows TRAY ICON with a self-drawn control menu (open console,
#        restart hub, start-at-logon check, exit) - tool/tray_windows.py
#      - AUTO-RUN at logon: a NORMAL Startup-app shortcut (visible and
#        one-click enable/disable in Task Manager > Startup apps),
#        toggled from the tray menu, the console Settings tab and
#        GET/POST /api/autostart - tool/autostart
#      - RESTART HUB: clean self-relaunch from tray / console / API
#      - optional headless WINDOWS SERVICE (services.msc) - service_main.py
#      - one-click SETUP: install\install-windows.bat (auto-run, silent
#        start, health check) + UNINSTALL-WINDOWS.bat + VBS starters
#      - controller CLI: tool/tool.py (start/stop/restart/status/doctor/
#        autorun on|off/service/dashboard/uninstall)
#      - gui_app v2: fixed hub path bug + token auto-login (no re-typing
#        admin/admin123 after every window open)
#
#  Quick start:   python advattendance.py serve        (or run_hub.bat)
#  Health check:  http://127.0.0.1:9236/health
#  Console:       http://127.0.0.1:9236/ui
#  Full check:    python advattendance.py doctor
#  Help:          python advattendance.py help
# ============================================================

import base64
import csv
import hashlib
import hmac
import html as _html
import io
import ipaddress
import json
import os
import re
import secrets
import socket
import sqlite3
import struct
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
import webbrowser
from datetime import datetime, timedelta, date, time as dtime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs, quote, unquote

# ------------------------------------------------------------
#  Constants
# ------------------------------------------------------------
VERSION = "2.0.0"
APP = "AdvAttendance"
DEFAULT_PORT = 9236
START_TIME = time.time()

IS_WIN = sys.platform == "win32"
# CREATE_NO_WINDOW for every console child (schtasks / sc / powershell) -
# children of a hidden hub would otherwise flash a black console window.
HIDE = 0x08000000 if IS_WIN else 0
SERVICE_NAME = "AdvAttendance"            # optional Windows service short name
SERVICE_DISPLAYNAME = "AdvAttendance Hub Service"

APP_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.environ.get("ADVATT_DATA") or os.path.join(
    os.path.expanduser("~"), ".advattendance")
CONFIG_PATH = os.path.join(DATA_DIR, "config.json")
DB_PATH = os.path.join(DATA_DIR, "attendance.db")
LOG_PATH = os.path.join(DATA_DIR, "hub.log")

MAX_BODY = 64 * 1024 * 1024
MAX_FAILS = 8
LOCKOUT_SEC = 300

# ZKTeco protocol commands (open protocol used by pyzk and friends)
ZK_MAGIC = b'\x50\x50\x82\x7d'
CMD_CONNECT = 2000
CMD_EXIT = 2001
CMD_ENABLEDEVICE = 1002
CMD_DISABLEDEVICE = 1003
CMD_RESTART = 1004
CMD_ACK_OK = 2000
CMD_ACK_UNAUTH = 2005
CMD_ATT_LOG_RRQ = 2012
CMD_USER_RRQ = 2010
CMD_USER_WRQ = 4098
CMD_OPTIONS_RRQ = 11
CMD_DELETE_USER = 2033
CMD_CLEAR_ATTLOG = 2032
CMD_GET_TIME = 2011
CMD_SET_TIME = 2013

ROLE_ADMIN, ROLE_OPERATOR, ROLE_VIEWER = "admin", "operator", "viewer"
ROLE_RANK = {ROLE_VIEWER: 1, ROLE_OPERATOR: 2, ROLE_ADMIN: 3}

# ------------------------------------------------------------
#  Small helpers
# ------------------------------------------------------------
def now_str(fmt="%Y-%m-%d %H:%M:%S"):
    return datetime.now().strftime(fmt)

def today_str():
    return datetime.now().strftime("%Y-%m-%d")

def iso(ts=None):
    return datetime.fromtimestamp(ts or time.time()).strftime("%Y-%m-%d %H:%M:%S")

def ejson(obj, status=200):
    return status, "application/json; charset=utf-8", json.dumps(
        obj, ensure_ascii=False, default=str).encode("utf-8")

def clamp(n, lo, hi):
    return max(lo, min(hi, n))

_log_lock = threading.Lock()
LOG_RING = []          # in-memory ring shown in Console > Logs
LOG_RING_MAX = 400

def log(msg, tag="hub"):
    line = "[%s] [%s] %s" % (now_str(), tag, msg)
    with _log_lock:
        LOG_RING.append(line)
        del LOG_RING[:-LOG_RING_MAX]
    try:
        with open(LOG_PATH, "a", encoding="utf-8") as fh:
            fh.write(line + "\n")
    except Exception:
        pass

# ------------------------------------------------------------
#  Config  (ONE config file - the AdvPrint way)
# ------------------------------------------------------------
DEFAULT_CONFIG = {
    "token": "",            # admin bootstrap token (auto-generated)
    "port": DEFAULT_PORT,
    "theme": "navy",
    "lan_enabled": True,
    "webhook_secret": "",
    "installer_version": VERSION,
}

class Config:
    def __init__(self):
        os.makedirs(DATA_DIR, exist_ok=True)
        self.data = dict(DEFAULT_CONFIG)
        self.lock = threading.Lock()
        if os.path.exists(CONFIG_PATH):
            try:
                with open(CONFIG_PATH, "r", encoding="utf-8") as fh:
                    self.data.update(json.load(fh))
            except Exception as e:
                log("config.json unreadable (%s) - defaults used" % e)
        if not self.data.get("token"):
            self.data["token"] = secrets.token_hex(20)
            self.save()
        if not self.data.get("webhook_secret"):
            self.data["webhook_secret"] = secrets.token_hex(16)
            self.save()

    def save(self):
        with self.lock:
            try:
                fd, tmp = tempfile.mkstemp(dir=DATA_DIR, suffix=".tmp")
                with os.fdopen(fd, "w", encoding="utf-8") as fh:
                    json.dump(self.data, fh, indent=2, ensure_ascii=False)
                os.replace(tmp, CONFIG_PATH)
                try:
                    os.chmod(CONFIG_PATH, 0o600)
                except Exception:
                    pass
            except Exception as e:
                log("config save failed: %s" % e)

    def get(self, key, default=None):
        with self.lock:
            return self.data.get(key, default)

    def set(self, key, value):
        with self.lock:
            self.data[key] = value
        self.save()

CONFIG = Config()

# ------------------------------------------------------------
#  Database
# ------------------------------------------------------------
SCHEMA = """
CREATE TABLE IF NOT EXISTS meta(
  k TEXT PRIMARY KEY, v TEXT);
CREATE TABLE IF NOT EXISTS auth_users(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  username TEXT UNIQUE NOT NULL,
  pw_hash TEXT NOT NULL,
  role TEXT NOT NULL DEFAULT 'viewer',
  full_name TEXT DEFAULT '',
  created TEXT, last_login TEXT);
CREATE TABLE IF NOT EXISTS sessions(
  token TEXT PRIMARY KEY,
  auth_user INTEGER NOT NULL,
  role TEXT NOT NULL,
  created TEXT, expires TEXT,
  ua TEXT DEFAULT '');
CREATE TABLE IF NOT EXISTS categories(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  name TEXT UNIQUE NOT NULL,
  color TEXT DEFAULT '#1d4ed8',
  is_default INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS persons(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  user_id TEXT UNIQUE NOT NULL,
  name TEXT NOT NULL,
  category_id INTEGER REFERENCES categories(id),
  department TEXT DEFAULT '',
  designation TEXT DEFAULT '',
  phone TEXT DEFAULT '', email TEXT DEFAULT '',
  card_no TEXT DEFAULT '',
  pin_code TEXT DEFAULT '',
  fp_enrolled INTEGER DEFAULT 0,
  face_enrolled INTEGER DEFAULT 0,
  photo BLOB,
  active INTEGER DEFAULT 1,
  created TEXT, updated TEXT);
CREATE TABLE IF NOT EXISTS devices(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  name TEXT NOT NULL,
  sn TEXT UNIQUE DEFAULT '',
  ip TEXT DEFAULT '', port INTEGER DEFAULT 4370,
  commkey TEXT DEFAULT '0',
  location TEXT DEFAULT '',
  mode TEXT DEFAULT 'pull',
  enabled INTEGER DEFAULT 1,
  users_count INTEGER DEFAULT 0,
  last_seen TEXT DEFAULT '', last_error TEXT DEFAULT '',
  status TEXT DEFAULT 'offline',
  fw TEXT DEFAULT '', platform TEXT DEFAULT '',
  created TEXT);
CREATE TABLE IF NOT EXISTS attendance(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  person_row INTEGER,
  user_id TEXT NOT NULL,
  ts TEXT NOT NULL,
  punch INTEGER DEFAULT 0,
  status INTEGER DEFAULT 0,
  device_id INTEGER,
  source TEXT DEFAULT 'device',
  raw TEXT DEFAULT '',
  UNIQUE(user_id, ts, punch, device_id));
CREATE TABLE IF NOT EXISTS shifts(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  name TEXT UNIQUE NOT NULL,
  start TEXT DEFAULT '09:00', end TEXT DEFAULT '17:00',
  grace_min INTEGER DEFAULT 10,
  early_out_min INTEGER DEFAULT 10,
  halfday_after_min INTEGER DEFAULT 120,
  work_hours REAL DEFAULT 8.0,
  cross_midnight INTEGER DEFAULT 0,
  color TEXT DEFAULT '#1d4ed8');
CREATE TABLE IF NOT EXISTS shift_assign(
  person_row INTEGER PRIMARY KEY REFERENCES persons(id),
  shift_id INTEGER REFERENCES shifts(id));
CREATE TABLE IF NOT EXISTS holidays(
  day TEXT PRIMARY KEY,
  name TEXT DEFAULT '', recurring INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS settings(
  k TEXT PRIMARY KEY, v TEXT);
CREATE TABLE IF NOT EXISTS api_keys(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  name TEXT NOT NULL,
  key TEXT UNIQUE NOT NULL,
  scopes TEXT DEFAULT 'read,write',
  created TEXT, last_used TEXT DEFAULT '',
  revoked INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS webhooks(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  name TEXT DEFAULT '', url TEXT NOT NULL,
  secret TEXT DEFAULT '', events TEXT DEFAULT 'punch',
  enabled INTEGER DEFAULT 1,
  last_status TEXT DEFAULT '', last_at TEXT DEFAULT '');
CREATE TABLE IF NOT EXISTS audit(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  at TEXT, actor TEXT, action TEXT, detail TEXT DEFAULT '');
CREATE TABLE IF NOT EXISTS sync_log(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  at TEXT, direction TEXT, endpoint TEXT,
  ok INTEGER, status_code INTEGER, detail TEXT DEFAULT '');
"""

class DB:
    def __init__(self):
        self.lock = threading.RLock()
        self.conn = sqlite3.connect(DB_PATH, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        self.conn.execute("PRAGMA journal_mode=WAL")
        self.conn.execute("PRAGMA synchronous=NORMAL")
        with self.lock:
            self.conn.executescript(SCHEMA)
            self.conn.commit()
        self._seed()

    def q(self, sql, args=(), one=False):
        with self.lock:
            cur = self.conn.execute(sql, args)
            rows = cur.fetchall()
            cur.close()
            if one:
                return rows[0] if rows else None
            return rows

    def x(self, sql, args=()):
        with self.lock:
            cur = self.conn.execute(sql, args)
            self.conn.commit()
            return cur.lastrowid

    def close(self):
        """Checkpoint WAL and release the sqlite file handle.

        Windows refuses to delete a folder that still contains an open
        database file, so callers MUST close() before removing the data
        directory (build script, CLI scratch runs, ...).
        """
        with self.lock:
            try:
                self.conn.execute("PRAGMA wal_checkpoint(TRUNCATE)")
            except Exception:
                pass
            try:
                self.conn.close()
            except Exception:
                pass

    # -- one-time seed -------------------------------------
    def _seed(self):
        if not self.q("SELECT 1 FROM auth_users LIMIT 1", one=True):
            self.x("INSERT INTO auth_users(username,pw_hash,role,full_name,created)"
                   " VALUES(?,?,?,?,?)",
                   ("admin", hash_pw("admin123"), "admin",
                    "Administrator", now_str()))
            self.x("INSERT INTO auth_users(username,pw_hash,role,full_name,created)"
                   " VALUES(?,?,?,?,?)",
                   ("operator", hash_pw("operator123"), "operator",
                    "Operator", now_str()))
            self.x("INSERT INTO auth_users(username,pw_hash,role,full_name,created)"
                   " VALUES(?,?,?,?,?)",
                   ("viewer", hash_pw("viewer123"), "viewer",
                    "Viewer", now_str()))
            log("seeded accounts: admin/admin123 operator/operator123 viewer/viewer123")
        if not self.q("SELECT 1 FROM categories LIMIT 1", one=True):
            for name, color, dflt in (
                    ("Student", "#1d4ed8", 1), ("Teacher", "#0f8a5f", 0),
                    ("Staff", "#6a46db", 0), ("Visitor", "#b45309", 0)):
                self.x("INSERT INTO categories(name,color,is_default) VALUES(?,?,?)",
                       (name, color, dflt))
        if not self.q("SELECT 1 FROM shifts LIMIT 1", one=True):
            self.x("INSERT INTO shifts(name,start,end,grace_min,early_out_min,"
                   "halfday_after_min,work_hours,color) "
                   "VALUES('General 9-5','09:00','17:00',10,10,120,8.0,'#1d4ed8')")
        if not self.q("SELECT 1 FROM settings WHERE k='weekend_days'", one=True):
            for k, v in (("weekend_days", json.dumps([5, 6])),
                         ("timezone_note", "local server time"),
                         ("auto_absent", "1"),
                         ("simulator_enabled", "1"),
                         ("simulator_interval", "20"),
                         ("brand", "AdvAttendance")):
                self.x("INSERT INTO settings(k,v) VALUES(?,?)", (k, v))
        if not self.q("SELECT 1 FROM devices LIMIT 1", one=True):
            demo = [
                ("Main Gate IN", "SIM-MAIN-0001", "127.0.0.1", 4378,
                 "simulator", "Main gate - entry reader"),
                ("Main Gate OUT", "SIM-MAIN-0002", "127.0.0.1", 4379,
                 "simulator", "Main gate - exit reader"),
                ("Academic Block", "SIM-ACA-0003", "127.0.0.1", 4380,
                 "simulator", "Academic building lobby"),
            ]
            for name, sn, ip, port, mode, loc in demo:
                self.x("INSERT INTO devices(name,sn,ip,port,mode,location,"
                       "enabled,status,created) VALUES(?,?,?,?,?,?,1,'online',?)",
                       (name, sn, ip, port, mode, loc, now_str()))
            self.x("INSERT INTO devices(name,sn,ip,port,commkey,mode,location,"
                   "enabled,status,created) VALUES(?,?,?,?,?,?,?,1,'offline',?)",
                   ("Device (real example)", "CJ7X204860001", "192.168.1.201",
                    4370, "0", "pull", "Edit this row - set your device IP",
                    now_str()))
            log("seeded 4 demo devices (3 simulator + 1 template)")

DBH = None  # set in main()

# ------------------------------------------------------------
#  Password / token security
# ------------------------------------------------------------
def hash_pw(pw):
    salt = secrets.token_bytes(16)
    dk = hashlib.scrypt(pw.encode("utf-8"), salt=salt, n=16384, r=8, p=1)
    return "scrypt$%s$%s" % (salt.hex(), dk.hex())

def check_pw(pw, stored):
    try:
        _, salt_hex, dk_hex = stored.split("$")
        dk = hashlib.scrypt(pw.encode("utf-8"), salt=bytes.fromhex(salt_hex),
                            n=16384, r=8, p=1)
        return hmac.compare_digest(dk.hex(), dk_hex)
    except Exception:
        return False

_fail = {}           # ip -> [fails, lock_until]
_fail_lock = threading.Lock()

def fail_ip(ip):
    with _fail_lock:
        f = _fail.setdefault(ip, [0, 0])
        f[0] += 1
        if f[0] >= MAX_FAILS:
            f[1] = time.time() + LOCKOUT_SEC

def ip_locked(ip):
    with _fail_lock:
        f = _fail.get(ip)
        return bool(f and f[1] > time.time())

def ok_ip(ip):
    with _fail_lock:
        if ip in _fail:
            _fail[ip] = [0, 0]

def audit(actor, action, detail=""):
    try:
        DBH.x("INSERT INTO audit(at,actor,action,detail) VALUES(?,?,?,?)",
              (now_str(), actor or "?", action, detail[:400]))
    except Exception:
        pass

# ============================================================
#  Sessions (console logins)
# ============================================================
SESSION_DAYS = 7

def session_create(auth_user, role, ua=""):
    token = secrets.token_hex(24)
    exp = (datetime.now() + timedelta(days=SESSION_DAYS)).strftime("%Y-%m-%d %H:%M:%S")
    DBH.x("INSERT INTO sessions(token,auth_user,role,created,expires,ua) "
          "VALUES(?,?,?,?,?,?)", (token, auth_user, role, now_str(), exp, ua[:120]))
    return token

def session_get(token):
    if not token:
        return None
    row = DBH.q("SELECT * FROM sessions WHERE token=?", (token,), one=True)
    if not row:
        return None
    if row["expires"] < now_str():
        DBH.x("DELETE FROM sessions WHERE token=?", (token,))
        return None
    return row

def session_drop(token):
    DBH.x("DELETE FROM sessions WHERE token=?", (token,))

# ============================================================
#  ZKTeco device protocol  (pull mode - TCP to device:4370)
#  Compact port of the open pyzk wire protocol:
#    packet  = magic(4) cmd(2) checksum(2) session(4) reply(4) payload
#    checksum= binSearchSum over payload/session with commkey words
# ============================================================
ZK_MAX_LOG = 260000

def _commkey_words(commkey):
    key = int(commkey or "0")
    k1, k2 = 0x5050, 0x5050
    for i in range(0, len(str(key))):
        v = ord(str(key)[i])
        if i % 2 == 0:
            k1 = (k1 << (v % 17)) % 0xFFFF + v
        else:
            k2 = (k2 << (v % 9)) % 0xFFFF + v
    k1 &= 0xFFFF
    k2 &= 0xFFFF
    return k1, k2

def zk_checksum(data):
    """pyzk-style checksum of a 8-byte header + payload."""
    length = len(data) + 8
    csum = 1 + length
    words = struct.unpack("<%dH" % (len(data) // 2), data[:len(data) // 2 * 2])
    for w in words:
        if csum > 0xFFFF:
            csum -= 0xFFFF
        csum += w
    if len(data) % 2:
        if csum > 0xFFFF:
            csum -= 0xFFFF
        csum += data[-1]
    while csum > 0xFFFF:
        csum -= 0xFFFF
    return (~csum) & 0xFFFF

def zk_packet(cmd, session, reply, payload=b"", commkey="0"):
    data = payload
    k1, k2 = _commkey_words(commkey)
    buf = bytearray(data)
    for i in range(0, len(buf) - len(buf) % 8, 8):
        word = struct.unpack("<HHHH", bytes(buf[i:i + 8]))
        enc = struct.pack("<HHHH",
                          word[0] ^ k1, word[1] ^ k2,
                          word[2] ^ k1, word[3] ^ k2)
        buf[i:i + 8] = enc
    buf = bytes(buf)
    cks = zk_checksum(buf)
    return ZK_MAGIC + struct.pack("<HHII", cmd, cks, session, reply) + buf

def zk_decode_payload(raw, session, commkey):
    k1, k2 = _commkey_words(commkey)
    buf = bytearray(raw)
    for i in range(0, len(buf) - len(buf) % 8, 8):
        word = struct.unpack("<HHHH", bytes(buf[i:i + 8]))
        dec = struct.pack("<HHHH",
                          word[0] ^ k1, word[1] ^ k2,
                          word[2] ^ k1, word[3] ^ k2)
        buf[i:i + 8] = dec
    return bytes(buf)

def zk_time_enc(dt):
    """ZKTeco 4-byte packed time: sec:6 min:6 hour:5 day:5 month:4 year:6"""
    return struct.pack("<I",
        (dt.second & 0x3F) |
        ((dt.minute & 0x3F) << 6) |
        ((dt.hour & 0x1F) << 12) |
        (((dt.day - 1) & 0x1F) << 17) |
        (((dt.month - 1) & 0x0F) << 22) |
        ((dt.year - 2000) & 0x3F) << 26)

def zk_time_dec(raw):
    v = struct.unpack("<I", raw[:4])[0]
    sec = v & 0x3F
    minute = (v >> 6) & 0x3F
    hour = (v >> 12) & 0x1F
    day = ((v >> 17) & 0x1F) + 1
    month = ((v >> 22) & 0x0F) + 1
    year = ((v >> 26) & 0x3F) + 2000
    try:
        return datetime(year, month, day, hour, minute, sec)
    except ValueError:
        return datetime(2000, 1, 1)

class ZKDevice:
    """Blocking TCP client for one pull-mode device."""

    def __init__(self, ip, port=4370, commkey="0", timeout=5):
        self.ip, self.port, self.commkey = ip, port, str(commkey or "0")
        self.timeout = timeout
        self.sock = None
        self.session = 0
        self.reply = 65535

    def _send(self, cmd, payload=b"", reply=None):
        pkt = zk_packet(cmd, self.session, self.reply if reply is None else reply,
                        payload, self.commkey)
        self.sock.sendall(pkt)
        hdr = self._recv_exact(16)
        if not hdr:
            raise IOError("no header")
        _, cmd_r, _, self.session, reply_id = struct.unpack("<HHIII", hdr)
        if cmd_r in (CMD_ACK_UNAUTH,):
            raise PermissionError("device requires commkey auth")
        size = None
        peek = self._recv_exact(4)
        if peek:
            size = struct.unpack("<I", peek)[0]
        data = b""
        if size:
            if size > ZK_MAX_LOG:
                raise IOError("data too large")
            data = self._recv_exact(size)
        self.reply = reply_id
        return cmd_r, reply_id, data

    def _recv_exact(self, n):
        buf = b""
        while len(buf) < n:
            chunk = self.sock.recv(n - len(buf))
            if not chunk:
                break
            buf += chunk
        return buf if len(buf) == n else None

    def connect(self):
        self.sock = socket.create_connection((self.ip, self.port),
                                             timeout=self.timeout)
        self.sock.settimeout(self.timeout)
        self.session = 0
        self.reply = 65535
        cmd_r, _, data = self._send(CMD_CONNECT, b"\x00\x00")
        if cmd_r == CMD_ACK_OK:
            if len(data) > 8:
                self.session = struct.unpack("<I", data[8:12])[0]
            else:
                self.session = self.session or 123456789
            return True
        if cmd_r == CMD_ACK_UNAUTH:
            raise PermissionError("commkey mismatch")
        raise IOError("connect refused (%d)" % cmd_r)

    def disconnect(self):
        try:
            self._send(CMD_EXIT, b"", reply=0)
        except Exception:
            pass
        try:
            self.sock.close()
        except Exception:
            pass
        self.sock = None

    def read_with_auth(self, cmd, payload=b""):
        """Send a data command; transparently retries with commkey auth."""
        try:
            return self._send(cmd, payload)
        except PermissionError:
            r, _, _ = self._send(CMD_AUTH, struct.pack("<I", self.session)[:0] +
                                 self.commkey.encode("ascii", "ignore"))
            return self._send(cmd, payload)

    def get_options(self, names):
        payload = ("\x00" * 0 + "".join(n + "\t" for n in names)).encode()
        cmd_r, _, data = self.read_with_auth(CMD_OPTIONS_RRQ, payload)
        try:
            data = zk_decode_payload(data, self.session, self.commkey)
        except Exception:
            pass
        out = {}
        for part in data.decode("utf-8", "replace").split("\t"):
            if "=" in part:
                k, v = part.split("=", 1)
                out[k.strip()] = v.strip()
        return out

    def read_attendance(self):
        """Return list of dicts: user_id, ts, punch, status."""
        cmd_r, _, data = self.read_with_auth(CMD_ATT_LOG_RRQ, b"")
        if not data:
            return []
        # small payloads are the plain record stream; large ones come as
        # 4-byte size-prefixed chunks - both end in the same 32-byte records
        raw = zk_decode_payload(data, self.session, self.commkey)
        recs = []
        body = raw[4:] if len(raw) % 32 == 4 and raw[:4] == struct.pack(
            "<I", len(raw) - 4) else raw
        for off in range(0, len(body) - 31, 32):
            rec = body[off:off + 32]
            uid = rec[0:9].split(b"\x00")[0].decode("ascii", "replace")
            if not uid or not uid.strip():
                continue
            ts = zk_time_dec(rec[11:15])
            recs.append({
                "user_id": uid.strip(),
                "ts": ts.strftime("%Y-%m-%d %H:%M:%S"),
                "punch": rec[9],
                "status": rec[10],
            })
        return recs

    def read_users(self):
        """Return list of dicts: uid, name, card."""
        cmd_r, _, data = self.read_with_auth(CMD_USER_RRQ, b"")
        if not data:
            return []
        raw = zk_decode_payload(data, self.session, self.commkey)
        recs = []
        body = raw[4:] if len(raw) % 72 == 4 and raw[:4] == struct.pack(
            "<I", len(raw) - 4) else raw
        for off in range(0, len(body) - 71, 72):
            rec = body[off:off + 72]
            uid = rec[0:9].split(b"\x00")[0].decode("ascii", "replace")
            if not uid:
                continue
            name = rec[11:35].split(b"\x00")[0].decode("utf-8", "replace")
            card = struct.unpack("<I", rec[35:39])[0]
            recs.append({"uid": uid, "name": name, "card": str(card or "")})
        return recs

    def write_user(self, uid, name, card=0):
        rec = bytearray(72)
        rec[0:9] = uid.encode("ascii", "ignore")[:9]
        rec[11:35] = name.encode("utf-8", "ignore")[:24]
        rec[35:39] = struct.pack("<I", int(card or 0) & 0xFFFFFFFF)
        rec[39] = 1
        self.read_with_auth(CMD_USER_WRQ, bytes(rec))

    def set_time(self, dt=None):
        self.read_with_auth(CMD_SET_TIME, zk_time_enc(dt or datetime.now()))

    def get_time(self):
        cmd_r, _, data = self.read_with_auth(CMD_GET_TIME, b"")
        if len(data) >= 4:
            return zk_time_dec(data[:4])
        return None

    def restart(self):
        self._send(CMD_RESTART, b"")

# ============================================================
#  Device manager: poller thread (pull + simulator) + status
# ============================================================
class DeviceManager:
    POLL_SEC = 8

    def __init__(self):
        self.lock = threading.Lock()
        self.stop_flag = threading.Event()
        self.last_poll = {}
        self.sim_seed = {}

    # ---- pull a real device ------------------------------
    def pull_device(self, dev):
        zk = ZKDevice(dev["ip"], dev["port"], dev["commkey"], timeout=6)
        info = {}
        try:
            zk.connect()
            try:
                info = zk.get_options(["~SerialNumber", "~DeviceName",
                                       "~Platform", "~FirmVer", "~UserCount",
                                       "WorkCode"])
            except Exception:
                info = {}
            sn = (info.get("~SerialNumber") or dev["sn"] or "").strip()
            recs = zk.read_attendance()
            users = []
            try:
                users = zk.read_users()
            except Exception:
                pass
            inserted = ingest_records(recs, dev["id"], source="device")
            try:
                zk.set_time(datetime.now())
            except Exception:
                pass
            zk.disconnect()
            return {
                "ok": True, "sn": sn, "records": len(recs),
                "new": inserted, "users": len(users),
                "fw": info.get("~FirmVer", ""), "platform": info.get("~Platform", ""),
            }
        except Exception as e:
            try:
                zk.disconnect()
            except Exception:
                pass
            return {"ok": False, "error": str(e)[:200]}

    # ---- simulator ---------------------------------------
    def sim_tick(self, dev):
        seed_persons = DBH.q(
            "SELECT id,user_id,name FROM persons WHERE active=1 "
            "ORDER BY id LIMIT 60")
        if not seed_persons:
            return {"ok": False, "error": "no persons to simulate"}
        rnd = secrets.randbelow(100)
        dev_key = "sim_%d" % dev["id"]
        n_punches = 0
        if rnd < 55:
            n_punches = 1
        elif rnd < 75:
            n_punches = 2
        elif rnd < 85:
            n_punches = 3
        out = []
        for _ in range(n_punches):
            p = seed_persons[secrets.randbelow(len(seed_persons))]
            punch = 0 if dev["name"].upper().find("OUT") < 0 else 1
            if secrets.randbelow(2):
                punch = 1 - punch if punch in (0, 1) else 0
            ts = now_str()
            out.append({"user_id": p["user_id"], "ts": ts,
                        "punch": punch, "status": 0})
        inserted = ingest_records(out, dev["id"], source="device")
        return {"ok": True, "records": len(out), "new": inserted}

    # ---- poll loop ---------------------------------------
    def poll_once(self):
        if not DBH:
            return
        devs = DBH.q("SELECT * FROM devices WHERE enabled=1")
        for dev in devs:
            try:
                if dev["mode"] == "simulator":
                    if CONFIG.get("simulator_enabled", "1") != "1":
                        continue
                    interval = int(CONFIG.get("simulator_interval", "20") or 20)
                    last = self.last_poll.get(dev["id"], 0)
                    if time.time() - last < interval:
                        continue
                    self.last_poll[dev["id"]] = time.time()
                    r = self.sim_tick(dev)
                    DBH.x("UPDATE devices SET status='online', last_seen=?, "
                          "last_error='' WHERE id=?", (now_str(), dev["id"]))
                    if r.get("new"):
                        log("simulator %s: +%d punches" % (dev["name"], r["new"]),
                            "device")
                elif dev["mode"] == "pull":
                    last = self.last_poll.get(dev["id"], 0)
                    if time.time() - last < self.POLL_SEC:
                        continue
                    self.last_poll[dev["id"]] = time.time()
                    r = self.pull_device(dev)
                    if r["ok"]:
                        DBH.x("UPDATE devices SET status='online', last_seen=?, "
                              "last_error='', sn=COALESCE(NULLIF(?,''),sn), "
                              "fw=?, platform=?, users_count=? WHERE id=?",
                              (now_str(), r.get("sn", ""), r.get("fw", ""),
                               r.get("platform", ""), r.get("users", 0),
                               dev["id"]))
                        if r.get("new"):
                            log("%s: +%d new punches" % (dev["name"], r["new"]),
                                "device")
                    else:
                        DBH.x("UPDATE devices SET status='error', last_seen=?, "
                              "last_error=? WHERE id=?",
                              (now_str(), r.get("error", ""), dev["id"]))
            except Exception as e:
                try:
                    DBH.x("UPDATE devices SET status='error', last_error=? "
                          "WHERE id=?", (str(e)[:200], dev["id"]))
                except Exception:
                    pass

    def loop(self):
        log("device poller started", "device")
        while not self.stop_flag.is_set():
            try:
                self.poll_once()
            except Exception as e:
                log("poller error: %s" % e, "device")
            self.stop_flag.wait(4)

DEVMAN = DeviceManager()

# ============================================================
#  Ingest + webhooks out
# ============================================================
def ingest_records(records, device_id, source="device", actor="device"):
    """Insert attendance rows (dedup via UNIQUE). Fires webhooks."""
    if not records:
        return 0
    new = 0
    for rec in records:
        uid = str(rec.get("user_id", "")).strip()
        ts = str(rec.get("ts", "")).strip()
        if not uid or not ts:
            continue
        try:
            datetime.strptime(ts, "%Y-%m-%d %H:%M:%S")
        except ValueError:
            try:
                ts = datetime.fromisoformat(ts.replace("T", " ")).strftime(
                    "%Y-%m-%d %H:%M:%S")
            except ValueError:
                continue
        punch = int(rec.get("punch", 0) or 0)
        status = int(rec.get("status", 0) or 0)
        person = DBH.q("SELECT id FROM persons WHERE user_id=?",
                       (uid,), one=True)
        prow = person["id"] if person else None
        try:
            DBH.x("INSERT OR IGNORE INTO attendance(person_row,user_id,ts,punch,"
                  "status,device_id,source,raw) VALUES(?,?,?,?,?,?,?,?)",
                  (prow, uid, ts, punch, status, device_id, source,
                   str(rec.get("raw", ""))[:120]))
            new += 1
        except sqlite3.IntegrityError:
            pass
    if new:
        fire_webhooks(new)
    return new

def fire_webhooks(n_new=0):
    hooks = DBH.q("SELECT * FROM webhooks WHERE enabled=1")
    if not hooks:
        return
    last = DBH.q("SELECT * FROM attendance ORDER BY id DESC LIMIT ?",
                 (max(1, min(n_new, 20)),))
    payload = {"event": "punch", "at": now_str(), "records": [dict(r) for r in last]}
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    for h in hooks:
        secret = h["secret"] or CONFIG.get("webhook_secret", "")
        sig = hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
        try:
            req = urllib.request.Request(
                h["url"], data=body,
                headers={"Content-Type": "application/json",
                         "X-AdvAttendance-Signature": "sha256=" + sig,
                         "X-AdvAttendance-Event": "punch"},
                method="POST")
            with urllib.request.urlopen(req, timeout=6) as resp:
                code = resp.getcode()
                ok = 1 if 200 <= code < 300 else 0
        except Exception as e:
            code, ok = 0, 0
            log("webhook %s failed: %s" % (h["url"], e), "webhook")
        DBH.x("UPDATE webhooks SET last_status=?, last_at=? WHERE id=?",
              ("%s %s" % (ok and "ok" or "fail", code or "-"), now_str(), h["id"]))
        DBH.x("INSERT INTO sync_log(at,direction,endpoint,ok,status_code,detail) "
              "VALUES(?,?,?,?,?,?)",
              (now_str(), "out", h["url"], ok, code, "webhook punch"))

# ============================================================
#  Attendance engine: shifts / holidays / weekends ->
#  daily status per person (present, late, early-out,
#  half-day, absent, holiday, weekend)
# ============================================================
WEEKDAY_NAMES = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]

def get_setting(k, default=""):
    row = DBH.q("SELECT v FROM settings WHERE k=?", (k,), one=True)
    return row["v"] if row else default

def set_setting(k, v):
    DBH.x("INSERT INTO settings(k,v) VALUES(?,?) "
          "ON CONFLICT(k) DO UPDATE SET v=excluded.v", (k, str(v)))

def weekend_days():
    try:
        return set(json.loads(get_setting("weekend_days", "[5,6]")))
    except Exception:
        return {5, 6}

def is_holiday(day):
    """day: 'YYYY-MM-DD'. Honors recurring (yearly) holidays."""
    row = DBH.q("SELECT name FROM holidays WHERE day=?", (day,), one=True)
    if row:
        return row["name"] or "Holiday"
    md = day[5:]
    row = DBH.q("SELECT name FROM holidays WHERE day LIKE ? AND recurring=1 "
                "LIMIT 1", ("%-_" + md + "%",), one=True)
    if row:
        return row["name"] or "Holiday"
    return None

def person_shift(person_row, day=None):
    row = DBH.q(
        "SELECT s.* FROM shift_assign sa JOIN shifts s ON s.id=sa.shift_id "
        "WHERE sa.person_row=?", (person_row,), one=True)
    if row:
        return dict(row)
    row = DBH.q("SELECT * FROM shifts ORDER BY id LIMIT 1", one=True)
    return dict(row) if row else None

def compute_day(day, person_rows=None):
    """
    Compute attendance for one day (or day range ends via caller loops).
    Returns list of dicts for each active person:
      user_id, name, category, in, out, worked_min, late_min, early_min,
      shift, status
    status: present | late | half-day | absent | holiday | weekend | off
    """
    wd = date.fromisoformat(day).weekday()
    wds = weekend_days()
    hol = is_holiday(day)
    rows = person_rows if person_rows is not None else DBH.q(
        "SELECT id,user_id,name,category_id FROM persons WHERE active=1")
    cats = {c["id"]: c["name"] for c in DBH.q("SELECT id,name FROM categories")}
    out = []
    for p in rows:
        sh = person_shift(p["id"], day)
        logs = DBH.q(
            "SELECT ts,punch,device_id,source FROM attendance "
            "WHERE person_row=? AND ts LIKE ? ORDER BY ts",
            (p["id"], day + " %"))
        first = logs[0]["ts"][11:16] if logs else ""
        last = logs[-1]["ts"][11:16] if logs else ""
        worked_min = 0
        if first and last:
            try:
                fh, fm = map(int, first.split(":"))
                lh, lm = map(int, last.split(":"))
                worked_min = (lh * 60 + lm) - (fh * 60 + fm)
                if worked_min < 0:
                    worked_min = 0
            except ValueError:
                pass
        late_min = 0
        early_min = 0
        status = "present"
        if hol:
            status = "holiday"
        elif wd in wds:
            status = "weekend"
        elif not logs:
            status = "absent" if get_setting("auto_absent", "1") == "1" else "no-log"
        else:
            if sh:
                sh_start, sh_end = sh["start"], sh["end"]
                try:
                    sh_h, sh_m = map(int, sh_start.split(":"))
                    eh_h, eh_m = map(int, sh_end.split(":"))
                    start_min = sh_h * 60 + sh_m
                    end_min = eh_h * 60 + eh_m
                    fh, fm = map(int, first.split(":"))
                    lh, lm = map(int, last.split(":"))
                    in_min = fh * 60 + fm
                    out_min = lh * 60 + lm
                    if sh.get("cross_midnight") and out_min < start_min:
                        out_min += 24 * 60
                    grace = int(sh.get("grace_min", 10) or 0)
                    early_g = int(sh.get("early_out_min", 10) or 0)
                    late_min = max(0, in_min - start_min - grace)
                    early_min = max(0, end_min - early_g - out_min)
                    half_after = int(sh.get("halfday_after_min", 120) or 0)
                    if worked_min and half_after and worked_min < half_after:
                        status = "half-day"
                    elif late_min > 0:
                        status = "late"
                except ValueError:
                    pass
        out.append({
            "user_id": p["user_id"], "name": p["name"],
            "category": cats.get(p["category_id"], "-"),
            "in": first, "out": last,
            "worked_min": worked_min, "late_min": late_min,
            "early_min": early_min,
            "shift": sh["name"] if sh else "-",
            "status": status,
        })
    return out

def compute_range(day_from, day_to):
    """Aggregate day-by-day stats for a date range (inclusive)."""
    out = {}
    d0 = date.fromisoformat(day_from)
    d1 = date.fromisoformat(day_to)
    if d1 < d0:
        d0, d1 = d1, d0
    days = (d1 - d0).days + 1
    days = clamp(days, 1, 92)
    for i in range(days):
        d = (d0 + timedelta(days=i)).isoformat()
        rows = compute_day(d)
        out[d] = {
            "present": sum(1 for r in rows if r["status"] in ("present", "late")),
            "late": sum(1 for r in rows if r["status"] == "late"),
            "halfday": sum(1 for r in rows if r["status"] == "half-day"),
            "absent": sum(1 for r in rows if r["status"] == "absent"),
            "holiday": sum(1 for r in rows if r["status"] == "holiday"),
            "weekend": sum(1 for r in rows if r["status"] == "weekend"),
            "punches": DBH.q("SELECT COUNT(*) c FROM attendance WHERE ts LIKE ?",
                             (d + " %",), one=True)["c"],
        }
    return out

def month_matrix(year, month):
    """Calendar matrix for Reports tab: per-day per-person status codes."""
    first = date(year, month, 1)
    nxt = date(year + (month // 12), (month % 12) + 1, 1)
    ndays = (nxt - first).days
    persons = DBH.q("SELECT id,user_id,name FROM persons WHERE active=1 "
                    "ORDER BY name LIMIT 200")
    codes = {}
    per_day = {}
    for p in persons:
        codes[p["user_id"]] = {"name": p["name"],
                               "days": [""] * (ndays + 1)}
    for d in range(1, ndays + 1):
        day = date(year, month, d).isoformat()
        for r in compute_day(day):
            slot = codes.get(r["user_id"])
            if not slot:
                continue
            c = {"present": "P", "late": "L", "half-day": "H",
                 "absent": "A", "holiday": "V", "weekend": "W"}.get(
                     r["status"], ".")
            slot["days"][d] = c
        per_day[d] = None
    return {"days": ndays, "rows": codes}

# ============================================================
#  CSV export (stdlib io)
# ============================================================
def csv_bytes(header, rows):
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(header)
    for r in rows:
        w.writerow(r)
    return buf.getvalue().encode("utf-8-sig")

# ============================================================
#  Hub control - autostart / service / restart / tray (v2.0.0)
#  The AdvPrint-Pro controller layer, ported for attendance.
# ============================================================

def hub_dir():
    return os.path.dirname(os.path.abspath(__file__))


def launcher_exe():
    """Windows: prefer a sibling AdvAttendance.exe (renamed pythonw.exe) so
    Task Manager shows 'AdvAttendance' instead of 'pythonw'. Non-Windows:
    the current interpreter."""
    if IS_WIN:
        cand = os.path.join(os.path.dirname(sys.executable),
                            "AdvAttendance.exe")
        if os.path.isfile(cand):
            return cand
    return sys.executable


def hub_icon_path():
    cand = os.path.join(hub_dir(), "advattendance.ico")
    return cand if os.path.isfile(cand) else ""


def console_url(with_token=True):
    """THE ONE UI url; ?token=<bootstrap> auto-logs the owner in."""
    port = int(CONFIG.get("port", DEFAULT_PORT))
    url = "http://127.0.0.1:%d/ui" % port
    if with_token:
        tok = str(CONFIG.get("token") or "")
        if tok:
            url += "?token=" + quote(tok)
    return url


# ------------------------------------------------------------
#  Auto-start at logon (visible, user-controllable)
# ------------------------------------------------------------
# Windows autostart is a NORMAL STARTUP-APP SHORTCUT
# ("shell:startup\AdvAttendance.lnk"), NOT a hidden scheduled task.
# Startup-folder apps appear in Task Manager -> "Startup apps" with
# name + icon, so the user can Enable/Disable them with one click.
# The tray menu, the console Settings tab and /api/autostart below all
# toggle the SAME shortcut. Linux uses the XDG autostart entry.

def autostart_path():
    """File that controls 'start at logon' (None = unsupported platform)."""
    if IS_WIN:
        base = os.environ.get("APPDATA") or os.path.join(
            os.path.expanduser("~"), "AppData", "Roaming")
        return os.path.join(base, "Microsoft", "Windows", "Start Menu",
                            "Programs", "Startup", "AdvAttendance.lnk")
    if sys.platform.startswith("linux"):
        cfg = os.environ.get("XDG_CONFIG_HOME") or os.path.join(
            os.path.expanduser("~"), ".config")
        return os.path.join(cfg, "autostart", "advattendance.desktop")
    return None


def autostart_enabled():
    p = autostart_path()
    return bool(p) and os.path.isfile(p)


def autostart_set(enable):
    """Enable/disable the logon autostart. Returns the resulting state."""
    p = autostart_path()
    if not p:
        return False
    try:
        if IS_WIN:
            if enable:
                os.makedirs(os.path.dirname(p), exist_ok=True)
                lnk = p.replace("'", "''")
                exe = launcher_exe().replace("'", "''")
                hubpy = os.path.join(hub_dir(), "advattendance.py").replace(
                    "'", "''")
                ico = (hub_icon_path() or "").replace("'", "''")
                wd = hub_dir().replace("'", "''")
                ps = ("$w=New-Object -ComObject WScript.Shell;"
                      "$s=$w.CreateShortcut('{lnk}');"
                      "$s.TargetPath='{exe}';"
                      "$s.Arguments='\"{hubpy}\" serve';"
                      "$s.IconLocation='{ico},0';"
                      "$s.WorkingDirectory='{wd}';"
                      "$s.Description='AdvAttendance biometric hub';"
                      "$s.Save()").format(lnk=lnk, exe=exe, hubpy=hubpy,
                                          ico=ico, wd=wd)
                r = subprocess.run(
                    ["powershell", "-NoProfile", "-ExecutionPolicy",
                     "Bypass", "-Command", ps],
                    creationflags=HIDE, stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL, timeout=30)
                ok = (r.returncode == 0 and os.path.isfile(p))
                log("[AUTOSTART] %s (%s)" %
                    ("enabled - Startup shortcut created" if ok
                     else "FAILED to create Startup shortcut", p))
                return ok
            if os.path.isfile(p):
                os.remove(p)
            log("[AUTOSTART] disabled - Startup shortcut removed")
            return False
        # Linux: XDG autostart desktop entry
        if enable:
            os.makedirs(os.path.dirname(p), exist_ok=True)
            exe = launcher_exe()
            ico = os.path.join(hub_dir(), "advattendance.ico")
            with open(p, "w", encoding="utf-8") as f:
                f.write("[Desktop Entry]\nType=Application\n"
                        "Name=AdvAttendance\n"
                        "Comment=Biometric attendance hub (localhost:%d)\n"
                        "Exec=%s %s serve\n"
                        % (int(CONFIG.get("port", DEFAULT_PORT)), exe,
                           os.path.join(hub_dir(), "advattendance.py")))
                if os.path.isfile(ico):
                    f.write("Icon=%s\n" % ico)
                f.write("Terminal=false\nCategories=Utility;\n")
            log("[AUTOSTART] enabled - XDG autostart entry written (%s)" % p)
            return os.path.isfile(p)
        if os.path.isfile(p):
            os.remove(p)
        log("[AUTOSTART] disabled - XDG autostart entry removed")
        return False
    except Exception as e:
        log("[AUTOSTART] error: %s" % e)
        return autostart_enabled()


# ------------------------------------------------------------
#  Restart hub - clean self-relaunch (the AdvPrint v2.8 pattern)
# ------------------------------------------------------------
def _relaunch_process():
    try:
        exe = launcher_exe()
        base = hub_dir()
        script = os.path.join(base, "advattendance.py")
        env = dict(os.environ)
        env["ADVATT_RESTART"] = "1"
        if IS_WIN:
            DETACHED = 0x00000008 | 0x00000200   # DETACHED_PROCESS | NEW_GROUP
            si = subprocess.STARTUPINFO()
            try:
                si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
            except AttributeError:
                pass
            subprocess.Popen([exe, script, "serve"], cwd=base, env=env,
                             creationflags=DETACHED, startupinfo=si,
                             stdin=subprocess.DEVNULL,
                             stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL)
        else:
            subprocess.Popen([sys.executable, script, "serve"], cwd=base,
                             env=env, stdin=subprocess.DEVNULL,
                             stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL,
                             start_new_session=True)
        log("[RESTART] new hub process launched - this process exits now")
        return True
    except Exception as e:
        log("[RESTART] FAILED to launch the new hub process: %s" % e)
        return False


def _restart_and_exit():
    """Launch the replacement hub, then leave. If the launch FAILS this
    process stays alive - a restart must never take attendance down."""
    if _relaunch_process():
        threading.Timer(1.0, os._exit, args=(0,)).start()
    else:
        log("[RESTART] keeping THIS process alive - the new hub could not "
            "be started (check hub.log)")


# ------------------------------------------------------------
#  Optional headless Windows service (services.msc)
# ------------------------------------------------------------
def service_state():
    """(Windows) state of the optional AdvAttendance service via sc.exe."""
    state = {"installed": False, "running": False, "state": "not installed"}
    if not IS_WIN:
        state["state"] = "unavailable (not Windows)"
        return state
    try:
        r = subprocess.run(["sc", "query", SERVICE_NAME],
                           capture_output=True, text=True, timeout=6,
                           creationflags=HIDE)
        out = (r.stdout or "") + (r.stderr or "")
        if r.returncode == 1060 or "STATE" not in out.upper():
            return state
        state["installed"] = True
        for line in out.splitlines():
            if "STATE" in line:
                s = line.split()[-1].strip().upper()
                state["state"] = s.lower().replace("_", " ")
                state["running"] = s == "RUNNING"
                break
        else:
            state["state"] = "installed"
    except Exception:
        state = {"installed": False, "running": False, "state": "unknown"}
    return state


def cmd_service(action):
    """CLI: python advattendance.py service-install | service-remove |
    service-status.  install/remove elevate via UAC and run sc.exe."""
    if not IS_WIN:
        print("Windows services are only available on Windows.")
        print("On Linux use the Startup/autostart entry or systemd instead:")
        print("  python advattendance.py autorun on")
        return 1
    if action == "status":
        st = service_state()
        print("Windows service '%s': %s" % (SERVICE_NAME, st["state"]))
        if st["installed"]:
            print("Manage it in services.msc (name: %s)." % SERVICE_NAME)
        else:
            print("Install it with:  python advattendance.py service-install")
            print("(a UAC prompt will appear - admin approval needed once)")
        return 0
    py_exe = os.path.join(os.path.dirname(sys.executable), "python.exe")
    if not os.path.isfile(py_exe):
        py_exe = sys.executable
    script = os.path.join(hub_dir(), "service_main.py")
    if action == "install":
        lines = [
            'sc create %s binPath= "\\"%s\\" \\"%s\\"" start= auto '
            'DisplayName= "%s"' % (SERVICE_NAME, py_exe, script,
                                   SERVICE_DISPLAYNAME),
            'sc description %s "AdvAttendance biometric attendance hub '
            '(Bit Dream IT) - manage in services.msc"' % SERVICE_NAME,
            'sc failure %s reset= 86400 actions= restart/5000/'
            'restart/5000/restart/60000' % SERVICE_NAME,
            "sc start %s" % SERVICE_NAME,
        ]
    else:
        lines = ["sc stop %s" % SERVICE_NAME,
                 "sc delete %s" % SERVICE_NAME]
    lines.append("exit /b 0")
    bat = os.path.join(DATA_DIR, "service-%s.bat" %
                       ("install" if action == "install" else "remove"))
    try:
        os.makedirs(DATA_DIR, exist_ok=True)
        with open(bat, "w", encoding="ascii", errors="replace",
                  newline="\r\n") as f:
            f.write("\r\n".join(lines))
        # self-elevate via PowerShell Start-Process -Verb RunAs (UAC)
        ps = ("Start-Process -FilePath '%s' -ArgumentList '/c \"%s\"' "
              "-Verb RunAs -Wait" % ("cmd.exe", bat))
        r = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy",
                            "Bypass", "-Command", ps],
                           creationflags=HIDE, timeout=120)
        st = service_state()
        print("[OK] service %s requested - services.msc now reports: %s"
              % (action, st["state"]))
        return 0
    except Exception as e:
        print("[X] service %s failed: %s" % (action, e))
        return 1


# ------------------------------------------------------------
#  Tray icon (Windows) - the hub's identity next to the clock
# ------------------------------------------------------------
def _start_tray():
    """Windows tray icon with the control menu. 100% optional: any
    failure just means no tray icon - attendance keeps working."""
    if not IS_WIN:
        return

    def _open_console():
        webbrowser.open(console_url(with_token=True))

    def _auto_toggle():
        newv = not autostart_enabled()
        return autostart_set(newv)

    def _restart():
        audit("tray", "hub.restart", detail="restart from the tray menu")
        log("[RESTART] restart requested from the tray menu")
        threading.Timer(0.4, _restart_and_exit).start()

    def _exit():
        log("AdvAttendance stopped from the tray icon menu")
        threading.Timer(0.5, os._exit, args=(0,)).start()

    try:
        import tray_windows
    except Exception as e:
        log("tray icon unavailable (%s) - attendance still works" % e)
        return
    tray_windows.start(
        icon=hub_icon_path(),
        tooltip="AdvAttendance v%s - running on http://127.0.0.1:%d"
                % (VERSION, int(CONFIG.get("port", DEFAULT_PORT))),
        callbacks={
            "on_open": _open_console,
            "on_console": _open_console,
            "is_autostart": autostart_enabled,
            "on_autostart_toggle": _auto_toggle,
            "on_restart": _restart,
            "on_exit": _exit,
        },
        logf=log)
    log("[TRAY] icon active next to the clock - right-click it for the"
        " control menu (Open Console / Restart hub / Start at logon /"
        " Exit); double-click opens THE ONE UI console.")

# ============================================================
#  HTTP hub - ONE handler, explicit routing, token/key auth
# ============================================================
CONSOLE_PATH = os.path.join(APP_DIR, "console.html")
_console_cache = {"mtime": 0, "bytes": b""}

def console_bytes():
    try:
        mtime = os.path.getmtime(CONSOLE_PATH)
        if mtime != _console_cache["mtime"]:
            with open(CONSOLE_PATH, "rb") as fh:
                _console_cache["bytes"] = fh.read()
            _console_cache["mtime"] = mtime
        return _console_cache["bytes"]
    except Exception:
        return ("<h1>console.html missing next to advattendance.py</h1>"
                ).encode()

# API templates for the Sync tab (Connect ANY software)
API_TEMPLATES = [
    {
        "id": "generic-json",
        "title": "Generic JSON (recommended)",
        "desc": "Any language that can POST JSON. One punch per call.",
        "curl": "curl -X POST http://127.0.0.1:9236/api/punch "
                "-H \"X-API-Key: KEY\" -H \"Content-Type: application/json\" "
                "-d '{\"user_id\":\"1001\",\"ts\":\"2026-01-15 08:32:00\","
                "\"punch\":0,\"device\":\"Main Gate\"}'",
    },
    {
        "id": "school-erp",
        "title": "School ERP / student systems",
        "desc": "Field names many school ERPs expect (User_id / Time / Status). "
                "AdvAttendance maps them automatically.",
        "curl": "curl -X POST http://127.0.0.1:9236/api/punch "
                "-H \"X-API-Key: KEY\" -H \"Content-Type: application/json\" "
                "-d '{\"User_id\":\"1001\",\"Time\":\"2026-01-15 08:32:00\","
                "\"Status\":0}'",
    },
    {
        "id": "batch",
        "title": "Batch import (CSV / bulk)",
        "desc": "Push many punches in one call - evening sync jobs.",
        "curl": "curl -X POST http://127.0.0.1:9236/api/punch/batch "
                "-H \"X-API-Key: KEY\" -H \"Content-Type: application/json\" "
                "-d '{\"records\":[{\"user_id\":\"1001\",\"ts\":\"2026-01-15 "
                "08:32:00\"},{\"user_id\":\"1002\",\"ts\":\"2026-01-15 "
                "08:40:00\"}]}'",
    },
    {
        "id": "pull",
        "title": "Pull (your software fetches)",
        "desc": "Your system pulls today's punches on its own schedule.",
        "curl": "curl \"http://127.0.0.1:9236/api/logs?from=2026-01-15&to="
                "2026-01-15\" -H \"X-API-Key: KEY\"",
    },
    {
        "id": "webhook",
        "title": "Webhook out (we push to you)",
        "desc": "Register a URL and AdvAttendance POSTs every punch with an "
                "HMAC signature header.",
        "curl": "Console > Sync > Webhooks: add your receiver URL "
                "(signature header: X-AdvAttendance-Signature: sha256=...)",
    },
]

class Handler(BaseHTTPRequestHandler):
    server_version = "AdvAttendance/" + VERSION
    protocol_version = "HTTP/1.1"

    # -- plumbing ------------------------------------------
    def log_message(self, fmt, *args):
        pass  # keep the console window clean

    def _send(self, status, ctype, body, extra=None):
        try:
            self.send_response(status)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("Referrer-Policy", "no-referrer")
            self.send_header("X-Content-Type-Options", "nosniff")
            for k, v in (extra or {}).items():
                self.send_header(k, v)
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def _json(self, obj, status=200, extra=None):
        s, ct, b = ejson(obj, status)
        self._send(status, ct, b, extra)

    def _body(self, silent=False):
        n = int(self.headers.get("Content-Length") or 0)
        if n <= 0:
            return {}
        if n > MAX_BODY:
            if silent:
                return {}
            raise IOError("body too large")
        raw = self.rfile.read(n)
        try:
            ctype = (self.headers.get("Content-Type") or "").lower()
            if "json" in ctype or (raw[:1] in (b"{", b"[")):
                return json.loads(raw.decode("utf-8", "replace"))
            return {"_raw": raw}
        except (json.JSONDecodeError, UnicodeDecodeError):
            if silent:
                return {}
            raise

    # -- auth ----------------------------------------------
    def _role_from_request(self):
        """Console session cookie/header OR API key. Returns role or None."""
        token = self.headers.get("X-Auth") or ""
        if not token:
            cookie = self.headers.get("Cookie") or ""
            m = re.search(r"advatt_session=([A-Za-z0-9]+)", cookie)
            if m:
                token = m.group(1)
        if token:
            sess = session_get(token)
            if sess:
                return sess["role"], "session"
        key = self.headers.get("X-API-Key") or ""
        if key:
            row = DBH.q("SELECT * FROM api_keys WHERE key=? AND revoked=0",
                        (key,), one=True)
            if row:
                DBH.x("UPDATE api_keys SET last_used=? WHERE id=?",
                      (now_str(), row["id"]))
                # role carries the scopes string: "read,write"
                return (row["scopes"] or "read", "apikey")
        return None

    def _require(self, min_role=ROLE_VIEWER, api_write=False):
        got = self._role_from_request()
        if not got:
            self._json({"error": "auth required"}, 401)
            return None
        role, kind = got
        if kind == "apikey":
            if api_write and "write" not in (role or ""):
                self._json({"error": "API key lacks write scope"}, 403)
                return None
            # machine keys: never reach admin-only endpoints
            if ROLE_RANK.get(min_role, 99) > ROLE_RANK[ROLE_OPERATOR]:
                self._json({"error": "API keys cannot access admin endpoints"},
                           403)
                return None
            return "api"
        if ROLE_RANK.get(role, 0) < ROLE_RANK.get(min_role, 99):
            self._json({"error": "forbidden for role '%s'" % role}, 403)
            return None
        return role

    # -- routing -------------------------------------------
    def do_GET(self):
        self._route("GET")

    def do_POST(self):
        self._route("POST")

    def do_HEAD(self):
        self._route("HEAD")

    def do_OPTIONS(self):
        self._send(204, "text/plain", b"", {
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Headers": "Content-Type, X-API-Key, X-Auth",
            "Access-Control-Allow-Methods": "GET, POST, OPTIONS"})

    def _route(self, method):
        try:
            u = urlparse(self.path)
            path = unquote(u.path)
            qs = parse_qs(u.query)
            if path.startswith("/iclock/"):
                return self._route_iclock(path, method, qs)
            if path == "/health":
                return self._health()
            if path == "/ui" or path == "/ui/" or path == "/console":
                b = console_bytes()
                return self._send(200, "text/html; charset=utf-8", b)
            if path == "/" :
                return self._send(302, "text/plain", b"",
                                  {"Location": "/ui"})
            if not path.startswith("/api/"):
                return self._json({"error": "not found"}, 404)
            if method == "GET":
                return self._api_get(path, qs)
            if method == "POST":
                return self._api_post(path, qs)
            return self._json({"error": "method"}, 405)
        except (BrokenPipeError, ConnectionResetError):
            pass
        except json.JSONDecodeError:
            return self._json({"error": "bad JSON body"}, 400)
        except Exception as e:
            log("route error: %s %s -> %r" % (method, self.path, e))
            return self._json({"error": "internal", "detail": str(e)[:200]}, 500)

    # -- /health -------------------------------------------
    def _health(self):
        uptime = int(time.time() - START_TIME)
        devs = DBH.q("SELECT COUNT(*) c FROM devices WHERE status='online'",
                     one=True)["c"] if DBH else 0
        self._json({
            "app": APP, "version": VERSION, "status": "ok",
            "uptime_sec": uptime, "devices_online": devs,
            "data_dir": DATA_DIR,
            "console": "/ui",
            "autostart": autostart_enabled(),
            "autostart_path": autostart_path() or "",
            "service": service_state().get("state", "n/a"),
            "port": int(CONFIG.get("port", DEFAULT_PORT)),
        })

    # ======================================================
    #  GET api
    # ======================================================
    def _api_get(self, path, qs):
        p = path[4:]  # strip /api
        if p == "/whoami":
            got = self._role_from_request()
            if not got:
                return self._json({"auth": False})
            role, kind = got
            return self._json({"auth": True, "role": role, "kind": kind})

        if p == "/bootstrap":
            # pre-login info: nothing sensitive
            theme = CONFIG.get("theme", "navy")
            return self._json({"app": APP, "version": VERSION, "theme": theme})

        role = self._require()
        if role is None:
            return

        if p == "/dashboard":
            return self._api_dashboard(qs)
        if p == "/devices":
            devs = [dict(r) for r in DBH.q("SELECT * FROM devices ORDER BY id")]
            for d in devs:
                d["logs_today"] = DBH.q(
                    "SELECT COUNT(*) c FROM attendance WHERE device_id=? "
                    "AND ts LIKE ?", (d["id"], today_str() + " %"), one=True)["c"]
            return self._json({"devices": devs})
        if p == "/persons":
            return self._api_persons(qs)
        if p == "/categories":
            return self._json({"categories": [dict(r) for r in
                              DBH.q("SELECT * FROM categories ORDER BY id")]})
        if p == "/logs":
            return self._api_logs(qs)
        if p == "/report/daily":
            return self._api_report_daily(qs)
        if p == "/report/range":
            return self._api_report_range(qs)
        if p == "/report/month":
            return self._api_report_month(qs)
        if p == "/shifts":
            return self._json({"shifts": [dict(r) for r in
                              DBH.q("SELECT * FROM shifts ORDER BY id")]})
        if p == "/holidays":
            return self._json({"holidays": [dict(r) for r in
                              DBH.q("SELECT * FROM holidays ORDER BY day")]})
        if p == "/shift-assign":
            rows = DBH.q("SELECT person_row, shift_id FROM shift_assign")
            return self._json({"assign": {str(r["person_row"]): r["shift_id"]
                                          for r in rows}})
        if p == "/auth-users":
            if self._require(ROLE_ADMIN) is None:
                return
            rows = [dict(r) for r in DBH.q(
                "SELECT id,username,role,full_name,last_login,created "
                "FROM auth_users ORDER BY id")]
            return self._json({"users": rows})
        if p == "/apikeys":
            if self._require(ROLE_ADMIN) is None:
                return
            keys = [dict(r) for r in DBH.q(
                "SELECT id,name,key,scopes,created,last_used,revoked "
                "FROM api_keys ORDER BY id")]
            return self._json({"keys": keys})
        if p == "/webhooks":
            if self._require(ROLE_ADMIN) is None:
                return
            return self._json({"webhooks": [dict(r) for r in
                              DBH.q("SELECT * FROM webhooks ORDER BY id")]})
        if p == "/sync-log":
            if self._require(ROLE_ADMIN) is None:
                return
            n = clamp(int(qs.get("n", ["80"])[0]), 1, 500)
            return self._json({"log": [dict(r) for r in DBH.q(
                "SELECT * FROM sync_log ORDER BY id DESC LIMIT ?", (n,))]})
        if p == "/templates":
            return self._json({"templates": API_TEMPLATES,
                               "base_url": "http://127.0.0.1:%d" %
                               int(CONFIG.get("port", DEFAULT_PORT)),
                               "push_url": "http://<this-pc-ip>:%d/iclock/cdata" %
                               int(CONFIG.get("port", DEFAULT_PORT))})
        if p == "/settings":
            return self._json({"settings": {r["k"]: r["v"] for r in
                              DBH.q("SELECT * FROM settings")},
                               "config": {"port": CONFIG.get("port"),
                                          "theme": CONFIG.get("theme"),
                                          "lan_enabled": CONFIG.get("lan_enabled"),
                                          "webhook_secret":
                                          CONFIG.get("webhook_secret"),
                                          "data_dir_hint": DATA_DIR,
                                          "version": VERSION}})
        if p == "/audit":
            if self._require(ROLE_ADMIN) is None:
                return
            n = clamp(int(qs.get("n", ["100"])[0]), 1, 500)
            return self._json({"audit": [dict(r) for r in DBH.q(
                "SELECT * FROM audit ORDER BY id DESC LIMIT ?", (n,))]})
        if p == "/logs-hub":
            if self._require(ROLE_ADMIN) is None:
                return
            with _log_lock:
                return self._json({"lines": list(LOG_RING[-200:])})
        if p == "/export/attendance":
            return self._api_export(qs)
        if p == "/export/persons":
            rows = DBH.q(
                "SELECT p.user_id,p.name,c.name cat,p.department,p.designation,"
                "p.phone,p.email,p.card_no,p.pin_code,p.fp_enrolled,"
                "p.face_enrolled,p.active,p.created FROM persons p "
                "LEFT JOIN categories c ON c.id=p.category_id ORDER BY p.id")
            b = csv_bytes(["user_id", "name", "category", "department",
                           "designation", "phone", "email", "card_no",
                           "pin_code", "fp", "face", "active", "created"],
                          [[r[k] for k in r.keys()] for r in rows])
            return self._send(200, "text/csv; charset=utf-8", b,
                              {"Content-Disposition":
                               'attachment; filename="persons.csv"'})
        if p == "/doctor":
            if self._require(ROLE_ADMIN) is None:
                return
            return self._json(run_doctor())
        if p == "/autostart":
            return self._json({"enabled": autostart_enabled(),
                               "path": autostart_path() or "",
                               "supported": autostart_path() is not None,
                               "hint": "POST /api/autostart {\"enabled\":true|false}"
                                       " (admin)"})
        if p == "/service":
            if self._require(ROLE_ADMIN) is None:
                return
            return self._json({"service": service_state()})
        return self._json({"error": "unknown GET %s" % path}, 404)

    # ======================================================
    #  POST api
    # ======================================================
    def _api_post(self, path, qs):
        p = path[4:]
        if p == "/login":
            return self._api_login()
        if p == "/logout":
            token = self.headers.get("X-Auth") or ""
            m = re.search(r"advatt_session=([A-Za-z0-9]+)",
                          self.headers.get("Cookie") or "")
            if m:
                token = m.group(1)
            session_drop(token)
            return self._json({"ok": True})
        if p == "/session-exchange":
            # loopback-ONLY bootstrap-token -> admin session. Used by the
            # tray "Open Console", gui_app and tool.py dashboard so the
            # owner never re-types admin/admin123 after every open
            # (the AdvPrint ?token= pattern, adapted to sessions).
            ip = self.client_address[0]
            if ip not in ("127.0.0.1", "::1", "::ffff:127.0.0.1"):
                return self._json({"error": "loopback only"}, 403)
            tok = str((self._body(silent=True) or {}).get("token") or "")
            good = hmac.compare_digest(tok, str(CONFIG.get("token") or ""))
            if not good:
                return self._json({"error": "bad bootstrap token"}, 403)
            t = session_create("admin", ROLE_ADMIN, ua="local-exchange")
            audit("local", "session.exchange", "tray/gui/tool auto-login")
            return self._json({"ok": True, "token": t,
                               "role": ROLE_ADMIN, "username": "admin"})
        # everything below needs auth; punch/batch accept API keys
        if p in ("/punch", "/punch/batch"):
            return self._api_punch(p)
        role = self._require(ROLE_OPERATOR)
        if role is None:
            return
        body = self._body() if p not in ("/webhook-test",) else {}
        if p == "/persons/save":
            return self._api_person_save(body)
        if p == "/persons/delete":
            try:
                pid = int(body.get("id") or 0)
            except (TypeError, ValueError):
                pid = 0
            if pid <= 0:
                return self._json({"error": "id required"}, 400)
            row = DBH.q("SELECT user_id FROM persons WHERE id=?", (pid,), one=True)
            DBH.x("DELETE FROM persons WHERE id=?", (pid,))
            DBH.x("DELETE FROM shift_assign WHERE person_row=?", (pid,))
            audit(role, "person.delete", row["user_id"] if row else pid)
            return self._json({"ok": True})
        if p == "/categories/save":
            name = str(body.get("name", "")).strip()
            if not name:
                return self._json({"error": "name required"}, 400)
            if body.get("id"):
                DBH.x("UPDATE categories SET name=?, color=? WHERE id=?",
                      (name, body.get("color", "#1d4ed8"), int(body["id"])))
            else:
                DBH.x("INSERT INTO categories(name,color) VALUES(?,?)",
                      (name, body.get("color", "#1d4ed8")))
            audit(role, "category.save", name)
            return self._json({"ok": True})
        if p == "/devices/save":
            return self._api_device_save(body, role)
        if p == "/devices/delete":
            DBH.x("DELETE FROM devices WHERE id=?", (int(body.get("id", 0)),))
            audit(role, "device.delete", str(body.get("id")))
            return self._json({"ok": True})
        if p == "/devices/action":
            return self._api_device_action(body, role)
        if p == "/shifts/save":
            sid = body.get("id")
            vals = (body.get("name", "").strip(),
                    body.get("start", "09:00"), body.get("end", "17:00"),
                    int(body.get("grace_min", 10)),
                    int(body.get("early_out_min", 10)),
                    int(body.get("halfday_after_min", 120)),
                    float(body.get("work_hours", 8.0)),
                    int(body.get("cross_midnight", 0)),
                    body.get("color", "#1d4ed8"))
            if sid:
                DBH.x("UPDATE shifts SET name=?,start=?,end=?,grace_min=?,"
                      "early_out_min=?,halfday_after_min=?,work_hours=?,"
                      "cross_midnight=?,color=? WHERE id=?", vals + (sid,))
            else:
                DBH.x("INSERT INTO shifts(name,start,end,grace_min,early_out_min,"
                      "halfday_after_min,work_hours,cross_midnight,color) "
                      "VALUES(?,?,?,?,?,?,?,?,?)", vals)
            audit(role, "shift.save", vals[0])
            return self._json({"ok": True})
        if p == "/shifts/delete":
            DBH.x("DELETE FROM shifts WHERE id=?", (int(body.get("id", 0)),))
            return self._json({"ok": True})
        if p == "/shift-assign":
            pid = int(body.get("person_id", 0))
            sid = body.get("shift_id")
            if sid in (None, "", 0):
                DBH.x("DELETE FROM shift_assign WHERE person_row=?", (pid,))
            else:
                DBH.x("INSERT INTO shift_assign(person_row,shift_id) VALUES(?,?) "
                      "ON CONFLICT(person_row) DO UPDATE SET shift_id=excluded.shift_id",
                      (pid, int(sid)))
            return self._json({"ok": True})
        if p == "/holidays/save":
            day = str(body.get("day", "")).strip()
            if not re.match(r"\d{4}-\d{2}-\d{2}$", day):
                return self._json({"error": "day must be YYYY-MM-DD"}, 400)
            DBH.x("INSERT INTO holidays(day,name,recurring) VALUES(?,?,?) "
                  "ON CONFLICT(day) DO UPDATE SET name=excluded.name,"
                  "recurring=excluded.recurring",
                  (day, body.get("name", ""), int(body.get("recurring", 0))))
            return self._json({"ok": True})
        if p == "/holidays/delete":
            DBH.x("DELETE FROM holidays WHERE day=?", (body.get("day", ""),))
            return self._json({"ok": True})
        if p == "/settings/save":
            for k, v in (body or {}).items():
                if k in ("weekend_days",):
                    v = json.dumps(v if isinstance(v, list) else [])
                if k in ("simulator_enabled", "auto_absent"):
                    v = "1" if v in ("1", True, "true", "on") else "0"
                set_setting(k, v)
            if "theme" in body:
                CONFIG.set("theme", body["theme"])
            if "lan_enabled" in body:
                CONFIG.set("lan_enabled", 1 if body["lan_enabled"] else 0)
            audit(role, "settings.save", ",".join((body or {}).keys()))
            return self._json({"ok": True})
        # ---- machine control (admin): autostart / restart / service ----
        if p == "/autostart":
            if self._require(ROLE_ADMIN) is None:
                return
            enable = body.get("enabled")
            if enable is None:
                enable = str(body.get("state", "")).lower() in (
                    "1", "true", "on", "yes")
            state = autostart_set(bool(enable))
            audit(role, "autostart.%s" % ("on" if state else "off"),
                  autostart_path() or "")
            return self._json({"ok": True, "enabled": bool(state),
                               "path": autostart_path() or ""})
        if p == "/restart":
            if self._require(ROLE_ADMIN) is None:
                return
            audit(role, "hub.restart", "restart via console/API")
            log("[RESTART] restart requested via HTTP - relaunching")
            threading.Timer(0.4, _restart_and_exit).start()
            return self._json({"ok": True, "message":
                               "hub restarting - the page reconnects"
                               " automatically in a few seconds"})
        if p in ("/service/install", "/service/remove"):
            if self._require(ROLE_ADMIN) is None:
                return
            action = "install" if p.endswith("install") else "remove"
            # thread: the UAC prompt can stay open for a while and the
            # HTTP handler must never block behind it
            threading.Thread(target=cmd_service, args=(action,),
                             daemon=True, name="advatt-service").start()
            audit(role, "service.%s" % action)
            return self._json({"ok": True, "message":
                               "Windows service %s requested - approve the"
                               " UAC prompt, then check services.msc"
                               % action})
        if p == "/apikeys/create":
            if self._require(ROLE_ADMIN) is None:
                return
            name = str(body.get("name", "")).strip() or "unnamed key"
            key = "advatt_" + secrets.token_hex(20)
            scopes = body.get("scopes", "read,write")
            DBH.x("INSERT INTO api_keys(name,key,scopes,created) VALUES(?,?,?,?)",
                  (name, key, scopes, now_str()))
            audit(role, "apikey.create", name)
            return self._json({"ok": True, "key": key})
        if p == "/apikeys/revoke":
            if self._require(ROLE_ADMIN) is None:
                return
            DBH.x("UPDATE api_keys SET revoked=1 WHERE id=?", (int(body.get("id", 0)),))
            audit(role, "apikey.revoke", str(body.get("id")))
            return self._json({"ok": True})
        if p == "/apikeys/delete":
            if self._require(ROLE_ADMIN) is None:
                return
            DBH.x("DELETE FROM api_keys WHERE id=?", (int(body.get("id", 0)),))
            return self._json({"ok": True})
        if p == "/webhooks/save":
            if self._require(ROLE_ADMIN) is None:
                return
            wid = body.get("id")
            if wid:
                DBH.x("UPDATE webhooks SET name=?,url=?,secret=?,events=?,"
                      "enabled=? WHERE id=?",
                      (body.get("name", ""), body.get("url"),
                       body.get("secret", ""), body.get("events", "punch"),
                       1 if body.get("enabled", 1) else 0, wid))
            else:
                DBH.x("INSERT INTO webhooks(name,url,secret,events,enabled) "
                      "VALUES(?,?,?,?,?)",
                      (body.get("name", ""), body.get("url"),
                       body.get("secret", ""), body.get("events", "punch"),
                       1 if body.get("enabled", 1) else 0))
            audit(role, "webhook.save", body.get("url", ""))
            return self._json({"ok": True})
        if p == "/webhooks/delete":
            if self._require(ROLE_ADMIN) is None:
                return
            DBH.x("DELETE FROM webhooks WHERE id=?", (int(body.get("id", 0)),))
            return self._json({"ok": True})
        if p == "/webhook-test":
            if self._require(ROLE_ADMIN) is None:
                return
            fire_webhooks(1)
            return self._json({"ok": True, "detail": "test punch payload sent"})
        if p == "/users/save":
            if self._require(ROLE_ADMIN) is None:
                return
            return self._api_authuser_save(body, role)
        if p == "/import/csv":
            return self._api_import_csv(body, role)
        return self._json({"error": "unknown POST %s" % path}, 404)

    # ======================================================
    #  login / logout
    # ======================================================
    def _api_login(self):
        ip = self.client_address[0]
        if ip_locked(ip):
            return self._json({"error": "too many attempts - locked %ds"
                               % LOCKOUT_SEC}, 429)
        body = self._body()
        username = str(body.get("username", "")).strip()
        pw = str(body.get("password", ""))
        row = DBH.q("SELECT * FROM auth_users WHERE username=?",
                    (username,), one=True)
        if not row or not check_pw(pw, row["pw_hash"]):
            fail_ip(ip)
            audit(username or "?", "login.fail", ip)
            return self._json({"error": "wrong username or password"}, 401)
        ok_ip(ip)
        token = session_create(row["id"], row["role"],
                               self.headers.get("User-Agent", ""))
        DBH.x("UPDATE auth_users SET last_login=? WHERE id=?", (now_str(), row["id"]))
        audit(username, "login.ok", ip)
        return self._json({"ok": True, "token": token,
                           "role": row["role"],
                           "full_name": row["full_name"] or username,
                           "username": username})

    # ======================================================
    #  punch (THE universal API - any software connects here)
    # ======================================================
    def _api_punch(self, p):
        got = self._role_from_request()
        if not got:
            return self._json({"error": "auth required - pass X-API-Key"},
                              401)
        role, kind = got
        if kind == "apikey" and "write" not in (role or ""):
            return self._json({"error": "API key lacks write scope"}, 403)
        body = self._body()
        records = body.get("records") if isinstance(body.get("records"), list) \
            else [body]
        out = []
        for rec in records[:5000]:
            uid = str(rec.get("user_id", rec.get("User_id",
                    rec.get("pin", "")) or "")).strip()
            ts = str(rec.get("ts", rec.get("Time", rec.get("time",
                     rec.get("timestamp", ""))) or "")).strip()
            if ts and "T" in ts:
                ts = ts.replace("T", " ")[:19]
            if not ts:
                ts = now_str()
            punch = int(rec.get("punch", rec.get("Status", rec.get("Punch", 0))) or 0)
            if punch in (0, 1):
                pass
            else:
                punch = 0
            device_name = str(rec.get("device", rec.get("serial",
                              rec.get("SN", "")) or "")).strip()
            dev = None
            if device_name:
                dev = DBH.q("SELECT id FROM devices WHERE name=? OR sn=?",
                            (device_name, device_name), one=True)
            dev_id = dev["id"] if dev else None
            ins = ingest_records([{"user_id": uid, "ts": ts,
                                   "punch": punch,
                                   "status": int(rec.get("status", 0) or 0),
                                   "raw": "api"}],
                                 dev_id, source="api", actor="api")
            out.append({"user_id": uid, "ts": ts, "punch": punch,
                        "accepted": bool(ins)})
        n_ok = sum(1 for o in out if o["accepted"])
        DBH.x("INSERT INTO sync_log(at,direction,endpoint,ok,status_code,detail) "
              "VALUES(?,?,?,?,?,?)",
              (now_str(), "in", "POST /api/punch", 1, 200,
               "%d accepted / %d total" % (n_ok, len(out))))
        if kind == "apikey":
            audit("api-key", "punch", "%d records" % len(out))
        return self._json({"ok": True, "accepted": n_ok, "total": len(out),
                           "records": out})

    # ======================================================
    #  persons CRUD
    # ======================================================
    def _api_persons(self, qs):
        cat = qs.get("category", [""])[0]
        search = qs.get("q", [""])[0].strip()
        sql = ("SELECT p.*, c.name cat_name, c.color cat_color "
               "FROM persons p LEFT JOIN categories c ON c.id=p.category_id "
               "WHERE 1=1")
        args = []
        if cat:
            sql += " AND p.category_id=?"
            args.append(int(cat))
        if search:
            sql += " AND (p.name LIKE ? OR p.user_id LIKE ? OR p.card_no LIKE ?)"
            args += ["%" + search + "%"] * 3
        sql += " ORDER BY p.name LIMIT 2000"
        rows = [dict(r) for r in DBH.q(sql, args)]
        for r in rows:
            r.pop("photo", None)
        return self._json({"persons": rows})

    def _api_person_save(self, body):
        pid = body.get("id")
        uid = str(body.get("user_id", "")).strip()
        name = str(body.get("name", "")).strip()
        if not uid or not name:
            return self._json({"error": "user_id and name required"}, 400)
        vals = dict(
            user_id=uid, name=name,
            category_id=body.get("category_id") or None,
            department=body.get("department", ""),
            designation=body.get("designation", ""),
            phone=body.get("phone", ""), email=body.get("email", ""),
            card_no=str(body.get("card_no", "") or "").strip(),
            pin_code=str(body.get("pin_code", "") or "").strip(),
            fp_enrolled=int(body.get("fp_enrolled", 0) or 0),
            face_enrolled=int(body.get("face_enrolled", 0) or 0),
            active=1 if body.get("active", 1) else 0,
            updated=now_str())
        if pid:
            old = DBH.q("SELECT user_id FROM persons WHERE id=?",
                        (pid,), one=True)
            if not old:
                return self._json({"error": "person not found"}, 404)
            if old["user_id"] != uid and DBH.q(
                    "SELECT 1 FROM persons WHERE user_id=?", (uid,), one=True):
                return self._json({"error": "user_id already exists"}, 409)
            DBH.x("UPDATE persons SET user_id=?,name=?,category_id=?,department=?,"
                  "designation=?,phone=?,email=?,card_no=?,pin_code=?,"
                  "fp_enrolled=?,face_enrolled=?,active=?,updated=? WHERE id=?",
                  (vals["user_id"], vals["name"], vals["category_id"],
                   vals["department"], vals["designation"], vals["phone"],
                   vals["email"], vals["card_no"], vals["pin_code"],
                   vals["fp_enrolled"], vals["face_enrolled"], vals["active"],
                   vals["updated"], pid))
        else:
            if DBH.q("SELECT 1 FROM persons WHERE user_id=?", (uid,), one=True):
                return self._json({"error": "user_id already exists"}, 409)
            pid = DBH.x("INSERT INTO persons(user_id,name,category_id,department,"
                        "designation,phone,email,card_no,pin_code,fp_enrolled,"
                        "face_enrolled,active,created,updated) "
                        "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                        (vals["user_id"], vals["name"], vals["category_id"],
                         vals["department"], vals["designation"], vals["phone"],
                         vals["email"], vals["card_no"], vals["pin_code"],
                         vals["fp_enrolled"], vals["face_enrolled"],
                         vals["active"], now_str(), vals["updated"]))
        if body.get("shift_id"):
            DBH.x("INSERT INTO shift_assign(person_row,shift_id) VALUES(?,?) "
                  "ON CONFLICT(person_row) DO UPDATE SET shift_id=excluded.shift_id",
                  (pid, int(body["shift_id"])))
        audit("console", "person.save", uid)
        return self._json({"ok": True, "id": pid})

    # ======================================================
    #  devices
    # ======================================================
    def _api_device_save(self, body, role):
        did = body.get("id")
        vals = dict(
            name=str(body.get("name", "")).strip(),
            sn=str(body.get("sn", "") or "").strip(),
            ip=str(body.get("ip", "") or "").strip(),
            port=int(body.get("port", 4370) or 4370),
            commkey=str(body.get("commkey", "0") or "0"),
            location=str(body.get("location", "") or ""),
            mode=str(body.get("mode", "pull") or "pull"),
            enabled=1 if body.get("enabled", 1) else 0)
        if not vals["name"]:
            return self._json({"error": "name required"}, 400)
        if vals["mode"] not in ("pull", "push", "simulator"):
            vals["mode"] = "pull"
        if did:
            DBH.x("UPDATE devices SET name=?,sn=?,ip=?,port=?,commkey=?,"
                  "location=?,mode=?,enabled=? WHERE id=?",
                  (vals["name"], vals["sn"], vals["ip"], vals["port"],
                   vals["commkey"], vals["location"], vals["mode"],
                   vals["enabled"], did))
        else:
            did = DBH.x("INSERT INTO devices(name,sn,ip,port,commkey,location,"
                        "mode,enabled,status,created) VALUES(?,?,?,?,?,?,?,?,"
                        "'offline',?)",
                        (vals["name"], vals["sn"], vals["ip"], vals["port"],
                         vals["commkey"], vals["location"], vals["mode"],
                         vals["enabled"], now_str()))
        audit(role, "device.save", vals["name"])
        return self._json({"ok": True, "id": did})

    def _api_device_action(self, body, role):
        action = body.get("action", "")
        did = int(body.get("id", 0))
        dev = DBH.q("SELECT * FROM devices WHERE id=?", (did,), one=True)
        if not dev:
            return self._json({"error": "device not found"}, 404)
        if action == "ping":
            if dev["mode"] == "pull":
                r = DEVMAN.pull_device(dev)
                if r["ok"]:
                    DBH.x("UPDATE devices SET status='online',last_seen=?,"
                          "last_error='',sn=COALESCE(NULLIF(?,''),sn),fw=?,"
                          "platform=? WHERE id=?",
                          (now_str(), r.get("sn", ""), r.get("fw", ""),
                           r.get("platform", ""), did))
                    return self._json({"ok": True, "detail":
                                       "connected - %d users, %d records "
                                       "(%d new)" % (r.get("users", 0),
                                                     r.get("records", 0),
                                                     r.get("new", 0))})
                DBH.x("UPDATE devices SET status='error',last_error=? WHERE id=?",
                      (r.get("error", ""), did))
                return self._json({"ok": False, "detail": r.get("error", "")})
            if dev["mode"] == "simulator":
                r = DEVMAN.sim_tick(dev)
                return self._json({"ok": True, "detail":
                                   "simulator tick: %d punches (%d new)"
                                   % (r.get("records", 0), r.get("new", 0))})
            return self._json({"ok": True, "detail": "push mode - device "
                               "contacts this hub on /iclock/cdata"})
        if action == "read-now":
            r = DEVMAN.pull_device(dev)
            return self._json(r)
        if action == "synctime":
            if dev["mode"] != "pull":
                return self._json({"ok": False, "detail": "pull mode only"})
            try:
                zk = ZKDevice(dev["ip"], dev["port"], dev["commkey"], 6)
                zk.connect()
                zk.set_time(datetime.now())
                zk.disconnect()
                return self._json({"ok": True, "detail": "device time synced"})
            except Exception as e:
                return self._json({"ok": False, "detail": str(e)[:200]})
        if action == "restart":
            if dev["mode"] != "pull":
                return self._json({"ok": False, "detail": "pull mode only"})
            try:
                zk = ZKDevice(dev["ip"], dev["port"], dev["commkey"], 6)
                zk.connect()
                zk.restart()
                return self._json({"ok": True, "detail": "restart sent"})
            except Exception as e:
                return self._json({"ok": False, "detail": str(e)[:200]})
        return self._json({"error": "unknown action"}, 400)

    # ======================================================
    #  dashboard / logs / reports
    # ======================================================
    def _api_dashboard(self, qs):
        day = qs.get("day", [today_str()])[0]
        cats = [dict(r) for r in DBH.q("SELECT * FROM categories ORDER BY id")]
        persons = DBH.q("SELECT id,user_id,name,category_id FROM persons "
                        "WHERE active=1")
        per_cat = {c["id"]: 0 for c in cats}
        seen = set()
        for row in DBH.q("SELECT DISTINCT person_row FROM attendance "
                         "WHERE ts LIKE ?", (day + " %",)):
            if row["person_row"]:
                seen.add(row["person_row"])
        for p in persons:
            if p["id"] in seen:
                per_cat[p["category_id"]] = per_cat.get(p["category_id"], 0) + 1
        stats = compute_range(day, day)[day]
        devices = [dict(r) for r in DBH.q(
            "SELECT id,name,status,mode,ip,port,last_seen FROM devices "
            "ORDER BY id")]
        feed = [dict(r) for r in DBH.q(
            "SELECT a.ts,a.user_id,a.punch,a.source,a.device_id,p.name,"
            "c.name cat_name,c.color cat_color,d.name dev_name "
            "FROM attendance a LEFT JOIN persons p ON p.id=a.person_row "
            "LEFT JOIN categories c ON c.id=p.category_id "
            "LEFT JOIN devices d ON d.id=a.device_id "
            "ORDER BY a.id DESC LIMIT 25")]
        d0 = date.today() - timedelta(days=6)
        week = compute_range(d0.isoformat(), today_str())
        return self._json({
            "day": day, "stats": stats,
            "categories": cats, "present_per_cat": per_cat,
            "total_persons": len(persons),
            "devices": devices,
            "feed": feed,
            "week": week,
        })

    def _api_logs(self, qs):
        day_from = qs.get("from", [today_str()])[0]
        day_to = qs.get("to", [day_from])[0]
        uid = qs.get("user_id", [""])[0].strip()
        dev = qs.get("device", [""])[0]
        limit = clamp(int(qs.get("limit", ["500"])[0]), 1, 5000)
        sql = ("SELECT a.*, p.name, c.name cat_name, c.color cat_color, "
               "d.name dev_name FROM attendance a "
               "LEFT JOIN persons p ON p.id=a.person_row "
               "LEFT JOIN categories c ON c.id=p.category_id "
               "LEFT JOIN devices d ON d.id=a.device_id "
               "WHERE a.ts >= ? AND a.ts < ? ")
        args = [day_from + " 00:00:00",
                (date.fromisoformat(day_to) + timedelta(days=1)).isoformat()
                + " 00:00:00"]
        if uid:
            sql += " AND a.user_id=? "
            args.append(uid)
        if dev:
            sql += " AND a.device_id=? "
            args.append(int(dev))
        sql += " ORDER BY a.ts DESC, a.id DESC LIMIT ?"
        args.append(limit)
        rows = [dict(r) for r in DBH.q(sql, args)]
        return self._json({"logs": rows})

    def _api_report_daily(self, qs):
        day = qs.get("day", [today_str()])[0]
        rows = compute_day(day)
        return self._json({"day": day, "rows": rows})

    def _api_report_range(self, qs):
        frm = qs.get("from", [today_str()])[0]
        to = qs.get("to", [frm])[0]
        return self._json({"from": frm, "to": to,
                           "stats": compute_range(frm, to)})

    def _api_report_month(self, qs):
        y = int(qs.get("year", [date.today().year])[0])
        m = int(qs.get("month", [date.today().month])[0])
        return self._json(month_matrix(y, m))

    def _api_export(self, qs):
        day_from = qs.get("from", [today_str()])[0]
        day_to = qs.get("to", [day_from])[0]
        cur = date.fromisoformat(day_from)
        end = date.fromisoformat(day_to)
        rows = []
        while cur <= end and (end - cur).days < 62:
            for r in compute_day(cur.isoformat()):
                rows.append([r["user_id"], r["name"], r["category"],
                             cur.isoformat(), r["in"], r["out"],
                             r["worked_min"], r["late_min"], r["early_min"],
                             r["shift"], r["status"]])
            cur += timedelta(days=1)
        b = csv_bytes(["user_id", "name", "category", "day", "in", "out",
                       "worked_min", "late_min", "early_min", "shift",
                       "status"], rows)
        fname = "attendance_%s_%s.csv" % (day_from, day_to)
        return self._send(200, "text/csv; charset=utf-8", b,
                          {"Content-Disposition":
                           'attachment; filename="%s"' % fname})

    def _api_import_csv(self, body, role):
        text = body.get("csv", "")
        imported = 0
        skipped = 0
        created = 0
        reader = csv.reader(io.StringIO(text))
        header = None
        for i, row in enumerate(reader):
            if not row or not any(cell.strip() for cell in row):
                continue
            if header is None:
                header = [c.strip().lower() for c in row]
                continue
            rec = dict(zip(header, row))
            uid = (rec.get("user_id") or rec.get("id") or
                   rec.get("employee_id") or "").strip()
            name = (rec.get("name") or rec.get("full_name") or "").strip()
            if uid and name and not DBH.q("SELECT 1 FROM persons WHERE user_id=?",
                                          (uid,), one=True):
                cat = DBH.q("SELECT id FROM categories WHERE name LIKE ?",
                            ("%" + (rec.get("category") or "") + "%",), one=True)
                DBH.x("INSERT INTO persons(user_id,name,category_id,department,"
                      "created,updated) VALUES(?,?,?,?,?,?)",
                      (uid, name, cat["id"] if cat else None,
                       rec.get("department", ""), now_str(), now_str()))
                created += 1
            if uid:
                imported += 1
            else:
                skipped += 1
        audit(role, "import.csv", "%d rows, %d persons created" %
              (imported, created))
        return self._json({"ok": True, "imported": imported,
                           "persons_created": created, "skipped": skipped})

    def _api_authuser_save(self, body, role):
        username = str(body.get("username", "")).strip()
        newpw = str(body.get("password", ""))
        r_role = body.get("role", ROLE_VIEWER)
        if r_role not in ROLE_RANK:
            r_role = ROLE_VIEWER
        if body.get("id"):
            if newpw:
                DBH.x("UPDATE auth_users SET pw_hash=?, role=? WHERE id=?",
                      (hash_pw(newpw), r_role, int(body["id"])))
            else:
                DBH.x("UPDATE auth_users SET role=? WHERE id=?",
                      (r_role, int(body["id"])))
            audit(role, "authuser.update", username)
            return self._json({"ok": True})
        if not username or not newpw:
            return self._json({"error": "username and password required"}, 400)
        if DBH.q("SELECT 1 FROM auth_users WHERE username=?", (username,),
                 one=True):
            return self._json({"error": "username exists"}, 409)
        DBH.x("INSERT INTO auth_users(username,pw_hash,role,created) "
              "VALUES(?,?,?,?)", (username, hash_pw(newpw), r_role, now_str()))
        audit(role, "authuser.create", username)
        return self._json({"ok": True})

    # ======================================================
    #  ZKTeco PUSH protocol (/iclock/cdata) - devices contact US
    # ======================================================
    def _route_iclock(self, path, method, qs):
        sn = (qs.get("SN") or qs.get("sn") or [""])[0].strip()
        if not sn:
            return self._send(200, "text/plain", b"OK")
        dev = DBH.q("SELECT * FROM devices WHERE sn=?", (sn,), one=True)
        if not dev:
            did = DBH.x("INSERT INTO devices(name,sn,ip,port,mode,enabled,"
                        "status,last_seen,created) VALUES(?,?,?,?, 'push',1,"
                        "'online',?,?)",
                        ("Device %s" % sn[-6:], sn,
                         self.client_address[0], 4370, now_str(), now_str()))
            dev = DBH.q("SELECT * FROM devices WHERE id=?", (did,), one=True)
            log("auto-registered push device SN=%s" % sn, "iclock")
        else:
            DBH.x("UPDATE devices SET status='online',last_seen=?,ip=? WHERE id=?",
                  (now_str(), self.client_address[0], dev["id"]))
        if path.endswith("/cdata") and method == "GET":
            return self._send(200, "text/plain", b"OK\n")
        if method == "POST":
            n = int(self.headers.get("Content-Length") or 0)
            raw = self.rfile.read(min(n, 2 * 1024 * 1024)).decode(
                "utf-8", "replace")
            recs = []
            for line in raw.splitlines():
                fields = dict(f.split("=", 1) for f in line.split("\t")
                              if "=" in f)
                uid = fields.get("PIN", fields.get("Pin", "")).strip()
                t = fields.get("Time", fields.get("time", "")).strip()
                if not uid or not t:
                    continue
                try:
                    ts = datetime.strptime(t, "%Y-%m-%d %H:%M:%S")
                except ValueError:
                    continue
                recs.append({"user_id": uid,
                             "ts": ts.strftime("%Y-%m-%d %H:%M:%S"),
                             "punch": int(fields.get("Status", 0) or 0) % 2,
                             "status": int(fields.get("Status", 0) or 0)})
            ins = ingest_records(recs, dev["id"], source="push")
            DBH.x("INSERT INTO sync_log(at,direction,endpoint,ok,status_code,"
                  "detail) VALUES(?,?,?,?,?,?)",
                  (now_str(), "in", "iclock push SN=" + sn, 1, 200,
                   "%d punches (%d new)" % (len(recs), ins)))
            return self._send(200, "text/plain", b"OK\n")
        return self._send(200, "text/plain", b"OK\n")

# ============================================================
#  Doctor - full self-check (the AdvPrint pattern)
# ============================================================
def run_doctor():
    checks = []

    def add(name, ok, detail=""):
        checks.append({"name": name, "ok": bool(ok), "detail": detail})

    add("data folder writable", os.access(DATA_DIR, os.W_OK), DATA_DIR)
    add("database", DBH is not None, DB_PATH)
    if DBH:
        persons = DBH.q("SELECT COUNT(*) c FROM persons", one=True)["c"]
        logs = DBH.q("SELECT COUNT(*) c FROM attendance", one=True)["c"]
        devs = DBH.q("SELECT COUNT(*) c FROM devices", one=True)["c"]
        online = DBH.q("SELECT COUNT(*) c FROM devices WHERE status='online'",
                       one=True)["c"]
        add("persons in database", persons > 0, "%d persons" % persons)
        add("attendance records", logs > 0, "%d records" % logs)
        add("devices configured", devs > 0, "%d devices (%d online)"
            % (devs, online))
        admins = DBH.q("SELECT COUNT(*) c FROM auth_users", one=True)["c"]
        add("login accounts", admins >= 3, "%d accounts" % admins)
    add("console.html present", os.path.exists(CONSOLE_PATH),
        CONSOLE_PATH)
    if os.path.exists(CONSOLE_PATH):
        add("console.html non-empty", os.path.getsize(CONSOLE_PATH) > 50000,
            "%d bytes" % os.path.getsize(CONSOLE_PATH))
    add("config.json", os.path.exists(CONFIG_PATH), CONFIG_PATH)
    port = int(CONFIG.get("port", DEFAULT_PORT))
    try:
        s = socket.create_connection(("127.0.0.1", port), timeout=1.5)
        s.close()
        add("hub answering on port %d" % port, True, "/health ok")
    except OSError:
        add("hub answering on port %d" % port, False,
            "hub not running (python advattendance.py serve)")
    add("webhook secret set", bool(CONFIG.get("webhook_secret")),
        "HMAC out-signing ready")
    wdays = get_setting("weekend_days", "[]")
    add("weekend days configured", bool(json.loads(wdays or "[]")), wdays)
    shift = DBH.q("SELECT COUNT(*) c FROM shifts", one=True)["c"] if DBH else 0
    add("shift configured", shift > 0, "%d shifts" % shift)
    # v2.0.0 controller checks (informational states, never failures)
    ap = autostart_path()
    add("auto-run supported", ap is not None, ap or "not on this platform")
    if ap:
        add("auto-run at logon", True,
            "%s - toggle: tray menu / Settings tab / tool.py autorun on|off"
            % ("ON" if autostart_enabled() else "off"))
        add("auto-run shortcut readable",
            (not autostart_enabled()) or os.path.isfile(ap), ap)
    svc = service_state()
    add("windows service (optional)", True,
        "%s%s" % (svc["state"],
                  " - services.msc" if svc["installed"] else
                  " (enable: python advattendance.py service-install)"))
    add("tray module present", os.path.exists(
        os.path.join(hub_dir(), "tray_windows.py")),
        os.path.join(hub_dir(), "tray_windows.py"))
    add("gui launcher present", os.path.exists(
        os.path.join(hub_dir(), "gui_app.py")),
        os.path.join(hub_dir(), "gui_app.py"))
    ok_all = all(c["ok"] for c in checks)
    return {"ok": ok_all, "version": VERSION, "checks": checks,
            "data_dir": DATA_DIR, "port": port}

# ============================================================
#  Demo data (seed persons + a week of punches on FIRST run)
# ============================================================
DEMO_NAMES = [
    ("1001", "Rahim Uddin", "Student", "Class 10-A"),
    ("1002", "Fatema Akter", "Student", "Class 10-A"),
    ("1003", "Karim Hossain", "Student", "Class 9-B"),
    ("1004", "Nusrat Jahan", "Student", "Class 9-B"),
    ("1005", "Jamil Ahmed", "Student", "Class 8-A"),
    ("2001", "Salma Parvin", "Teacher", "Mathematics"),
    ("2002", "Mizanur Rahman", "Teacher", "English"),
    ("2003", "Tania Rahman", "Teacher", "Science"),
    ("3001", "Robiul Islam", "Staff", "Office"),
    ("3002", "Shirin Sultana", "Staff", "Library"),
    ("3003", "Harun Rashid", "Staff", "Security"),
    ("4001", "Guest Visit", "Visitor", "Front desk"),
]

def seed_demo_data():
    if DBH.q("SELECT 1 FROM persons LIMIT 1", one=True):
        return
    cats = {c["name"]: c["id"] for c in DBH.q("SELECT id,name FROM categories")}
    shifts = [dict(r) for r in DBH.q("SELECT * FROM shifts ORDER BY id")]
    shift_map = {"Teacher": None, "Staff": None}
    for uid, name, cat, dept in DEMO_NAMES:
        pid = DBH.x(
            "INSERT INTO persons(user_id,name,category_id,department,"
            "card_no,pin_code,fp_enrolled,face_enrolled,active,created,updated) "
            "VALUES(?,?,?,?,?,?,?,?,1,?,?)",
            (uid, name, cats.get(cat), dept,
             "8" + uid.zfill(7), "20" + uid[-2:],
             1 if cat != "Visitor" else 0,
             1 if cat in ("Teacher", "Staff") else 0,
             now_str(), now_str()))
        if cat in ("Teacher", "Staff") and len(shifts) > 1:
            DBH.x("INSERT INTO shift_assign(person_row,shift_id) VALUES(?,?)",
                  (pid, shifts[min(1, len(shifts) - 1)]["id"]))
    # 7 days of realistic punches (skip weekends), 4 devices
    devs = [dict(r) for r in DBH.q("SELECT * FROM devices WHERE mode='simulator' "
                                   "ORDER BY id")]
    if not devs:
        return
    d0 = date.today() - timedelta(days=6)
    wds = weekend_days()
    for i in range(7):
        d = d0 + timedelta(days=i)
        if d.weekday() in wds:
            continue
        for uid, name, cat, dept in DEMO_NAMES:
            if cat == "Visitor" and i % 3 != 0:
                continue
            base_h = 8 if cat in ("Teacher", "Staff") else 9
            if uid.endswith("3"):  # late-comer demo
                base_h += 1
            in_t = d.strftime("%Y-%m-%d") + " %02d:%02d:%02d" % (
                base_h, secrets.randbelow(45), secrets.randbelow(60))
            dev = devs[secrets.randbelow(len(devs))]
            person = DBH.q("SELECT id FROM persons WHERE user_id=?", (uid,),
                           one=True)
            DBH.x("INSERT OR IGNORE INTO attendance(person_row,user_id,ts,punch,"
                  "status,device_id,source) VALUES(?,?,?,0,0,?,'device')",
                  (person["id"], uid, in_t, dev["id"]))
            if cat != "Visitor":
                out_t = d.strftime("%Y-%m-%d") + " %02d:%02d:%02d" % (
                    16 + (secrets.randbelow(2)), secrets.randbelow(59),
                    secrets.randbelow(60))
                dev = devs[secrets.randbelow(len(devs))]
                DBH.x("INSERT OR IGNORE INTO attendance(person_row,user_id,ts,"
                      "punch,status,device_id,source) VALUES(?,?,?,1,0,?,'device')",
                      (person["id"], uid, out_t, dev["id"]))
    log("demo data seeded: %d persons, one week of punches"
        % len(DEMO_NAMES), "seed")

# ============================================================
#  CLI: serve | doctor | help | version | reset-admin
# ============================================================
def cli_serve(port=None):
    global DBH
    os.makedirs(DATA_DIR, exist_ok=True)
    DBH = DB()
    seed_demo_data()
    port = port or int(CONFIG.get("port", DEFAULT_PORT))
    # second-instance boot guard (the AdvPrint pattern): if SOMETHING
    # already listens on the port, say so and leave - never die with a
    # traceback the user cannot read. EXCEPTION: this process was started
    # by a restart hand-off (ADVATT_RESTART=1) - the OLD hub is exiting
    # right now and may still hold the port for a second, so WAIT for the
    # port to become free instead of leaving (a restart must not need a
    # manual retry).
    restarting = bool(os.environ.get("ADVATT_RESTART"))

    def _port_busy():
        probe = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        probe.settimeout(1.0)
        try:
            return probe.connect_ex(("127.0.0.1", port)) == 0
        finally:
            probe.close()

    busy = _port_busy()
    if busy and restarting:
        deadline = time.time() + 15
        while busy and time.time() < deadline:
            time.sleep(0.3)
            busy = _port_busy()
    if busy:
        if restarting:
            log("[BOOT] restart hand-off FAILED - port %d never freed within"
                " 15 s" % port)
            print("[!] Port %d stayed busy after a restart - the old hub"
                  " did not exit. Stop it with: python tool/tool.py stop"
                  % port)
        else:
            print("[!] Port %d is already in use - the hub is probably"
                  " ALREADY RUNNING." % port)
            print("    Console : http://127.0.0.1:%d/ui" % port)
            print("    Restart : python tool/tool.py restart"
                  "  (or the tray icon menu)")
        return 0
    server = ThreadingHTTPServer(("0.0.0.0", port), Handler)
    server.daemon_threads = True
    # thread-safe: stop accepting before closing the DB on exit
    t = threading.Thread(target=DEVMAN.loop, daemon=True)
    t.start()
    print("%s v%s hub" % (APP, VERSION))
    print("  Console : http://127.0.0.1:%d/ui" % port)
    print("  Health  : http://127.0.0.1:%d/health" % port)
    print("  Data    : %s" % DATA_DIR)
    print("  Login   : admin / admin123   (operator/operator123,"
          " viewer/viewer123)")
    print("  AutoRun : %s   (toggle: tray menu / Settings tab /"
          " tool.py autorun on|off)"
          % ("ON" if autostart_enabled() else "off"))
    print("  Stop    : Ctrl+C")
    print("")
    log("[BOOT] %s v%s serving on port %d (python %d.%d.%d)"
        % (APP, VERSION, port, sys.version_info[0], sys.version_info[1],
           sys.version_info[2]))
    _start_tray()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n[i] stopping hub ...")
        DEVMAN.stop_flag.set()
        server.shutdown()
        log("hub stopped")

def cli_doctor():
    global DBH
    DBH = DB()
    seed_demo_data()
    r = run_doctor()
    print("%s v%s - doctor" % (APP, VERSION))
    print("  data dir : %s" % r["data_dir"])
    print("  port     : %d" % r["port"])
    for c in r["checks"]:
        mark = "OK  " if c["ok"] else "FAIL"
        print("  [%s] %-34s %s" % (mark, c["name"], c["detail"]))
    print("")
    print("  overall  : %s" % ("ALL OK" if r["ok"] else "ISSUES FOUND"))
    return 0 if r["ok"] else 1

def cli_help():
    print("""%s v%s - biometric attendance hub for ANY software

  python advattendance.py serve          start the hub (console at /ui)
  python advattendance.py serve 9237     custom port
  python advattendance.py doctor         full self-check
  python advattendance.py status         is the hub running? (+ auto-run state)
  python advattendance.py restart        clean self-relaunch of the hub
  python advattendance.py autorun on     start the hub at logon (Startup app)
  python advattendance.py autorun off    disable the logon auto-run
  python advattendance.py service-install   optional Windows service (UAC)
  python advattendance.py service-remove    remove the Windows service
  python advattendance.py service-status    show the service state
  python advattendance.py reset-admin    reset admin password to admin123
  python advattendance.py version        print version

  Console  : http://127.0.0.1:<port>/ui   (the ONE UI)
  Tray     : Windows tray icon with menu (Open Console / Restart hub /
             Start at logon / Exit) when the hub runs
  Devices  : pull (TCP 4370) | push (/iclock/cdata) | simulator
  Connect  : any software POSTs to /api/punch with an X-API-Key header
  Easy way : double-click install\\install-windows.bat (one-click setup:
             auto-run + silent start + tray) or tool\\gui_app.py (window)

Full guide: Console > Guide tab.""" % (APP, VERSION))
    return 0


def cli_status():
    port = int(CONFIG.get("port", DEFAULT_PORT))
    ok = False
    info = {}
    try:
        with urllib.request.urlopen("http://127.0.0.1:%d/health" % port,
                                    timeout=2) as r:
            info = json.loads(r.read().decode("utf-8", "replace"))
            ok = info.get("status") == "ok"
    except Exception:
        pass
    print("%s v%s - status" % (APP, VERSION))
    print("  hub       : %s (port %d)"
          % ("RUNNING" if ok else "not running", port))
    if ok:
        print("  version   : %s   uptime: %ds"
              % (info.get("version"), info.get("uptime_sec", 0)))
        print("  devices   : %d online" % info.get("devices_online", 0))
    print("  auto-run  : %s" % ("ON - " + (autostart_path() or "")
                                if autostart_enabled() else
                                "off (tool.py autorun on)"))
    if IS_WIN:
        print("  service   : %s" % service_state()["state"])
    return 0 if ok else 1


def cli_autorun(enable):
    if autostart_path() is None:
        print("[X] auto-run is not supported on this platform"
              " (use the Linux desktop autostart or systemd)")
        return 1
    state = autostart_set(bool(enable))
    print("Start at logon: %s" % ("ON - shortcut at %s" % autostart_path()
                                  if state else "OFF"))
    return 0 if state == bool(enable) else 1

def cli_reset_admin():
    global DBH
    DBH = DB()
    DBH.x("UPDATE auth_users SET pw_hash=? WHERE username=?",
          (hash_pw("admin123"), "admin"))
    print("[OK] admin password reset to: admin123")
    return 0

def main(argv):
    cmd = argv[0] if argv else "serve"
    if cmd in ("serve", "start"):
        port = None
        if len(argv) > 1 and argv[1].isdigit():
            port = int(argv[1])
        return cli_serve(port)
    if cmd == "doctor":
        return cli_doctor()
    if cmd == "status":
        return cli_status()
    if cmd == "restart":
        # launch a fresh detached hub (the tray / console / API restart
        # path relaunches the RUNNING hub itself; this command cold-starts
        # one - if a hub is already answering, the new process exits via
        # the port guard with a friendly message).
        if _relaunch_process():
            print("[OK] new hub process launched - the old one keeps"
                  " serving until it is stopped (tool.py restart for a"
                  " full stop + start)")
            return 0
        return 1
    if cmd == "autorun":
        want = (argv[1].lower() if len(argv) > 1 else "").lower()
        if want not in ("on", "off", "1", "0", "true", "false", "yes", "no"):
            print("usage: python advattendance.py autorun on|off")
            return 1
        return cli_autorun(want in ("on", "1", "true", "yes"))
    if cmd == "service-install":
        return cmd_service("install")
    if cmd == "service-remove":
        return cmd_service("remove")
    if cmd == "service-status":
        return cmd_service("status")
    if cmd == "help" or cmd in ("-h", "--help"):
        return cli_help()
    if cmd == "version" or cmd in ("-v", "--version"):
        print("%s v%s" % (APP, VERSION))
        return 0
    if cmd == "reset-admin":
        return cli_reset_admin()
    print("[X] unknown command: %s (try: help)" % cmd)
    return 1

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
