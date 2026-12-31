# Vertical Video Check

A small command-line tool for checking vertical video exports before publishing. It reads local files with `ffprobe` and generates transparent safe-zone guides for editing timelines.

## Quick start

Install Python 3.10+ and FFmpeg (including `ffprobe`), then:

```bash
python -m pip install .
vertical-video-check inspect my-video.mp4
vertical-video-check inspect my-video.mp4 --json
vertical-video-check guide safe-zone.svg
```

Without installing the package, run `python -m vertical_video_check` from this directory.

## What it checks

The default delivery target is 1080×1920 MP4, H.264, yuv420p, AAC stereo at 48 kHz, with the MP4 metadata before the media data. A valid frame rate is checked without requiring a particular rate. Results reflect container metadata and do not guarantee visual quality or acceptance by a social platform.

Exit codes are 0 for a pass, 1 for a delivery mismatch, and 2 for a usage or read error.

## Safe-zone guides

The transparent SVG defaults to an 8% top margin, 15% right margin and 20% bottom margin. These are adjustable editing guides, and actual interface overlays can vary by device and platform.

```bash
vertical-video-check guide custom.svg --width 1080 --height 1920 --top 0.08 --right 0.15 --bottom 0.20
```

The guide is a separate file. Overlay it in an editor for review and remove it before exporting. Existing files are never overwritten.

## Development

```bash
python -m unittest discover -v
```

Issues and pull requests are welcome. Include the command, expected result and relevant non-private metadata when reporting a problem.

## License

MIT. See [LICENSE](LICENSE).
