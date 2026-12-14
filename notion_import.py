#!/usr/bin/env python3
"""노션 기록을 AI 허브 현황판에 넣는 가져오기 (선택 기능, 표준 라이브러리만 씀)

- 노션 데이터베이스를 읽어 만든 사본 파일(notion_snapshot.json)을 hub.db에 넣어요
- 노션은 건드리지 않아요 (이 파일은 인터넷에 접속하지 않아요)
- 넣기 전에 hub.db를 backups 폴더에 복사해 둬요
- 두 번 돌려도 같은 기록이 두 번 들어가지 않아요 (바뀐 상태만 고쳐요)
- 허브가 일을 돌리는 cards 표와 따로 notion_items 표에 넣어요
  (그래서 가져온 기록이 봇에게 다시 보내지거나 봇 답장과 섞이지 않아요)

쓰는 법 (hub.py가 있는 폴더에서):
  python3 notion_import.py              가져오기
  python3 notion_import.py --dry-run    hub.db는 그대로 두고 몇 건이 들어갈지만 보기
  python3 notion_import.py --test       자체 시험

사본 파일 형식은 README.md의 '노션 기록 가져오기'를 보세요
"""
import argparse
import datetime
import json
import pathlib
import re
import shutil
import sqlite3
import sys
import tempfile

BASE = pathlib.Path(__file__).resolve().parent

# 노션 상태 → 허브 상태
STATUS_MAP = {"할 일": "new", "요청": "new", "진행 중": "sent", "확인함": "sent", "검수": "sent",
              "승인 대기": "waiting", "차단": "held", "보류": "held", "완료": "done", "반려": "rejected",
              "실패": "failed"}
OWNER_NAMES = ("대표", "사용자", "사용자(대표)", "owner")

SCHEMA = """
CREATE TABLE IF NOT EXISTS notion_items(
  pid TEXT PRIMARY KEY, source TEXT, title TEXT, agent TEXT, agent_raw TEXT, sender TEXT,
  status TEXT, status_raw TEXT, created TEXT, done_at TEXT, done_est INTEGER, imported TEXT);
CREATE TABLE IF NOT EXISTS kv(k TEXT PRIMARY KEY, v TEXT);
"""
FIELDS = ("source", "title", "agent", "agent_raw", "sender", "status", "status_raw", "created", "done_at", "done_est")


def local_iso(s):
    """노션 시각(UTC)을 이 컴퓨터 시각으로"""
    if not s:
        return None
    try:
        d = datetime.datetime.fromisoformat(str(s).replace("Z", "+00:00").replace(" ", "T"))
    except ValueError:
        return None
    if d.tzinfo is None:
        d = d.replace(tzinfo=datetime.timezone.utc)
    return d.astimezone().isoformat(timespec="seconds")


def norm_title(t):
    return re.sub(r"[\W_]+", "", (t or "").lower())


def agent_names(config_path):
    try:
        cfg = json.loads(pathlib.Path(config_path).read_text(encoding="utf-8"))
        return list(cfg.get("agents", {}))
    except (OSError, ValueError):
        return []


def map_agent(raw, names, aliases):
    raw = (raw or "").strip()
    name = aliases.get(raw, raw)
    if name in names:
        return name
    if name in OWNER_NAMES:
        return "대표"
    return "기타"


def build_rows(snap, names):
    """사본 파일 → notion_items에 넣을 줄 목록 (제목이 같은 기록은 sources 순서가 앞선 쪽 하나만)"""
    aliases = snap.get("aliases") or {}
    order = {s: i for i, s in enumerate(snap.get("sources") or [])}
    items = sorted(snap.get("items") or [], key=lambda it: order.get(it.get("source"), 99))
    seen, rows, skipped = set(), [], 0
    for it in items:
        pid = str(it.get("id") or "").strip()
        title = str(it.get("title") or "").strip()
        if not pid or not title:
            skipped += 1
            continue
        key = norm_title(title)
        if key in seen:  # 같은 일이 다른 데이터베이스에도 복사돼 있으면 한 번만
            skipped += 1
            continue
        seen.add(key)
        raw_st = str(it.get("status") or "").strip()
        st = STATUS_MAP.get(raw_st, "new")
        created = local_iso(it.get("created"))
        done_at, est = None, 0
        if st in ("done", "rejected", "failed"):
            done_at = local_iso(it.get("done") or it.get("last_edited"))
            if not done_at:  # 끝난 시각이 없으면 만든 시각으로 셈
                done_at, est = created, 1
        rows.append({"pid": pid, "source": it.get("source") or "", "title": title[:300],
                     "agent": map_agent(it.get("bot"), names, aliases), "agent_raw": (it.get("bot") or "")[:60],
                     "sender": (it.get("sender") or "")[:60], "status": st, "status_raw": raw_st,
                     "created": created, "done_at": done_at, "done_est": est})
    return rows, skipped


def backup(db_path):
    bdir = db_path.parent / "backups"
    bdir.mkdir(exist_ok=True)
    stamp = f"{datetime.datetime.now():%Y%m%d-%H%M%S}"
    dest, i = bdir / f"hub-{stamp}.db", 1
    while dest.exists():  # 같은 초에 두 번 돌려도 앞 백업을 덮지 않게
        i += 1
        dest = bdir / f"hub-{stamp}-{i}.db"
    src = sqlite3.connect(str(db_path), timeout=10)
    out = sqlite3.connect(str(dest))
    try:
        src.backup(out)  # 허브가 켜져 있어도 온전한 사본을 만듦
    finally:
        out.close()
        src.close()
    return dest


def run(db_path, snap_path, config_path, dry=False, quiet=False):
    db_path, snap_path = pathlib.Path(db_path), pathlib.Path(snap_path)
    say = (lambda *a: None) if quiet else print
    if not db_path.exists():
        raise SystemExit(f"hub.db가 없어요: {db_path}\n허브를 한 번 켠 뒤 다시 해 주세요")
    if not snap_path.exists():
        raise SystemExit(f"노션 사본 파일이 없어요: {snap_path}")
    snap = json.loads(snap_path.read_text(encoding="utf-8"))
    names = agent_names(config_path)
    rows, skipped = build_rows(snap, names)
    routines = snap.get("routines") or []
    aliases = snap.get("aliases") or {}
    for r in routines:
        r["agent"] = map_agent(r.get("bot"), names, aliases)
    stamp = datetime.datetime.now().astimezone().isoformat(timespec="seconds")

    bpath = None
    if not dry:
        bpath = backup(db_path)
        say(f"백업: {bpath}")
    db = sqlite3.connect(str(db_path), timeout=10)
    db.row_factory = sqlite3.Row
    new = changed = same = 0
    try:
        if not dry:
            db.executescript(SCHEMA)
        have = {}
        if db.execute("SELECT 1 FROM sqlite_master WHERE name='notion_items'").fetchone():
            have = {r["pid"]: dict(r) for r in db.execute("SELECT * FROM notion_items")}
        for r in rows:
            old = have.get(r["pid"])
            if old is None:
                new += 1
                if not dry:
                    db.execute(f"INSERT INTO notion_items(pid,{','.join(FIELDS)},imported) VALUES(?{',?' * len(FIELDS)},?)",
                               (r["pid"], *[r[f] for f in FIELDS], stamp))
            elif any(old.get(f) != r[f] for f in FIELDS):
                changed += 1
                if not dry:
                    db.execute(f"UPDATE notion_items SET {','.join(f + '=?' for f in FIELDS)},imported=? WHERE pid=?",
                               (*[r[f] for f in FIELDS], stamp, r["pid"]))
            else:
                same += 1
        meta = {"snapshot_at": snap.get("snapshot_at"), "imported_at": stamp, "items": len(rows),
                "routines": len(routines), "sources": snap.get("sources") or []}
        if not dry:
            db.execute("INSERT OR REPLACE INTO kv VALUES('notion_meta',?)", (json.dumps(meta, ensure_ascii=False),))
            db.execute("INSERT OR REPLACE INTO kv VALUES('notion_routines',?)",
                       (json.dumps(routines, ensure_ascii=False),))
            db.commit()
    finally:
        db.close()
    on = sum(bool(r.get("active")) for r in routines)
    other = sorted({r["agent_raw"] for r in rows if r["agent"] == "기타" and r["agent_raw"]})
    say(("미리보기 (hub.db는 그대로): " if dry else "노션 기록 가져오기 끝: ")
        + f"새로 {new}건 · 바뀜 {changed}건 · 그대로 {same}건 · 겹쳐서 뺀 것 {skipped}건")
    say(f"노션 루틴 {len(routines)}개 (켜짐 {on}개)")
    if other:
        say("허브 봇 이름과 안 맞아 '기타'로 넣은 이름: " + ", ".join(other))
        say("  → 맞추려면 사본 파일의 aliases에 \"노션 이름\": \"허브 봇 이름\"을 넣고 다시 돌리면 돼요")
    if not dry:
        say("현황판을 새로고침하면 '노션 기록·루틴' 칸과 7일 차트에 보여요")
    return {"new": new, "changed": changed, "same": same, "skipped": skipped, "backup": bpath,
            "routines": len(routines), "on": on}


def self_test():
    ok = True

    def check(name, cond):
        nonlocal ok
        print(("  통과  " if cond else "  실패  ") + name)
        ok = ok and bool(cond)

    tmp = pathlib.Path(tempfile.mkdtemp())
    try:
        db = sqlite3.connect(str(tmp / "hub.db"))
        db.executescript("CREATE TABLE cards(id INTEGER PRIMARY KEY, agent TEXT, status TEXT);"
                         "CREATE TABLE kv(k TEXT PRIMARY KEY, v TEXT);"
                         "INSERT INTO cards(agent,status) VALUES('봇가','sent');")
        db.commit()
        db.close()
        (tmp / "config.json").write_text(json.dumps({"agents": {"봇가": {}, "봇나": {}}}), encoding="utf-8")
        snap = {"snapshot_at": "2026-01-02T10:00:00+09:00", "aliases": {"나(옛 이름)": "봇나"},
                "sources": ["큐", "보드"],
                "items": [
                    {"id": "a1", "source": "보드", "title": "같은 일", "created": "2026-01-01T01:00:00Z", "bot": "봇가", "status": "할 일"},
                    {"id": "b1", "source": "큐", "title": "같은 일!", "created": "2026-01-01T01:00:00Z", "bot": "봇가", "status": "완료",
                     "last_edited": "2026-01-01T03:00:00Z"},
                    {"id": "b2", "source": "큐", "title": "다른 일", "created": "2026-01-01 02:00:00Z", "bot": "나(옛 이름)", "status": "진행 중"},
                    {"id": "b3", "source": "큐", "title": "모르는 봇 일", "created": "2026-01-01T02:00:00Z", "bot": "외부봇", "status": "완료"},
                    {"id": "b4", "source": "큐", "title": "대표 일", "created": "2026-01-01T02:00:00Z", "bot": "사용자(대표)", "status": "승인 대기"}],
                "routines": [{"name": "아침", "active": True, "time_checked": "확인", "last_result": "성공", "bot": "봇가"},
                             {"name": "밤", "active": False, "time_checked": "미확인", "last_result": "미확인", "bot": "외부봇"}]}
        sp = tmp / "snap.json"
        sp.write_text(json.dumps(snap, ensure_ascii=False), encoding="utf-8")
        args = (tmp / "hub.db", sp, tmp / "config.json")
        r0 = run(*args, dry=True, quiet=True)
        db = sqlite3.connect(str(tmp / "hub.db"))
        check("미리보기는 hub.db를 바꾸지 않음",
              r0["new"] == 4 and not db.execute("SELECT 1 FROM sqlite_master WHERE name='notion_items'").fetchone())
        db.close()
        r1 = run(*args, quiet=True)
        check("처음 돌리면 4건 넣음 (제목 같은 1건은 뺌)", r1["new"] == 4 and r1["skipped"] == 1)
        check("넣기 전에 백업 만듦", r1["backup"] and pathlib.Path(r1["backup"]).exists())
        r2 = run(*args, quiet=True)
        check("두 번 돌려도 중복 없음", r2["new"] == 0 and r2["same"] == 4)
        db = sqlite3.connect(str(tmp / "hub.db"))
        db.row_factory = sqlite3.Row
        rows = {r["pid"]: dict(r) for r in db.execute("SELECT * FROM notion_items")}
        check("노션 표에 행 4개", db.execute("SELECT COUNT(*) FROM notion_items").fetchone()[0] == 4)
        check("허브 일 카드는 그대로", db.execute("SELECT COUNT(*) FROM cards").fetchone()[0] == 1)
        check("앞선 데이터베이스(큐) 기록을 남김", "b1" in rows and "a1" not in rows)
        check("봇 이름 맞추기 (별명·기타·대표)", rows["b2"]["agent"] == "봇나" and rows["b3"]["agent"] == "기타"
              and rows["b4"]["agent"] == "대표")
        check("상태 바꾸기", rows["b1"]["status"] == "done" and rows["b2"]["status"] == "sent"
              and rows["b4"]["status"] == "waiting")
        check("끝난 시각: 마지막 수정, 없으면 만든 시각", rows["b1"]["done_est"] == 0 and rows["b3"]["done_est"] == 1
              and rows["b1"]["done_at"] != rows["b1"]["created"])
        rt = json.loads(db.execute("SELECT v FROM kv WHERE k='notion_routines'").fetchone()[0])
        check("루틴 사본 저장", len(rt) == 2 and rt[1]["agent"] == "기타")
        db.close()
        snap["items"][2]["status"] = "완료"
        sp.write_text(json.dumps(snap, ensure_ascii=False), encoding="utf-8")
        r3 = run(*args, quiet=True)
        check("상태가 바뀐 것만 고침", r3["changed"] == 1 and r3["new"] == 0)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("결과: " + ("모두 통과" if ok else "실패 있음"))
    return ok


def main():
    ap = argparse.ArgumentParser(description="노션 기록을 AI 허브 현황판에 넣어요 (노션은 읽기만)")
    ap.add_argument("--db", default=str(BASE / "hub.db"))
    ap.add_argument("--snapshot", default=str(BASE / "notion_snapshot.json"))
    ap.add_argument("--config", default=str(BASE / "config.json"))
    ap.add_argument("--dry-run", action="store_true", help="hub.db는 그대로 두고 결과만 보기")
    ap.add_argument("--test", action="store_true", help="자체 시험")
    a = ap.parse_args()
    if a.test:
        sys.exit(0 if self_test() else 1)
    run(a.db, a.snapshot, a.config, dry=a.dry_run)


if __name__ == "__main__":
    main()
