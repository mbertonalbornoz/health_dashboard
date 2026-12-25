"""Used by the "Refresh training dashboard" cloud task, not on this Mac.

Copies Tarin's raw answers from a Claude session transcript into the DATA object
of the online page. Same rules as refresh.py. After an edit, upload it beside the
online page again and update the checksum in the cloud task's prompt.

    python3 cloud_refresh.py window index.html
    python3 cloud_refresh.py merge index.html transcript.jsonl
"""
import json, sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo
METRICS = {"hrv": "hrv_rmssd_ms", "rhr": "resting_hr_bpm", "ready": "readiness_score", "score": "sleep_score", "stress": "stress_high_min", "steps": "steps", "vo2": "vo2max"}
SPORTS = ["strength", "crossfit", "run", "walk", "other"]
NAMES = {"traditional strength training": "strength", "functional strength training": "strength", "cross training": "crossfit", "running": "run", "walking": "walk", "hiking": "walk"}
LISTS = {"get_activities": "activities", "get_sleep": "sleep", "get_daily_metrics": "points"}
page = Path(sys.argv[2]); html = page.read_text(encoding="utf-8")
start = html.index("const DATA = ") + 13
data, end = json.JSONDecoder().raw_decode(html, start)
before = json.dumps(data)
today = datetime.now(ZoneInfo("Europe/Madrid")).date()
if sys.argv[1] == "window":
    print("pulled", data["pulled"], "- today in Madrid", today, "- days needed:", min(365, max(0, (today - date.fromisoformat(data["pulled"])).days) + 3)); sys.exit()
calls, got, covered = {}, {k: [] for k in LISTS}, {k: set() for k in LISTS}
single = {}
for line in open(sys.argv[3], encoding="utf-8"):
    content = (json.loads(line).get("message") or {})
    content = content.get("content") if isinstance(content, dict) else None
    for b in content if isinstance(content, list) else []:
        if b.get("type") == "tool_use": calls[b["id"]] = b["name"]
        elif b.get("type") == "tool_result" and "Tarin__" in calls.get(b["tool_use_id"], "") and not b.get("is_error"):
            tool = calls[b["tool_use_id"]].split("__")[-1]
            if tool not in LISTS and tool not in ("get_sources", "get_training_state"): continue
            c = b["content"]; r = json.loads(c if isinstance(c, str) else "".join(x.get("text", "") for x in c))
            if tool in LISTS:
                if len(r[LISTS[tool]]) >= 500 and tool == "get_activities": sys.exit("STOP: 500 workouts returned, use smaller windows")
                got[tool] += [x for x in r[LISTS[tool]] if x not in got[tool]]
                d = date.fromisoformat(r["from"])
                while d <= date.fromisoformat(r["to"]): covered[tool].add(d); d += timedelta(days=1)
            else: single[tool] = r
state = single["get_training_state"]; as_of = date.fromisoformat(state["as_of"])
need = max(as_of - timedelta(days=364), min(as_of, date.fromisoformat(data["pulled"])) - timedelta(days=2))
for tool in LISTS:
    d = need
    while d <= as_of:
        if d not in covered[tool]: sys.exit(f"STOP: {tool} does not cover {d}")
        d += timedelta(days=1)
quarter, fortnight = (as_of - timedelta(days=89)).isoformat(), (as_of - timedelta(days=13)).isoformat()
mins = lambda s: round((s or 0) / 60)
def merge(old, new, first=""):
    rows = {r[0]: r for r in old} | {r[0]: r for r in new}
    return [rows[d] for d in sorted(rows) if d >= first]
sessions, by_day, runs = [], {}, []
for a in sorted(got["get_activities"], key=lambda a: a["start_at"]):
    day, sport = a["local_day"], NAMES.get(a["sport"], "other")
    km = round(a["distance_m"] / 1000, 2) if a["distance_m"] and sport in ("run", "walk") else None
    sessions.append({"d": day, "s": sport, "min": mins(a["duration_s"]), "km": km, "hr": a["avg_hr"], "max": a["max_hr"], "src": a["source"]})
    by_day.setdefault(day, [0] * 5)[SPORTS.index(sport)] += a["duration_s"]
    if sport == "run" and km and km >= 4: runs.append([day, km, a["duration_s"], a["avg_hr"]])
data["sessions"] = sorted((s for s in [s for s in data["sessions"] if s["d"] not in by_day] + sessions if s["d"] >= fortnight), key=lambda s: s["d"])
data["days"] = dict(sorted((data["days"] | {d: [mins(s) for s in row] for d, row in by_day.items()}).items()))
data["runs"] = sorted([r for r in data["runs"] if r[0] not in by_day] + runs, key=lambda r: r[0])
nights = {}
for s in got["get_sleep"]:
    if not s["nap"] and s["asleep_s"] and s["asleep_s"] > (nights.get(s["local_day"]) or {"asleep_s": 0})["asleep_s"]: nights[s["local_day"]] = s
def clock(t, s):
    off = (s.get("extra") or {}).get("utc_offset_s")
    return datetime.fromisoformat(t).astimezone(ZoneInfo("Europe/Madrid") if off is None else timezone(timedelta(seconds=off))).strftime("%H:%M")
data["sleep"] = merge(data["sleep"], [[d, *(mins(s[k]) for k in ("asleep_s", "deep_s", "rem_s", "light_s", "awake_s")), clock(s["start_at"], s), clock(s["end_at"], s), s["source"]] for d, s in nights.items()], quarter)
points = {}
for p in got["get_daily_metrics"]: points.setdefault(p["metric"], {})[p["day"]] = p["value"]
for key, name in METRICS.items(): data["metrics"][key] = merge(data["metrics"][key], [[d, v] for d, v in points.get(name, {}).items()], quarter)
data["body"] = merge(data["body"], [[d, kg, points.get("body_fat_pct", {}).get(d)] for d, kg in points.get("weight_kg", {}).items()])
if state["status"] == "ok": data["load"] = [[r["day"], r["load"], r["ctl"], r["atl"], r["tsb"]] for r in state["daily_load_14d"]]
synced = {s["provider"]: s["last_sync_at"] for s in single["get_sources"]["sources"]}
for dev in data["devices"]:
    if synced.get(dev["k"]):
        m = datetime.fromisoformat(synced[dev["k"]]).astimezone(ZoneInfo("Europe/Madrid")); dev["sync"] = f"{m.day} {m:%b, %H:%M} Madrid time"
data["pulled"] = as_of.isoformat()
old = json.loads(before); changed = [k for k in data if data[k] != old[k]]
if not changed: print("NOCHANGE"); sys.exit()
text = "{\n" + ",\n".join(f"{json.dumps(k)}:{json.dumps(v, separators=(',', ':'), ensure_ascii=False)}" for k, v in data.items()) + "\n}"
page.write_text(html[:start] + text.replace("</", "<\\/") + html[end:], encoding="utf-8")
print("CHANGED", ", ".join(changed), "- latest sleep", data["sleep"][-1][0], "- devices", [d["sync"] for d in data["devices"]])
