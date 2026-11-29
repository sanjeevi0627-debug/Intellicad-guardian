import sqlite3, json, datetime

DB = "trace.db"


def _conn():
    c = sqlite3.connect(DB)
    c.execute("""CREATE TABLE IF NOT EXISTS runs(
        id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT, file TEXT, rules TEXT,
        status TEXT, validation_passed INTEGER, seconds REAL, report TEXT)""")
    c.execute("""CREATE TABLE IF NOT EXISTS defects(
        run_id INTEGER, defect_id TEXT, type TEXT, severity REAL, risk REAL,
        action TEXT, approved_by TEXT, outcome TEXT)""")
    return c


def log_run(report):
    c = _conn()
    cur = c.execute("INSERT INTO runs(ts,file,rules,status,validation_passed,seconds,report) VALUES(?,?,?,?,?,?,?)",
                    (datetime.datetime.now().isoformat(timespec="seconds"), report["file"], report["rules_file"],
                     report["status"], int(report["validation"]["passed"]), report["seconds"], json.dumps(report)))
    rid = cur.lastrowid
    for d in report["defects"]:
        c.execute("INSERT INTO defects VALUES(?,?,?,?,?,?,?,?)",
                  (rid, d["id"], d["type"], d["severity"], d["risk"], d["action"],
                   d.get("approved_by", ""), d.get("outcome", "")))
    c.commit()
    c.close()
    return rid
