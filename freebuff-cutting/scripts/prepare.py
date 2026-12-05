"""Build two independent, time-aligned review passes from raw DayZ video."""
import argparse
import json
import subprocess
from pathlib import Path


def inventory(inputs):
    paths = set()
    for path in inputs:
        if not path.exists():
            raise FileNotFoundError(path)
        paths.update(p.resolve() for p in (path.rglob("*") if path.is_dir() else [path])
                     if p.is_file() and p.suffix.lower() in {".mp4", ".mkv", ".mov", ".webm"})
    if not paths:
        raise ValueError("No video sources found")
    return sorted(paths)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("inputs", nargs="+", type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()
    sources = inventory(args.inputs)
    args.out.mkdir(parents=True, exist_ok=False)
    windows = []
    for i, source in enumerate(sources, 1):
        folder = args.out / f"source-{i:03}"
        folder.mkdir()
        info = json.loads(subprocess.check_output([
            "ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", str(source)]))
        (folder / "streams.json").write_text(json.dumps(info, indent=2), encoding="utf-8")
        duration = float(info["format"]["duration"])
        # A separate full-width HUD pass preserves feed-only outcomes during inventory.
        graph = ("[0:v:0]split=2[a][b];"
                 "[a]fps=2:round=up,scale=256:-2,tile=6x6[scene];"
                 "[b]fps=1:round=up,scale=1280:720,crop=1280:106:0:0,tile=1x18[hud]")
        subprocess.run(["ffmpeg","-v","error","-nostdin","-i",str(source),"-filter_complex",graph,
                        "-map","[scene]","-q:v","3",str(folder/"scene-%04d.jpg"),
                        "-map","[hud]","-q:v","2",str(folder/"hud-%04d.jpg")], check=True)
        for n,start in enumerate(range(0, int(duration + 0.999999), 18), 1):
            scene = folder/f"scene-{n:04}.jpg"
            hud = folder/f"hud-{n:04}.jpg"
            windows.append(dict(source=str(source), start=start, end=min(start+18,duration),
                                scene=str(scene.resolve()) if scene.exists() else None,
                                hud=str(hud.resolve()) if hud.exists() else None, status="pending"))
        print(i, source.name, flush=True)
    (args.out/"review.json").write_text(json.dumps(windows,indent=2),encoding="utf-8")


if __name__ == "__main__":
    main()
