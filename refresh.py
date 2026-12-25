"""Pull new numbers from Tarin into data.json, rebuild index.html and open it.

    uv run refresh.py

Claude Code only makes the Tarin calls. This script reads Tarin's raw responses
from the event stream, so no number is ever retyped by the model. Your plan,
notes, injury and competitions are not touched, nor are the detailed "run" and
"metcon" charts. The previous file is kept as data.backup.json.
"""
import json
import os
import shutil
import subprocess
import sys
import webbrowser
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

HERE = Path(__file__).resolve().parent
DATA = HERE / "data.json"
BACKUP = HERE / "data.backup.json"
PREFIX = "mcp__claude_ai_Tarin__"
TOOLS = ["get_sources", "get_activities", "get_sleep", "get_daily_metrics", "get_training_state"]
METRICS = {"hrv": "hrv_rmssd_ms", "rhr": "resting_hr_bpm", "ready": "readiness_score", "score": "sleep_score",
           "stress": "stress_high_min", "steps": "steps", "vo2": "vo2max"}
SPORTS = ["strength", "crossfit", "run", "walk", "other"]  # column order in data["days"]
SPORT_NAMES = {"traditional strength training": "strength", "functional strength training": "strength",
               "cross training": "crossfit", "running": "run", "walking": "walk", "hiking": "walk"}
RECHECK_DAYS = 3  # recent days can still change after a late sync


def fetch(days):
    """Return {tool name: parsed response} for one round of Tarin calls."""
    names = ", ".join([*METRICS.values(), "weight_kg", "body_fat_pct"])
    prompt = (f"Call each of these Tarin tools exactly once, then reply DONE: get_sources with no arguments; "
              f"get_activities with days={days}; get_sleep with days={days}; get_daily_metrics with days={days} "
              f"and metrics {names}; get_training_state with no arguments.")
    command = ["claude", "-p", prompt, "--output-format", "stream-json", "--verbose", "--no-session-persistence",
               "--setting-sources", "",  # no hooks or plugins, which could shorten the responses
               "--tools", "ToolSearch", "--allowedTools", ",".join(PREFIX + t for t in TOOLS)]
    try:
        done = subprocess.run(command, cwd=HERE, stdin=subprocess.DEVNULL, capture_output=True, text=True,
                              timeout=600, env={**os.environ, "MAX_MCP_OUTPUT_TOKENS": "500000",
                                                # Wait for the Tarin connector before the first request
                                                "MCP_CONNECTION_NONBLOCKING": "0"})
    except FileNotFoundError:
        sys.exit("The claude command was not found. Install Claude Code first.")
    except subprocess.TimeoutExpired:
        sys.exit("Claude took more than 10 minutes. data.json was not changed.")

    calls, results, final = {}, {}, ""
    for line in done.stdout.splitlines():
        event = json.loads(line)
        if event["type"] == "result":
            final = str(event.get("result", ""))
        content = (event.get("message") or {}).get("content")
        for block in content if isinstance(content, list) else []:
            if block["type"] == "tool_use":
                calls[block["id"]] = (block["name"].removeprefix(PREFIX), block["input"])
            elif block["type"] == "tool_result":
                tool, args = calls[block["tool_use_id"]]
                if tool not in TOOLS or block.get("is_error"):
                    continue
                if args.get("days", days) != days:
                    sys.exit(f"{tool} was called with the wrong window. data.json was not changed; run again.")
                body = block["content"]
                text = body if isinstance(body, str) else "".join(part.get("text", "") for part in body)
                try:
                    results[tool] = json.loads(text)
                except json.JSONDecodeError:
                    sys.exit(f"{tool} returned something unreadable. data.json was not changed.\n{text[:300]}")
    missing = [t for t in TOOLS if t not in results]
    if missing:
        sys.exit(f"No answer from: {', '.join(missing)}. data.json was not changed.\n{final}\n{done.stderr}".strip())
    for tool in ("get_activities", "get_sleep", "get_daily_metrics"):
        first, last = (date.fromisoformat(results[tool][k]) for k in ("from", "to"))
        if (last - first).days + 1 < days:
            sys.exit(f"{tool} only covered {first} to {last}. data.json was not changed.")
    return results


def merge(old_rows, new_rows, first_day=""):
    """Rows start with a date. New rows replace old ones for the same date."""
    rows = {r[0]: r for r in old_rows} | {r[0]: r for r in new_rows}
    return [rows[d] for d in sorted(rows) if d >= first_day]


def clock(instant, offset):
    moment = datetime.fromisoformat(instant)
    zone = timezone(timedelta(seconds=offset)) if offset is not None else None  # None: this computer's zone
    return moment.astimezone(zone).strftime("%H:%M")


def minutes(seconds):
    return round((seconds or 0) / 60)


def update(data, got):
    state = got["get_training_state"]
    today = state["as_of"]
    quarter = (date.fromisoformat(today) - timedelta(days=89)).isoformat()
    fortnight = (date.fromisoformat(today) - timedelta(days=13)).isoformat()

    # Workouts. Days Tarin returns nothing for keep what they had.
    activities = got["get_activities"]["activities"]
    if len(activities) >= 500:
        sys.exit("Tarin returned its maximum of 500 workouts, so some may be missing. data.json was not changed.")
    sessions, day_rows, runs = [], {}, []
    for a in sorted(activities, key=lambda a: a["start_at"]):
        day, sport = a["local_day"], SPORT_NAMES.get(a["sport"], "other")
        km = round(a["distance_m"] / 1000, 2) if a["distance_m"] and sport in ("run", "walk") else None
        sessions.append({"d": day, "s": sport, "min": minutes(a["duration_s"]), "km": km,
                         "hr": a["avg_hr"], "max": a["max_hr"], "src": a["source"]})
        day_rows.setdefault(day, [0] * len(SPORTS))[SPORTS.index(sport)] += a["duration_s"]
        if sport == "run" and km and km >= 4:
            runs.append([day, km, a["duration_s"], a["avg_hr"]])
    kept = [s for s in data["sessions"] if s["d"] not in day_rows]
    data["sessions"] = sorted((s for s in kept + sessions if s["d"] >= fortnight), key=lambda s: s["d"])
    data["days"] = dict(sorted((data["days"] | {d: [minutes(s) for s in row] for d, row in day_rows.items()}).items()))
    data["runs"] = sorted([r for r in data["runs"] if r[0] not in day_rows] + runs, key=lambda r: r[0])

    # Sleep: the longest session of each day, without naps.
    nights = {}
    for s in got["get_sleep"]["sleep"]:
        if not s["nap"] and s["asleep_s"] and s["asleep_s"] > (nights.get(s["local_day"]) or {"asleep_s": 0})["asleep_s"]:
            nights[s["local_day"]] = s
    rows = []
    for day, s in nights.items():
        offset = (s.get("extra") or {}).get("utc_offset_s")
        rows.append([day, *(minutes(s[k]) for k in ("asleep_s", "deep_s", "rem_s", "light_s", "awake_s")),
                     clock(s["start_at"], offset), clock(s["end_at"], offset), s["source"]])
    data["sleep"] = merge(data["sleep"], rows, quarter)

    # Daily metrics and weigh-ins
    points = {}
    for p in got["get_daily_metrics"]["points"]:
        points.setdefault(p["metric"], {})[p["day"]] = p["value"]
    for key, name in METRICS.items():
        data["metrics"][key] = merge(data["metrics"][key], [[d, v] for d, v in points.get(name, {}).items()], quarter)
    fat = points.get("body_fat_pct", {})
    data["body"] = merge(data["body"], [[d, kg, fat.get(d)] for d, kg in points.get("weight_kg", {}).items()])

    if state["status"] == "ok":
        data["load"] = [[r["day"], r["load"], r["ctl"], r["atl"], r["tsb"]] for r in state["daily_load_14d"]]

    synced = {s["provider"]: s["last_sync_at"] for s in got["get_sources"]["sources"]}
    for device in data["devices"]:
        if synced.get(device["k"]):
            moment = datetime.fromisoformat(synced[device["k"]]).astimezone(ZoneInfo("Europe/Madrid"))
            device["sync"] = f"{moment.day} {moment:%b, %H:%M} Madrid time"
    data["pulled"] = today


def main():
    if not DATA.exists():
        sys.exit("data.json is missing. Copy data.sample.json to data.json first.")
    text = DATA.read_text(encoding="utf-8")
    old, data = json.loads(text), json.loads(text)
    if old.get("sample"):
        sys.exit("data.json still holds the sample data. Set sample to false first.")

    gap = max(0, (date.today() - date.fromisoformat(old["pulled"])).days)
    days = min(365, gap + RECHECK_DAYS)
    print(f"Asking Tarin for the last {days} days...", flush=True)
    update(data, fetch(days))

    changed = [k for k in data if data[k] != old[k]]
    if changed:
        shutil.copy2(DATA, BACKUP)
        rows = (f"{json.dumps(k)}: {json.dumps(v, separators=(',', ':'), ensure_ascii=False)}" for k, v in data.items())
        temporary = DATA.with_name("data.json.tmp")
        temporary.write_text("{\n" + ",\n".join(rows) + "\n}\n", encoding="utf-8")
        temporary.replace(DATA)
        print("Updated:", ", ".join(changed))
    else:
        print("Already up to date.")
    for device in data["devices"]:
        print(f"  {device['n']}: last synced {device['sync']}")

    subprocess.run([sys.executable, str(HERE / "build.py")], check=True)
    webbrowser.open((HERE / "index.html").as_uri())


if __name__ == "__main__":
    main()
