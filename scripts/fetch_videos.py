"""Restore the video files from the archives. Verify the source bytes before remuxing."""
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "video"
YOUNG_URL = "https://apollojournals.org/alsj/a16/a16salute.mpg"
YOUNG_SHA = "e7274e19eea9cdf18cc229a5314a0a3d07dd63b35c04e2cd127cf06a9f98824f"
# The consecutive 1080p segments containing Armstrong's standing jumps.
SEGMENT_URL = "https://nasaplus.akamaized.net/output/16549-7_{:05d}.ts"
SEGMENT_HASHES = {
    156: "92e1878635fc5508bfef446d9754ff63082b70c12457c72f82a52420f80e6d1a",
    157: "9537f60f1ab341bc3211bb4d6114674dd2dfbc6a4bf0b369f11dfc3bb4b42cc2",
    158: "7b78e9181b24bbbdc8c28277fa02881178c5abe07ff6d8dc6fc19c9e999a4b07",
    159: "8b46a7c879eb37db88323f14cffc03511a82dc328f4e25f6e0b7629d4eebf0d3",
}


def fetch(url, target, digest):
    with urlopen(url, timeout=60) as remote, target.open("wb") as local:
        shutil.copyfileobj(remote, local)
    if hashlib.sha256(target.read_bytes()).hexdigest() != digest:
        raise ValueError(f"Archive checksum mismatch for {url}")


def mp4(source, target, codecs):
    subprocess.run(["ffmpeg", "-v", "error", "-i", source, "-map", "0:v:0", "-map",
                    "0:a:0", *codecs, "-movflags", "+faststart", target], check=True)


def main():
    DEST.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=DEST) as name:
        tmp = Path(name)
        source = tmp / "young-flag-salutes.mpg"
        fetch(YOUNG_URL, source, YOUNG_SHA)
        mp4(source, tmp / "young-flag-salutes.mp4", [
            "-c:v", "libx264", "-crf", "16", "-preset", "medium", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "96k"])
        with (tmp / "armstrong.ts").open("wb") as joined:
            for index, digest in SEGMENT_HASHES.items():
                part = tmp / f"{index}.ts"
                fetch(SEGMENT_URL.format(index), part, digest)
                with part.open("rb") as segment:
                    shutil.copyfileobj(segment, joined)
        mp4(tmp / "armstrong.ts", tmp / "armstrong-jumps.mp4", ["-c", "copy"])
        for filename in ("young-flag-salutes.mpg", "young-flag-salutes.mp4",
                         "armstrong-jumps.mp4"):
            os.replace(tmp / filename, DEST / filename)
    print(f"Verified both archive sources. Wrote the videos to {DEST}")


if __name__ == "__main__":
    main()
