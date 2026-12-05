"""Tests for ffmpeg/watcher.py, the job runner inside the FFmpeg container."""
import json
import os
import subprocess
import time
import types


def make_job(data_dir, job_id, args):
    job = data_dir / "jobs" / job_id
    job.mkdir()
    (job / "job.json").write_text(json.dumps({"args": args}))
    return job


def read_result(data_dir, job_id):
    return json.loads((data_dir / "done" / job_id / "result.json").read_text())


class TestProcessJob:
    def test_runs_ffmpeg_in_the_job_folder_and_moves_it_to_done(self, watcher, data_dir, monkeypatch):
        calls = []

        def fake(args, cwd):
            calls.append((args, cwd))
            return types.SimpleNamespace(returncode=0, stderr="ok")
        monkeypatch.setattr(watcher, "run_ffmpeg", fake)
        make_job(data_dir, "a1", ["-i", "input.png", "output.png"])

        assert watcher.process_job("a1", str(data_dir)) is True
        assert calls == [(["-i", "input.png", "output.png"], str(data_dir / "running" / "a1"))]
        assert not (data_dir / "jobs" / "a1").exists()
        assert read_result(data_dir, "a1") == {"returncode": 0, "stderr": "ok", "error": None}

    def test_ffmpeg_failure_is_reported(self, watcher, data_dir, monkeypatch):
        monkeypatch.setattr(watcher, "run_ffmpeg",
                            lambda args, cwd: types.SimpleNamespace(returncode=1, stderr="bad input"))
        make_job(data_dir, "b2", ["-i", "x"])
        watcher.process_job("b2", str(data_dir))
        assert read_result(data_dir, "b2")["returncode"] == 1

    def test_invalid_args_are_not_run(self, watcher, data_dir, monkeypatch):
        monkeypatch.setattr(watcher, "run_ffmpeg", lambda *a: (_ for _ in ()).throw(AssertionError("ran")))
        make_job(data_dir, "c3", "-i input.png; rm -rf /")  # a string, not a list
        watcher.process_job("c3", str(data_dir))
        assert "invalid job" in read_result(data_dir, "c3")["error"]

    def test_missing_job_json_is_an_error(self, watcher, data_dir):
        (data_dir / "jobs" / "d4").mkdir()
        watcher.process_job("d4", str(data_dir))
        assert "invalid job" in read_result(data_dir, "d4")["error"]

    def test_timeout_is_reported(self, watcher, data_dir, monkeypatch):
        def slow(args, cwd):
            raise subprocess.TimeoutExpired("ffmpeg", 60)
        monkeypatch.setattr(watcher, "run_ffmpeg", slow)
        make_job(data_dir, "e5", ["-i", "x"])
        watcher.process_job("e5", str(data_dir))
        assert "longer than" in read_result(data_dir, "e5")["error"]

    def test_job_already_taken_is_skipped(self, watcher, data_dir):
        # e.g. another watcher claimed it first: the rename fails, nothing happens
        assert watcher.process_job("nope", str(data_dir)) is False


class TestProcessPending:
    def test_runs_every_job_oldest_first(self, watcher, data_dir, monkeypatch):
        order = []
        monkeypatch.setattr(watcher, "run_ffmpeg",
                            lambda args, cwd: order.append(args[0]) or types.SimpleNamespace(returncode=0, stderr=""))
        for name, age in (("new", 0), ("old", 100)):
            job = make_job(data_dir, name, [name])
            os.utime(job, (time.time() - age, time.time() - age))
        assert watcher.process_pending(str(data_dir)) == 2
        assert order == ["old", "new"]


class TestCleanupDone:
    def test_removes_only_old_results(self, watcher, data_dir):
        old, new = data_dir / "done" / "old", data_dir / "done" / "new"
        old.mkdir()
        new.mkdir()
        os.utime(old, (time.time() - 3600, time.time() - 3600))
        watcher.cleanup_done(str(data_dir), max_age=600)
        assert not old.exists() and new.exists()
