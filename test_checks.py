import json
from pathlib import Path
import struct
import tempfile
import unittest
from vertical_video_check import faststart, inspect, guide_svg, main


def box(kind, data=b""):
    return struct.pack(">I4s", len(data) + 8, kind) + data


class CheckTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "sample.mp4"

    def test_faststart(self):
        self.path.write_bytes(box(b"ftyp") + box(b"moov") + box(b"mdat"))
        self.assertTrue(faststart(self.path))
        self.path.write_bytes(box(b"ftyp") + box(b"mdat") + box(b"moov"))
        self.assertFalse(faststart(self.path))
        self.path.write_bytes(b"broken")
        self.assertIsNone(faststart(self.path))

    def test_delivery(self):
        self.path.write_bytes(box(b"moov") + box(b"mdat"))
        meta = {"format": {"format_name": "mov,mp4"}, "streams": [
            {"codec_type": "video", "width": 1080, "height": 1920,
             "codec_name": "h264", "pix_fmt": "yuv420p", "avg_frame_rate": "24000/1001"},
            {"codec_type": "audio", "codec_name": "aac", "sample_rate": "48000", "channels": 2},
        ]}
        self.assertTrue(inspect(self.path, meta)["passed"])
        meta["streams"][0]["width"] = 720
        self.assertFalse(inspect(self.path, meta)["passed"])

    def test_missing_streams(self):
        self.assertFalse(inspect(self.path, {"streams": []})["passed"])

    def test_guide(self):
        self.assertIn('width="1080"', guide_svg(1080, 1920, .08, .15, .20))
        with self.assertRaises(ValueError):
            guide_svg(1080, 1920, .8, .15, .2)

    def test_guide_does_not_overwrite(self):
        self.path.write_text("original")
        self.assertEqual(main(["guide", str(self.path)]), 2)
        self.assertEqual(self.path.read_text(), "original")


if __name__ == "__main__":
    unittest.main()
