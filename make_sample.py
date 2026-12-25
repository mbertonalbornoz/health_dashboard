"""Generate data.sample.json: an invented athlete, from a fixed random seed.

Nothing here comes from a real person. Run it again to get the same file.
"""
import json
import math
import random
from datetime import date, timedelta
from pathlib import Path

rng = random.Random(7)
PULLED = date(2027, 1, 10)
START = date(2026, 1, 1)


def iso(d):
    return d.isoformat()


def ago(n):
    return PULLED - timedelta(days=n)


def noisy(base, spread):
    return round(rng.gauss(base, spread))


# Minutes per day: strength, CrossFit, run, walk, other
days, sessions = {}, []
SPORTS = ["strength", "crossfit", "run", "walk", "other"]
d = START
while d <= PULLED:
    wd, row = d.weekday(), [0, 0, 0, 0, 0]
    if wd in (0, 2, 4) and rng.random() < 0.9:
        row[0] = max(20, noisy(55, 10))
    if wd in (1, 2, 5) and rng.random() < 0.85:
        row[1] = max(12, noisy(35, 9))
    if wd in (3, 6) and rng.random() < 0.6:
        row[2] = max(18, noisy(38, 8))
    if rng.random() < 0.5:
        row[3] = max(10, noisy(30, 9))
    if rng.random() < 0.03:
        row[4] = 45
    if sum(row):
        days[iso(d)] = row
        if d >= ago(13):
            for sport, minutes in zip(SPORTS, row):
                if minutes:
                    hr = {"strength": 98, "crossfit": 141, "run": 139, "walk": 88, "other": 100}[sport] + rng.randint(-5, 5)
                    s = {"d": iso(d), "s": sport, "min": minutes, "hr": hr, "max": hr + rng.randint(18, 34), "src": "sample"}
                    if sport in ("run", "walk"):
                        s["km"] = round(minutes / (5.7 if sport == "run" else 11), 2)
                    sessions.append(s)
    d += timedelta(days=1)
if not any(s["s"] == "strength" for s in sessions):
    raise SystemExit("The sample needs at least one strength session")

runs = []
for n in range(110, 0, -9):
    km = round(rng.uniform(4.2, 9.0), 2)
    runs.append([iso(ago(n)), km, round(km * rng.uniform(318, 362)), rng.randint(134, 152)])

sleep = []
for n in range(89, -1, -1):
    asleep = max(300, noisy(440, 32))
    deep, rem = round(asleep * rng.uniform(0.15, 0.21)), round(asleep * rng.uniform(0.19, 0.25))
    awake = rng.randint(20, 55)
    bed = 22 * 60 + 40 + rng.randint(-25, 35)
    wake = (bed + asleep + awake) % 1440
    sleep.append([iso(ago(n)), asleep, deep, rem, asleep - deep - rem, awake,
                  f"{bed // 60:02d}:{bed % 60:02d}", f"{wake // 60:02d}:{wake % 60:02d}", "sample"])


def series(base, spread, low=0):
    return [[iso(ago(n)), max(low, noisy(base, spread))] for n in range(89, -1, -1)]


metrics = {"hrv": series(70, 7), "rhr": series(52, 2), "ready": series(79, 6), "score": series(80, 6),
           "stress": series(90, 35), "steps": series(9000, 1800, 1000), "vo2": series(48, 0.6)}

body, weeks = [], 40
for i in range(weeks):
    p = i / (weeks - 1)
    body.append([iso(ago(7 * (weeks - 1 - i))), round(84 - 3 * p + rng.uniform(-0.5, 0.5), 1),
                 round(21 - 3 * p + rng.uniform(-0.4, 0.4), 1)])

# One steady run. The route is a drawn curve, not a place.
splits = [[k, 340 + 3 * k + rng.randint(-5, 5), 132 + 2 * k, 1.0] for k in range(1, 7)]
total = sum(s[1] for s in splits)
pts = [[t, round(130 + 14 * t / total + rng.uniform(-3, 3), 1), round(343 + 18 * t / total + rng.uniform(-9, 9)),
        round(20 + 8 * math.sin(t / 260), 1)] for t in range(15, total, 30)]
route, dist, last = [], 0, None
for i in range(160):
    a = i / 159 * 1.7 * math.pi
    xy = (700 + 520 * math.cos(a) + 90 * math.sin(3 * a), 600 + 420 * math.sin(a) + 60 * math.cos(2 * a))
    dist += math.dist(xy, last) if last else 0
    last = xy
    route.append([round(xy[0]), round(xy[1]), round(dist)])
run = {"d": iso(ago(3)), "km": 6.0, "min": round(total / 60), "avg": 139, "max": 151, "pts": pts, "splits": splits,
       "route": route, "h1": [135.0, 345], "h2": [142.0, 357], "decouple": 8.8,
       "zones": [0.0, 6.5, round(total / 60 - 9.5, 1), 3.0, 0.0]}

mpts = [[t, round(min(181, 95 + 65 * (1 - math.exp(-t / 90)) + 20 * t / 1200 + rng.uniform(-3, 3)), 1)]
        for t in range(0, 1201, 12)]
bounds, zones = [95, 114, 133, 152, 171], [0] * 5
for _, bpm in mpts:
    zones[max(0, sum(bpm >= b for b in bounds) - 1)] += 12 / 60
metcon = {"d": iso(ago(1)), "min": 20, "avg": round(sum(p[1] for p in mpts) / len(mpts)),
          "max": round(max(p[1] for p in mpts)), "pts": mpts, "zones": [round(z, 1) for z in zones]}

load, fitness, fatigue = [], 48.0, 52.0
for n in range(13, -1, -1):
    points = round(sum(m * w for m, w in zip(days.get(iso(ago(n)), [0] * 5), (0.6, 1.4, 1.2, 0.2, 0.5))), 1)
    form = round(fitness - fatigue, 1)
    fitness += (points - fitness) / 42
    fatigue += (points - fatigue) / 7
    load.append([iso(ago(n)), points, round(fitness, 1), round(fatigue, 1), form])

logged = len(days)
data = {
    "sample": True, "name": "Sam", "title": "Training dashboard (sample data)",
    "pulled": iso(PULLED), "checked": iso(PULLED),
    "days": days, "sessions": sessions, "runs": runs, "sleep": sleep, "metrics": metrics, "body": body,
    "run": run, "metcon": metcon, "load": load,
    "returnDate": iso(PULLED + timedelta(days=1)), "pattern": [0, 2, 3, 6], "maxHr": 190,
    "goals": {"bodyFat": 16},
    "lifts": [{"n": "Snatch", "pr": 70, "goal": 80}, {"n": "Clean & jerk", "pr": 90, "goal": 100}],
    "context": "This is a sample note about the week.",
    "sleepNote": "This is a sample note about sleep.",
    "injury": "Use this card for anything you are working around. This text is a sample.",
    "thin": "Use this card to say where your data has gaps. This text is a sample.",
    "checklist": ["Trained, or took a planned rest day", "8 hours of sleep", "Drank enough water", "Stretched", "Went outside"],
    "phases": [
        {"n": "Base", "a": "2027-01-11", "b": "2027-02-28", "f": "Easy volume"},
        {"n": "Build", "a": "2027-03-01", "b": "2027-04-25", "f": "Heavier work"},
        {"n": "Compete", "a": "2027-04-26", "b": "2027-07-11", "f": "Sharpen and taper"}],
    "quals": [{"n": "Sample qualifier", "a": "2027-03-08", "b": "2027-03-21"}],
    "deadlines": [
        {"d": "2027-02-15", "n": "Sign-up opens"}, {"d": "2027-03-21", "n": "Qualifier scores due"},
        {"d": "2027-05-03", "n": "Summer sign-up closes"}],
    "comps": [
        {"n": "Spring Sample Games", "short": "Spring", "div": "Sample division", "start": "2027-05-08",
         "end": "2027-05-09", "where": "Sample City", "status": "Planned", "q": "Online qualifier in March.",
         "url": "https://example.com/spring", "site": "example.com"},
        {"n": "Summer Sample Games", "short": "Summer", "div": "Sample division", "start": "2027-07-10",
         "end": "2027-07-11", "where": "Sampleville", "status": "Planned", "q": "Open sign-up.",
         "url": "https://example.com/summer", "site": "example.com"}],
    "memory": [
        {"g": "Goals", "t": "Sample goal one"}, {"g": "Goals", "t": "Sample goal two"},
        {"g": "Rules", "t": "Sample rule"}, {"g": "Health", "t": "Sample health note"},
        {"g": "Preferences", "t": "Sample preference"}, {"g": "Preferences", "t": "Another sample preference"}],
    "devices": [
        {"n": "Apple Watch and Health", "k": "apple", "days": 366, "from": iso(START), "sync": "sample",
         "cov": [["Workouts", min(logged, 366), "crossfit"], ["Weight", weeks, "walk"]]},
        {"n": "Oura", "k": "oura", "days": 90, "from": iso(ago(89)), "sync": "sample",
         "cov": [["Sleep", 90, "sleep"], ["HRV", 90, "hrv"], ["Resting HR", 90, "hr"], ["Readiness", 90, "ready"]]}],
    "photoCredit": 'Photo: <a href="https://unsplash.com/photos/black-barbell-on-tile-flooring-Yuv-iwByVRQ">'
                   "Victor Freitas on Unsplash</a>",
    "text": {"you": "Sample answer", "next": "Sample note about the next session.", "plan": "Sample plan",
             "metcon": "Sample session", "injuryTitle": "Working around", "memory": ["Two sample goals,", "and two sample competitions."],
             "sleepSource": ""},
}
Path(__file__).resolve().with_name("data.sample.json").write_text(
    "{\n" + ",\n".join(f"{json.dumps(k)}: {json.dumps(v, separators=(',', ':'), ensure_ascii=False)}" for k, v in data.items()) + "\n}\n",
    encoding="utf-8")
print("Wrote data.sample.json")
