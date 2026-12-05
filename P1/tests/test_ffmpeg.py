"""Tests for services/ffmpeg.py (from the S1 Exercise 10 tests)."""
import shutil
from unittest import mock

import pytest
from PIL import Image

from services.ffmpeg import resize


class TestResize:
    def test_builds_correct_ffmpeg_command(self):
        with mock.patch("subprocess.run") as run:
            resize("in.png", "out.png", 4)
        args = run.call_args[0][0]
        assert args[0] == "ffmpeg"
        assert "scale=iw/4:ih/4" in args
        assert args[-1] == "out.png"
        assert run.call_args[1].get("check") is True

    @pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="ffmpeg not installed")
    def test_real_resize_halves_size(self, tmp_path):
        src = tmp_path / "in.png"
        dst = tmp_path / "out.png"
        Image.new("RGB", (64, 32), (10, 20, 30)).save(src)
        resize(str(src), str(dst), 2)
        assert Image.open(dst).size == (32, 16)

    @pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="ffmpeg not installed")
    def test_resize_overwrites_existing_output(self, tmp_path):
        # Running it twice must not hang asking "Overwrite? [y/N]"
        src = tmp_path / "in.png"
        dst = tmp_path / "out.png"
        Image.new("RGB", (64, 32)).save(src)
        Image.new("RGB", (5, 5)).save(dst)
        resize(str(src), str(dst), 2)
        assert Image.open(dst).size == (32, 16)
