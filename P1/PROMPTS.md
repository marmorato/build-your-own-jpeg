# AI prompt log

Every prompt used with AI in this practice, per exercise.

## Exercise 1 - FastAPI `/health` + Docker

**Tool:** Claude Code (Claude Opus 5.5)

**Prompt:**
> I'm doing exercise 1 of my practice. I need to create an API with FastAPI that has a GET /health endpoint that returns {"status": "ok"}, and then run it inside a Docker container. Can you help me create the main.py, the requirements.txt and the Dockerfile? I'm using Python 3.12. Please add comments so I understand what each part does, and tell me the commands to build and run the container so I can see /docs in the browser.

**What the AI produced:**
- `app/main.py`: FastAPI app with `GET /health` returning `{"status": "ok"}`.
- `requirements.txt`: `fastapi[standard]` pinned (includes Uvicorn and the `fastapi` CLI).
- `Dockerfile`: `python:3.12-slim`, dependencies installed before the code is copied (layer cache), `CMD ["fastapi", "run", ...]` on port 8000.
- `.dockerignore` and the build/run commands.
- Follow-up prompt: *"Move it to the S1 repo: use a `practice1` branch and put the API in `app/main.py`, then rebuild to check it still works."* -> files moved into this repo, Dockerfile updated to `COPY app/` and `fastapi run app/main.py`, `.dockerignore` extended so the S1 files are not sent to the build.

**What I changed by hand:**
- Installed Docker Desktop and enabled Virtual Machine Platform / WSL so Docker could run; nothing changed in the code.

**How it was verified:**
- Tested locally with FastAPI's `TestClient`: `GET /health` -> `200 {"status": "ok"}`, `GET /docs` -> `200`.
- `docker build` + `docker run`, opened http://localhost:8000/docs served from the container, used "Try it out" on `/health` -> `200 {"status": "ok"}`.
- After the move to `app/main.py`: rebuilt the image, ran it, `GET /health` -> `200 {"status": "ok"}`, `GET /docs` -> `200`.
- Screenshot: [`screenshots/ex1.png`](screenshots/ex1.png).

## Exercise 2 - FFmpeg in its own Docker container

**Tool:** Claude Code (Claude Opus 5.5)

**Prompt:**
> Now exercise 2. I need a separate Docker container whose only job is running FFmpeg. It can use the official image or my own Dockerfile. Can you create an ffmpeg/Dockerfile for it? Please keep it small and add comments explaining each line. The idea is that I can run something like "docker run <image> -version" and it prints the FFmpeg version. Also tell me the commands to build and test it.

**What the AI produced:**
- `ffmpeg/Dockerfile`: `alpine:3.22` base, `apk add --no-cache ffmpeg`, `WORKDIR /data`, `ENTRYPOINT ["ffmpeg"]` so the container acts as the `ffmpeg` command, and `CMD ["-version"]` as the default arguments.
- The build/run commands.

**How it was verified:**
- `docker build -t ffmpeg-p1 ffmpeg` -> built successfully (52.3 MB compressed image).
- `docker run --rm ffmpeg-p1 -version` -> `ffmpeg version 6.1.2`.
- `docker run --rm ffmpeg-p1` (no arguments) -> also prints the version, through the default `CMD`.
- Screenshot: [`screenshots/ex2_ffmpeg_version.png`](screenshots/ex2_ffmpeg_version.png).
- `docker run --rm ffmpeg-p1 -hide_banner -encoders | findstr /i "jpeg"` -> the JPEG-related encoders are available (`mjpeg`, `jpeg2000`, `jpegls`, `ljpeg`, `libjxl`, ...). Screenshot: [`screenshots/ex2_encoders.png`](screenshots/ex2_encoders.png).

## Exercise 3 - S1 code split into `app/`, `services/` and `tests/`

**Tool:** Claude Code (Claude Opus 5.5)

**Prompt 1 (proposal only):**
> Now exercise 3. I need to move my S1 code (first_seminar.py and the tests) into a clean structure inside P1: app/ for the API, services/ for my classes, and tests/ for the tests. It shouldn't be one big file copied over, but split into modules that make sense. Before moving anything, can you look at my S1 code and propose a folder structure? Tell me which file each class or function would go into and why. Don't change anything yet, I want to review it first.

**Prompt 2 (my decisions on the proposal):**
> For 1, I prefer to move the files with git mv instead of copying them, so the code isn't duplicated. I'll create a tag s1-final first so the S1 version stays saved. For 2, OK, leave the plot out, but keep the function that calculates the subbands in services/ and leave only the matplotlib part out. For 3, agreed, the menu stays out.

**What the AI produced:**
- `services/`: one module per step. `color.py` (`ColorTranslator`, RGB<->YUV), `dct.py` (`EncoderDecoder`, DCT + quantization), `zigzag.py` (`ZigZag`), `rle.py` (`RLE`), `mini_jpeg.py` (`MiniJPEG`, uses the three previous steps), `dwt.py` (`DWT`), `ffmpeg.py` (`resize`, the only code that calls ffmpeg), `metrics.py` (`psnr_value`, moved from the S1 menu).
- `ColorTranslator` was split because it mixed color conversion, FFmpeg resizing and zigzag; RLE was taken out of `EncoderDecoder`. Class and method names were kept from S1.
- `DWT.show_subbands` (matplotlib plot) removed; new `DWT.subbands(image)` returns the four bands (LL, LH, HL, HH), and `encode` uses it.
- `tests/`: the S1 tests split one file per module, plus `test_api.py` for `/health`. `pytest.ini` moved into P1.
- `first_seminar.py`, the S1 tests and `pytest.ini` were moved with `git mv`; the S1 menu `main.py` stays at the repo root.

**How it was verified:**
- `pytest` from `P1/` -> 61 passed, 2 skipped (the two real-FFmpeg resize tests skip when ffmpeg is not installed on the host). Screenshot: [`screenshots/ex3_pytest.png`](screenshots/ex3_pytest.png).
- Final folder structure (`tree /f`, without `__pycache__`): [`screenshots/ex3_structure.png`](screenshots/ex3_structure.png).
