"""Mux BootHush time samples and its matching monitor and 44.1 kHz game mix."""
import argparse
import json
from pathlib import Path
import subprocess


def film(folder, output):
    evidence = folder / "observed"
    video = json.loads((evidence / "run_manifest.json").read_bytes())["video"]
    count = video["captured_frames"]
    if count != 1589 or video["dropped_frames"] or len(list((folder/"panels").glob("*.bmp"))) != count:
        raise ValueError("need the complete 53-second 30 Hz campaign capture")
    # Sample 1 starts at 1/30 s, after the start of the audio timeline.
    graph = ("[0:v]scale=1280:960:flags=neighbor,format=rgb24[game];"
             "[1:v]format=rgb24[monitor];"
             "[game][monitor]hstack=inputs=2:shortest=1,tpad=start=1:color=black,format=yuv420p[out]")
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-nostdin", "-n",
                    "-filter_complex_threads", "2", "-framerate", "30", "-start_number", "0",
                    "-i", evidence/"frames/frame_%04d.ppm",
                    "-framerate", "30", "-start_number", "1", "-i", folder/"panels/%06d.bmp",
                    "-i", evidence/"mix.wav", "-filter_complex", graph, "-map", "[out]", "-map", "2:a",
                    "-c:v", "libx264", "-threads", "3", "-preset", "veryfast", "-crf", "16",
                    "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", output], check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("capture", type=Path)
    parser.add_argument("mp4", type=Path)
    args = parser.parse_args()
    film(args.capture, args.mp4)
