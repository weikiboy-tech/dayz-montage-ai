"""Generischer Ereignis-Cutter fuer DayZ-Montagen.

Aufruf:
  py -3 tools/cut_from_events.py analysis/dayz_squad_fights_v3_events.json output/DayZ_Squad_Fights_v3.mp4

Liest eine Ereignisliste (events[].src/cin/cout/peak/label) und baut daraus
Titel + Schnitt + Timeline-JSON. Kein fest verdrahteter Clip-Satz: neue
Ereignisse werden nur in die JSON eingetragen.
"""
import json, subprocess, sys
from pathlib import Path

if len(sys.argv) != 3:
    raise SystemExit("python cut.py events.json new-film.mp4")
EV = Path(sys.argv[1])
OUTFILE = Path(sys.argv[2])
if OUTFILE.exists() or OUTFILE.with_suffix(".timeline.json").exists():
    raise SystemExit("Choose a new output name to preserve the existing edit")
OUTFILE.parent.mkdir(parents=True, exist_ok=True)
W, H, FPS = 1280, 720, 60
V = ["-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-r", str(FPS)]
A = ["-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2"]
WORK = Path("work/v3"); WORK.mkdir(parents=True, exist_ok=True)

data = json.loads(EV.read_text(encoding="utf-8-sig"))
events = sorted(data["events"], key=lambda e: e.get("order", 0))
if not events:
    raise SystemExit("No selected events")
for e in events:
    if e.get("kind") not in {"kill", "fight"}:
        raise ValueError(f"Unknown event kind: {e['id']}")
    if e.get("pov_role") == "active_teamfight":
        contact = e.get("contact") or {}
        if (contact.get("action") not in {"fire_at_same_target", "hit_same_target",
                "exchange_fire_with_same_enemy", "contest_visible_enemy_with_mate"}
                or not isinstance(contact.get("time"), (float, int))
                or not float(e["cin"]) <= contact["time"] < float(e["cout"])
                or not str(contact.get("enemy_link") or "").strip()):
            raise ValueError(f"No observable engagement with the same enemy: {e['id']}")
    if (e.get("pov_role") not in {"own_action", "active_teamfight"}
            or not str(e.get("pov_action") or "").strip()
            or not isinstance(e.get("pov_time"), (int, float))
            or not float(e["cin"]) <= e["pov_time"] < float(e["cout"])):
        raise ValueError(f"Unverified POV participation: {e['id']}")
    if not float(e["cin"]) <= float(e["peak"]) < float(e["cout"]):
        raise ValueError(f"Peak outside selected range: {e['id']}")
TITLE = data.get("title", "DayZ – Squad Montage")
SUB = data.get("subtitle", "")


def run(a):
    subprocess.run(a, check=True)


(WORK / "title.txt").write_text(TITLE, encoding="utf-8")
(WORK / "sub.txt").write_text(SUB, encoding="utf-8")
TITLE_DUR = 1.8

run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"color=c=0x0a0d10:s={W}x{H}:r={FPS}",
     "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-t", str(TITLE_DUR),
     "-vf", ("drawtext=fontfile='C\\:/Windows/Fonts/arialbd.ttf':textfile=work/v3/title.txt"
             ":fontcolor=white:fontsize=56:x=(w-text_w)/2:y=(h-text_h)/2-16,"
             "drawtext=fontfile='C\\:/Windows/Fonts/arial.ttf':textfile=work/v3/sub.txt"
             ":fontcolor=0x9fb3c8:fontsize=24:x=(w-text_w)/2:y=(h-text_h)/2+52,"
             "fade=t=in:st=0:d=0.3,fade=t=out:st=1.55:d=0.25"),
     *V, *A, str(WORK / "000.mp4")])

parts = ["000.mp4"]
segments = [dict(id="TITLE", kind="title", timeline_in=0.0, timeline_out=TITLE_DUR, text=TITLE)]
t = TITLE_DUR
for i, e in enumerate(events, 1):
    cin, cout = float(e["cin"]), float(e["cout"])
    dur = round(cout - cin, 3)
    if dur <= 0.2:
        raise SystemExit(f"ungueltige Dauer bei {e['id']}")
    name = f"{i:03d}.mp4"
    run(["ffmpeg", "-v", "error", "-y", "-ss", f"{cin}", "-t", f"{dur}", "-i", e["src"],
         "-vf", (f"scale={W}:{H}:flags=lanczos,"
                 f"fade=t=in:st=0:d=0.10,fade=t=out:st={dur-0.12:.2f}:d=0.12"),
         "-af", f"afade=t=in:st=0:d=0.10,afade=t=out:st={dur-0.12:.2f}:d=0.12",
         *V, *A, str(WORK / name)])
    parts.append(name)
    segments.append(dict(id=e["id"], kind=e.get("kind", "kill"), evidence=e.get("evidence"),
                         source=e["src"].replace("\\", "/"), source_in=cin, source_out=cout,
                         peak_source=e.get("peak"), peak_timeline=round(t + (float(e["peak"]) - cin), 2),
                         timeline_in=round(t, 2), timeline_out=round(t + dur, 2),
                         label=e.get("label"), feed=e.get("feed"), confidence=e.get("confidence")))
    actual = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries",
        "format=duration", "-of", "csv=p=0", str(WORK / name)]))
    t += actual
    segments[-1]["timeline_out"] = round(t, 3)

(WORK / "concat.txt").write_text("".join(f"file '{p}'\n" for p in parts), encoding="utf-8")
run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(WORK / "concat.txt"),
     "-c", "copy", "-movflags", "+faststart", str(OUTFILE)])

kills = [s for s in segments if s["kind"] == "kill"]
fights = [s for s in segments if s["kind"] == "fight"]
multis = [e for e in events if e.get("multikill")]
counts = {
    "events": len(segments) - 1,          # alle geschnittenen Aktionen, nicht nur Kills
    "kills": len(kills),
    "fights": len(fights),
    "multikill_events": len(multis),
    "sources": len({s["source"] for s in segments if s["kind"] != "title"}),
}
timeline = {
    "project": OUTFILE.stem, "title": TITLE, "subtitle": SUB,
    "resolution": [W, H], "fps": FPS,
    "hud": "vollstaendig sichtbar, kein Crop, kein Zoom",
    "audio": "Originalton je Quelle",
    "counts": counts,
    "event_list": str(EV).replace("\\", "/"),
    "segments": segments, "total_duration": round(t, 2),
}
TOUT = OUTFILE.with_suffix(".timeline.json")
TOUT.write_text(json.dumps(timeline, indent=2, ensure_ascii=False), encoding="utf-8")
print(f"ok {round(t,2)} s -> {OUTFILE} | {counts['events']} Aktionen "
      f"({counts['kills']} Kills, {counts['fights']} Gefechte, {counts['multikill_events']} Mehrfachabschuesse), "
      f"{counts['sources']} Quellen")
