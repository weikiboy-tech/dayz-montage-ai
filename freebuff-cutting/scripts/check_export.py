"""Verify that the source peak of each selected encounter survives the render."""
import argparse
import json
import subprocess
from pathlib import Path

import numpy as np


def decode(path, start, duration=None):
    cmd = ["ffmpeg", "-v", "error", "-ss", str(max(0,start)), "-i", str(path),
           "-map", "0:v:0", "-an", "-vf", "scale=192:108", "-pix_fmt","gray"]
    cmd.extend(["-frames:v","1"] if duration is None else ["-t",str(duration)])
    data = subprocess.check_output(cmd+["-f","rawvideo","-"])
    return np.frombuffer(data,np.uint8).reshape(-1,108,192)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("film",type=Path)
    parser.add_argument("--out",type=Path,required=True)
    args = parser.parse_args()
    timeline = json.loads(args.film.with_suffix(".timeline.json").read_text(encoding="utf-8-sig"))
    results = []
    for row in timeline["segments"]:
        if "source" not in row:
            continue
        peak = row["peak_source"]
        if not row["source_in"] <= peak <= row["source_out"]:
            raise ValueError(f"Peak outside source range for {row['id']}")
        source = decode(row["source"], peak)[0].astype(np.float32)
        t = row["peak_timeline"]
        start = max(row["timeline_in"], t - 0.75)
        stop = min(row["timeline_out"], t + 0.90)
        candidates = decode(args.film, start, stop-start)
        errors = abs(candidates.astype(np.float32)-source).mean(axis=(1,2))
        idx = int(errors.argmin())
        results.append(dict(id=row["id"], source=row["source"], source_peak=peak,
                            film_match=round(start+idx/timeline["fps"],3),
                            mean_pixel_error=round(float(errors[idx]),2)))
    args.out.write_text(json.dumps(results,indent=2))
    print(len(results),"source comparisons; highest mean pixel error:",max(r["mean_pixel_error"] for r in results))


if __name__ == "__main__":
    main()
