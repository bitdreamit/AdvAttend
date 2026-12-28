#!/usr/bin/env python3
"""Add leaves + visitors modules to the AdvAttend hub (ZKBioTime parity).

Patch tool/windows/hub/advattend.py in place:
  1. schema: leaves + visitors tables
  2. GET  /api/leaves, /api/visitors
  3. POST /api/leaves/save|decide|delete, /api/visitors/save|checkout|delete
Run from the repo root:  python3 scripts/add_leaves_visitors.py
"""
import re
import sys

HUB = "tool/windows/hub/advattend.py"
src = open(HUB, encoding="utf-8", newline="").read()
orig = src

# ---------------------------------------------------------------- 1 schema
schema_anchor = "CREATE TABLE IF NOT EXISTS device_cmds("
schema_add = """CREATE TABLE IF NOT EXISTS leaves(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  created TEXT, by TEXT,
  person_id INTEGER NOT NULL REFERENCES persons(id),
  type TEXT DEFAULT 'Annual',
  date_from TEXT, date_to TEXT,
  days REAL DEFAULT 1,
  reason TEXT DEFAULT '',
  status TEXT DEFAULT 'pending',
  decided TEXT DEFAULT '', decided_by TEXT DEFAULT '');
CREATE TABLE IF NOT EXISTS visitors(
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  created TEXT,
  name TEXT NOT NULL,
  org TEXT DEFAULT '', phone TEXT DEFAULT '',
  id_no TEXT DEFAULT '',
  host TEXT DEFAULT '', purpose TEXT DEFAULT '',
  pass_no TEXT DEFAULT '',
  checkin TEXT DEFAULT '', checkout TEXT DEFAULT '',
  status TEXT DEFAULT 'inside');
"""
assert schema_anchor in src and "CREATE TABLE IF NOT EXISTS leaves(" not in src
src = src.replace(schema_anchor, schema_add + schema_anchor, 1)

# ------------------------------------------------------------- 2 GET api
get_anchor = '        return self._json({"error": "unknown GET %s" % path}, 404)'
assert get_anchor in src
get_add = '''        if p == "/leaves":
            state = qs.get("status", ["all"])[0]
            n = clamp(int(qs.get("n", ["200"])[0]), 1, 500)
            if state in ("pending", "approved", "rejected"):
                rows = DBH.q(
                    "SELECT l.*, p.name person_name, p.user_id uid "
                    "FROM leaves l LEFT JOIN persons p ON p.id=l.person_id "
                    "WHERE l.status=? ORDER BY l.id DESC LIMIT ?",
                    (state, n))
            else:
                rows = DBH.q(
                    "SELECT l.*, p.name person_name, p.user_id uid "
                    "FROM leaves l LEFT JOIN persons p ON p.id=l.person_id "
                    "ORDER BY l.id DESC LIMIT ?", (n,))
            return self._json({"leaves": [dict(r) for r in rows]})
        if p == "/visitors":
            n = clamp(int(qs.get("n", ["200"])[0]), 1, 500)
            rows = DBH.q("SELECT * FROM visitors "
                         "ORDER BY id DESC LIMIT ?", (n,))
            return self._json({"visitors": [dict(r) for r in rows]})
''' + get_anchor
src = src.replace(get_anchor, get_add, 1)

# ------------------------------------------------------------ 3 POST api
post_anchor = '        return self._json({"error": "unknown POST %s" % path}, 404)'
assert post_anchor in src
post_add = '''        if p == "/leaves/save":
            if self._require(ROLE_OPERATOR) is None:
                return
            pid = int(body.get("person_id", 0))
            per = DBH.q("SELECT * FROM persons WHERE id=?", (pid,), one=True)
            if not per:
                return self._json({"error": "person not found"}, 404)
            ltype = str(body.get("type", "Annual"))
            if ltype not in ("Annual", "Sick", "Casual", "Comp-off",
                             "Unpaid", "Maternity"):
                return self._json({"error": "bad leave type"}, 400)
            dfrom = str(body.get("date_from", "")).strip()
            dto = str(body.get("date_to", "") or dfrom).strip()
            days = float(body.get("days", 1) or 1)
            if not dfrom:
                return self._json({"error": "date_from required"}, 400)
            actor = role["username"] if isinstance(role, dict) else role
            DBH.x("INSERT INTO leaves(created,by,person_id,type,date_from,"
                  "date_to,days,reason) VALUES(?,?,?,?,?,?,?,?)",
                  (now_str(), actor, pid, ltype, dfrom, dto,
                   max(0.5, min(days, 365.0)),
                   str(body.get("reason", ""))[:300]))
            audit(role, "leave.apply", "%s %s %s" % (per["user_id"], ltype,
                                                     dfrom))
            return self._json({"ok": True})
        if p == "/leaves/decide":
            if self._require(ROLE_ADMIN) is None:
                return
            lid = int(body.get("id", 0))
            row = DBH.q("SELECT * FROM leaves WHERE id=?", (lid,), one=True)
            if not row:
                return self._json({"error": "not found"}, 404)
            state = "approved" if body.get("approve") else "rejected"
            actor = role["username"] if isinstance(role, dict) else role
            DBH.x("UPDATE leaves SET status=?, decided=?, decided_by=? "
                  "WHERE id=?", (state, now_str(), actor, lid))
            audit(role, "leave." + state,
                  "leave #%d %s" % (lid, row["type"]))
            return self._json({"ok": True})
        if p == "/leaves/delete":
            if self._require(ROLE_ADMIN) is None:
                return
            DBH.x("DELETE FROM leaves WHERE id=?",
                  (int(body.get("id", 0)),))
            audit(role, "leave.delete", str(body.get("id", 0)))
            return self._json({"ok": True})
        if p == "/visitors/save":
            if self._require(ROLE_OPERATOR) is None:
                return
            name = str(body.get("name", "")).strip()
            if not name:
                return self._json({"error": "name required"}, 400)
            actor = role["username"] if isinstance(role, dict) else role
            DBH.x("INSERT INTO visitors(created,name,org,phone,id_no,host,"
                  "purpose,pass_no,checkin,status) "
                  "VALUES(?,?,?,?,?,?,?,?,?,'inside')",
                  (now_str(), name[:120],
                   str(body.get("org", ""))[:120],
                   str(body.get("phone", ""))[:40],
                   str(body.get("id_no", ""))[:60],
                   str(body.get("host", ""))[:120],
                   str(body.get("purpose", ""))[:200],
                   str(body.get("pass_no", ""))[:40],
                   now_str()))
            audit(role, "visitor.checkin", name)
            return self._json({"ok": True})
        if p == "/visitors/checkout":
            if self._require(ROLE_OPERATOR) is None:
                return
            vid = int(body.get("id", 0))
            row = DBH.q("SELECT * FROM visitors WHERE id=?", (vid,), one=True)
            if not row:
                return self._json({"error": "not found"}, 404)
            DBH.x("UPDATE visitors SET status='out', checkout=? WHERE id=?",
                  (now_str(), vid))
            audit(role, "visitor.checkout", row["name"])
            return self._json({"ok": True})
        if p == "/visitors/delete":
            if self._require(ROLE_ADMIN) is None:
                return
            DBH.x("DELETE FROM visitors WHERE id=?",
                  (int(body.get("id", 0)),))
            audit(role, "visitor.delete", str(body.get("id", 0)))
            return self._json({"ok": True})
''' + post_anchor
src = src.replace(post_anchor, post_add, 1)

open(HUB, "w", encoding="utf-8", newline="").write(src)
import py_compile
py_compile.compile(HUB, doraise=True)
print("[OK] hub patched: leaves + visitors schema/API (compiles clean)")
print("[i] size %d -> %d bytes" % (len(orig), len(src)))
