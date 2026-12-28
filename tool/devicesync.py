#!/usr/bin/env python3
"""Two-way user sync (server <-> hub <-> devices) and live punches.
pip install pyzk ; run the hub ; python devicesync.py  (first run writes config)
"""
import json, os, threading, time, urllib.request, urllib.error

CFG = os.path.join(os.environ.get("ADVATT_DATA") or
                   os.path.expanduser("~/.advattend"), "devices.json")
SAMPLE = {"hub": "http://127.0.0.1:9236", "username": "admin", "password": "CHANGE_ME",
          "server_users_url": "", "server_new_user_url": "", "server_headers": {},
          "devices": [{"brand": "zk", "name": "Main Gate", "ip": "192.168.1.201",
                       "port": 4370, "commkey": 0}]}

def http(url, body=None, headers=None):
    head = {"Content-Type": "application/json", **(headers or {})}
    data = None if body is None else json.dumps(body).encode()
    with urllib.request.urlopen(urllib.request.Request(url, data, head), timeout=20) as r:
        return json.loads(r.read() or b"null")

class Hub:
    def __init__(self, c):
        self.c, self.token = c, ""
    def call(self, path, body=None):
        for retry in (True, False):
            try:
                if not self.token:
                    self.token = http(self.c["hub"] + "/api/login", {
                        "username": self.c["username"],
                        "password": self.c["password"]})["token"]
                return http(self.c["hub"] + path, body, {"X-Auth": self.token})
            except urllib.error.HTTPError as e:
                if e.code != 401 or not retry:
                    raise
                self.token = ""
    def users(self):
        return {p["user_id"]: p for p in self.call("/api/persons")["persons"]}
    def save(self, new, old=None):
        self.call("/api/persons/save", {**(old or {}), **new})

class ZKAdapter:
    """One class per brand: users, put_user, history, live."""
    def __init__(self, d):
        from zk import ZK
        self.zk = lambda: ZK(d["ip"], port=d.get("port", 4370),
                             password=d.get("commkey", 0), timeout=10).connect()
    def users(self):
        c = self.zk()
        try:
            return {u.user_id: {"name": u.name, "card_no": str(u.card or ""), "raw": u}
                    for u in c.get_users()}
        finally:
            c.disconnect()
    def put_user(self, user_id, name, card_no, old=None, uid=None):
        c = self.zk()
        try:
            o = old and old["raw"]
            c.set_user(uid=o.uid if o else uid, user_id=user_id, name=name[:24],
                       card=int(card_no or 0),
                       privilege=o.privilege if o else 0,
                       password=o.password if o else "",
                       group_id=o.group_id if o else "")
        finally:
            c.disconnect()
    @staticmethod
    def row(a):
        return {"user_id": a.user_id, "punch": a.punch % 2,
                "ts": a.timestamp.strftime("%Y-%m-%d %H:%M:%S")}
    def history(self):
        c = self.zk()
        try:
            return [self.row(a) for a in c.get_attendance()]
        finally:
            c.disconnect()
    def live(self):
        c = self.zk()
        try:
            for a in c.live_capture():
                if a:
                    yield self.row(a)
        finally:
            c.disconnect()

ADAPTERS = {"zk": ZKAdapter}

def sync_users(cfg, hub, devices):
    """Server wins over hub, hub wins over devices. Nothing is ever deleted."""
    have = hub.users()
    head = cfg.get("server_headers")
    if cfg.get("server_users_url"):
        for u in http(cfg["server_users_url"], headers=head):
            new = {k: str(u[k]) for k in ("user_id", "name", "card_no") if u.get(k)}
            old = have.get(new.get("user_id"))
            if "user_id" in new and "name" in new and (
                    not old or any(old.get(k) != v for k, v in new.items())):
                hub.save(new, old)
        have = hub.users()
    on_dev = [(d, d.users()) for d in devices]
    for d, users in on_dev:                      # device -> hub -> server
        for uid, u in users.items():
            if uid not in have:
                new = {"user_id": uid, "name": u["name"] or uid, "card_no": u["card_no"]}
                if cfg.get("server_new_user_url"):
                    http(cfg["server_new_user_url"], new, head)
                hub.save(new)
                have[uid] = new
    for d, users in on_dev:                      # hub -> devices
        free = max([u["raw"].uid for u in users.values()] or [0]) + 1
        for uid, p in have.items():
            cur, card = users.get(uid), str(p.get("card_no") or "")
            if cur and cur["name"] == p["name"][:24] and (not card or cur["card_no"] == card):
                continue
            d.put_user(uid, p["name"], card or (cur and cur["card_no"]), cur, free)
            free += 0 if cur else 1

def watch(hub, adapter, name):
    while True:
        try:
            rows = adapter.history()             # catch up after any outage
            for i in range(0, len(rows), 5000):
                hub.call("/api/punch/batch",
                         {"records": [{**r, "device": name} for r in rows[i:i+5000]]})
            for r in adapter.live():
                hub.call("/api/punch", {**r, "device": name})
                print("live:", name, r["user_id"], r["ts"])
        except Exception as e:
            print(name, "retrying:", e)
            time.sleep(10)

def main():
    if not os.path.exists(CFG):
        os.makedirs(os.path.dirname(CFG), exist_ok=True)
        json.dump(SAMPLE, open(CFG, "w"), indent=2)
        return print("Edit this file, then run again:", CFG)
    cfg = json.load(open(CFG))
    hub = Hub(cfg)
    devices = [ADAPTERS[d["brand"]](d) for d in cfg["devices"]]
    for a, d in zip(devices, cfg["devices"]):
        threading.Thread(target=watch, args=(hub, a, d["name"]), daemon=True).start()
    while True:
        try:
            sync_users(cfg, hub, devices)
        except Exception as e:
            print("user sync will retry:", e)
        time.sleep(60)

if __name__ == "__main__":
    main()
