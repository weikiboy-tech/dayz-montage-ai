"""Extract a continuous encounter, dense scene sheets and readable HUD at the same times."""
import argparse
import subprocess
from pathlib import Path


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source", type=Path)
    p.add_argument("start", type=float)
    p.add_argument("end", type=float)
    p.add_argument("--out", type=Path, required=True)
    a = p.parse_args()
    if not 0 <= a.start < a.end:
        p.error("Expected 0 <= start < end")
    a.out.mkdir(parents=True, exist_ok=False)
    common = ["ffmpeg", "-v", "error", "-ss", str(a.start), "-t", str(a.end-a.start),
              "-i", str(a.source)]
    subprocess.run(common+["-map","0:v:0","-map","0:a?","-c:v","libx264","-preset","veryfast",
                           "-crf","17","-c:a","aac",str(a.out/"sequence.mp4")],check=True)
    graph = ("[0:v]split=3[a][b][c];[a]fps=6,scale=420:-2,tile=4x6[s];"
             "[b]fps=2,scale=1280:720,crop=1280:112:0:0,tile=1x8[h];"
             "[c]fps=4,crop=iw*0.33:ih*0.23:0:ih*0.77,scale=360:-2,tile=4x5[m]")
    subprocess.run(common+["-filter_complex",graph,"-map","[s]","-q:v","2",
                           str(a.out/"action-%03d.jpg"),"-map","[h]","-q:v","2",
                           str(a.out/"feed-%03d.jpg"),"-map","[m]","-q:v","2",
                           str(a.out/"ammo-%03d.jpg")],check=True)


if __name__ == "__main__":
    main()
