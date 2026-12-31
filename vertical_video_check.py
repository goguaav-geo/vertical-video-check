"""Export checks using ffprobe metadata and MP4 container headers."""
from fractions import Fraction
from pathlib import Path
import json
import struct
import subprocess


def probe(path: Path) -> dict:
    result = subprocess.run(
        ["ffprobe", "-v", "error", "-show_streams", "-show_format",
         "-of", "json", str(path.resolve())],
        capture_output=True, text=True, check=False,
    )
    if result.returncode:
        raise ValueError(result.stderr.strip() or "ffprobe could not read the file")
    return json.loads(result.stdout)


def faststart(path: Path) -> bool | None:
    """Return whether moov precedes mdat, or None for an unrecognized file."""
    with path.open("rb") as f:
        length = path.stat().st_size
        pos = 0
        while pos + 8 <= length:
            f.seek(pos)
            header = f.read(8)
            size, kind = struct.unpack(">I4s", header)
            minimum = 8
            if size == 1:
                extra = f.read(8)
                if len(extra) != 8:
                    return None
                size = struct.unpack(">Q", extra)[0]
                minimum = 16
            elif size == 0:
                size = length - pos
            if size < minimum or pos + size > length:
                return None
            if kind == b"moov":
                return True
            if kind == b"mdat":
                return False
            pos += size
    return None


def inspect(path: Path, metadata: dict) -> dict:
    streams = metadata.get("streams", [])
    video = next((s for s in streams if s.get("codec_type") == "video"
                  and not s.get("disposition", {}).get("attached_pic")), None)
    audio = next((s for s in streams if s.get("codec_type") == "audio"), None)
    checks = []

    def check(name: str, ok: bool, detail: str) -> None:
        checks.append({"name": name, "ok": bool(ok), "detail": detail})

    check("video stream", video is not None, "present" if video else "missing")
    if video:
        w, h = video.get("width", 0), video.get("height", 0)
        check("dimensions", (w, h) == (1080, 1920), f"{w}x{h}; target 1080x1920")
        check("video codec", video.get("codec_name") == "h264", str(video.get("codec_name")))
        check("pixel format", video.get("pix_fmt") == "yuv420p", str(video.get("pix_fmt")))
        rate = video.get("avg_frame_rate", "0/0")
        try:
            fps = float(Fraction(rate))
        except (ValueError, ZeroDivisionError):
            fps = 0
        check("frame rate available", fps > 0, f"{fps:.3f} fps")
    check("audio stream", audio is not None, "present" if audio else "missing")
    if audio:
        check("audio codec", audio.get("codec_name") == "aac", str(audio.get("codec_name")))
        check("sample rate", str(audio.get("sample_rate")) == "48000",
              f"{audio.get('sample_rate')} Hz")
        check("stereo", audio.get("channels") == 2, f"{audio.get('channels')} channels")
    mp4 = "mp4" in metadata.get("format", {}).get("format_name", "").split(",")
    check("MP4 container", mp4, metadata.get("format", {}).get("format_name", "unknown"))
    if mp4:
        fast = faststart(path)
        check("faststart", fast is True, {True: "moov before mdat", False: "mdat before moov",
                                          None: "could not determine"}[fast])
    return {"file": str(path), "passed": all(c["ok"] for c in checks), "checks": checks}


"""Command-line interface."""
import argparse
import json
from pathlib import Path
import sys


def guide_svg(width: int, height: int, top: float, right: float, bottom: float) -> str:
    if width <= 0 or height <= 0 or any(not 0 <= x < 1 for x in (top, right, bottom)):
        raise ValueError("dimensions must be positive and margins must be in [0, 1)")
    if top + bottom >= 1:
        raise ValueError("top and bottom margins leave no usable area")
    t, r, b = round(height * top), round(width * right), round(height * bottom)
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">
<g fill="#ff3344" fill-opacity="0.22">
<rect width="{width}" height="{t}"/>
<rect y="{height-b}" width="{width}" height="{b}"/>
<rect x="{width-r}" width="{r}" height="{height}"/>
</g>
<rect x="1" y="{t}" width="{max(0,width-r-2)}" height="{height-t-b}" fill="none" stroke="#38ef86" stroke-width="3"/>
</svg>
'''


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Check vertical video deliveries.")
    sub = parser.add_subparsers(dest="command", required=True)
    check = sub.add_parser("inspect", help="Check a video using ffprobe")
    check.add_argument("video", type=Path)
    check.add_argument("--json", action="store_true", help="Print machine-readable results")
    guide = sub.add_parser("guide", help="Write a transparent SVG safe-zone guide")
    guide.add_argument("output", type=Path)
    guide.add_argument("--width", type=int, default=1080)
    guide.add_argument("--height", type=int, default=1920)
    guide.add_argument("--top", type=float, default=0.08)
    guide.add_argument("--right", type=float, default=0.15)
    guide.add_argument("--bottom", type=float, default=0.20)
    args = parser.parse_args(argv)
    try:
        if args.command == "guide":
            svg = guide_svg(args.width, args.height, args.top, args.right, args.bottom)
            with args.output.open("x", encoding="utf-8") as f:
                f.write(svg)
            print(args.output)
            return 0
        report = inspect(args.video, probe(args.video))
        if args.json:
            print(json.dumps(report, indent=2, ensure_ascii=False))
        else:
            for c in report["checks"]:
                print(f"{'PASS' if c['ok'] else 'CHECK'}  {c['name']}: {c['detail']}")
        return 0 if report["passed"] else 1
    except (OSError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
