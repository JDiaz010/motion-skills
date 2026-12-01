"""
assemble — recoverable final video assembly (Remotion in verified chunks + FFmpeg concat + audio mux).

    python production/render/assemble.py <episode_dir> <out.mp4> [--scale 1] [--crf 17] [--chunk 240] [--comp FilmVela]

1. Video is rendered by Remotion in chunks of N frames (muted) into out/chunks/; each chunk is verified
   (ffprobe frame count) and skipped on re-run, so an interruption costs at most one chunk.
2. Audio (narration + bed) is rendered once by Remotion as WAV.
3. Chunks are joined losslessly (concat demuxer), then converted to limited-range BT.709 yuv420p with the
   audio muxed as AAC 192k (the delivery format in docs/QUALITY_CHECKLIST.md).
State lives in out/chunks/assembly.json. Works on Linux and Windows (needs node/npx and ffmpeg on PATH).
"""
import os, sys, json, subprocess, argparse, shutil

NPX = "npx.cmd" if os.name == "nt" else "npx"


def run(cmd, cwd):
    print("+", " ".join(cmd), flush=True)
    subprocess.run(cmd, cwd=cwd, check=True)


def frames_in(path):
    try:
        out = subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0", "-show_entries",
                              "stream=nb_read_frames", "-of", "csv=p=0", path], capture_output=True, text=True).stdout
        return int(out.strip().strip(","))
    except (ValueError, OSError):
        return -1


def total_frames(ep, comp):
    out = subprocess.run([NPX, "remotion", "compositions", "src/index.ts", "--quiet"], cwd=ep, capture_output=True,
                         text=True).stdout
    for line in out.splitlines():
        parts = line.split()
        if parts and parts[0] == comp:                              # "FilmVela  24  1080x1920  1464 (61.00 sec)"
            nums = [int(t) for t in parts if t.isdigit()]
            if nums:
                return nums[-1]
    raise RuntimeError(f"cannot find composition {comp} duration:\n{out}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("episode")
    ap.add_argument("out")
    ap.add_argument("--comp", default="FilmVela")
    ap.add_argument("--scale", default="1")
    ap.add_argument("--crf", default="17")
    ap.add_argument("--chunk", type=int, default=240)
    ap.add_argument("--frames", type=int, help="total frames (default: read from Remotion)")
    a = ap.parse_args()
    ep = os.path.abspath(a.episode)
    cdir = os.path.join(ep, "out", "chunks")
    os.makedirs(cdir, exist_ok=True)
    state_p = os.path.join(cdir, "assembly.json")
    state = json.load(open(state_p)) if os.path.exists(state_p) else {}
    key = f"{a.comp}|{a.scale}|{a.crf}|{a.chunk}"
    if state.get("key") != key:                                     # settings changed: start clean
        for f in os.listdir(cdir):
            os.remove(os.path.join(cdir, f))
        state = {"key": key, "chunks": {}}
    n = a.frames or total_frames(ep, a.comp)
    state["frames"] = n
    starts = list(range(0, n, a.chunk))
    for i, s in enumerate(starts):
        e = min(n, s + a.chunk) - 1
        p = os.path.join(cdir, f"c_{i:03d}.mp4")
        if os.path.exists(p) and frames_in(p) == e - s + 1:
            state["chunks"][str(i)] = "ok"
            continue
        tmp = os.path.join(cdir, f"_tmp_{i:03d}.mp4")
        run([NPX, "remotion", "render", "src/index.ts", a.comp, tmp, f"--frames={s}-{e}", f"--scale={a.scale}", "--muted",
             "--codec=h264", f"--crf={a.crf}", "--x264-preset=slow", "--pixel-format=yuv420p"], ep)
        got = frames_in(tmp)
        if got != e - s + 1:
            raise RuntimeError(f"chunk {i}: {got} frames, expected {e - s + 1}")
        os.replace(tmp, p)
        state["chunks"][str(i)] = "ok"
        json.dump(state, open(state_p, "w"), indent=1)
    audio = os.path.join(cdir, "audio.wav")
    if not os.path.exists(audio):
        run([NPX, "remotion", "render", "src/index.ts", a.comp, audio, "--codec=wav"], ep)
    lst = os.path.join(cdir, "list.txt")
    with open(lst, "w") as fh:
        for i in range(len(starts)):
            fh.write(f"file 'c_{i:03d}.mp4'\n")
    joined = os.path.join(cdir, "joined.mp4")
    run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", joined], cdir)
    if frames_in(joined) != n:
        raise RuntimeError("joined video frame count mismatch")
    out = os.path.abspath(a.out)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    tmp_out = out + ".tmp.mp4"
    run(["ffmpeg", "-v", "error", "-y", "-i", joined, "-i", audio, "-map", "0:v", "-map", "1:a",
         "-vf", "scale=in_range=full:out_range=tv,format=yuv420p", "-c:v", "libx264", "-preset", "slow", "-crf", "16",
         "-profile:v", "high", "-level", "4.1", "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709",
         "-color_trc", "bt709", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", tmp_out], ep)
    os.replace(tmp_out, out)
    state["output"] = out
    json.dump(state, open(state_p, "w"), indent=1)
    print("ASSEMBLED", out, n, "frames")


if __name__ == "__main__":
    main()
