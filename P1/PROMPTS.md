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

## Exercise 4 - API endpoints using `services/`

**Tool:** Claude Code (Claude Opus 5.5)

**Prompt:**
> Now exercise 4. I need to add four endpoints to the API, using the code I already have in services/ (I don't want the logic inside the routes): 1. POST /color/rgb-to-yuv → receives JSON with r, g, b (0-255) and returns JSON with y, u, v. 2. POST /image/resize → I upload an image with the new width and height, and it returns the resized image. 3. POST /image/chroma → I upload an image and choose 4:4:4, 4:2:2 or 4:2:0, and it returns the image with that chroma subsampling applied. 4. POST /jpeg/encode → I upload an image and a quality value, it runs my mini-JPEG and returns the size and the PSNR. Please add a short description to each endpoint so it looks clear in /docs, and validate the inputs (for example r, g, b between 0 and 255). Also update the Dockerfile and requirements.txt so it works inside the container, since now it needs services/ and libraries like numpy and pillow. Tell me how to test each one in /docs.

**Decision asked by the AI:** the API container has no FFmpeg (it lives in the separate container from exercise 2). Options: Python libraries, FFmpeg inside the API image, or calling the FFmpeg container. **I chose Python libraries** (Pillow for resize, numpy for chroma); the FFmpeg container stays for a later exercise.

**What the AI produced:**
- `app/main.py`: the four routes, which only read the inputs, call `services/` and build the response. `app/schemas.py`: Pydantic models (`RGB` with `r`, `g`, `b` limited to 0-255, `YUV`, `ChromaMode` dropdown, `JPEGResult`).
- `services/images.py` (new): open uploaded bytes as an image (400 error if it is not one), save as PNG, convert to RGB with transparent pixels as white, bicubic resize.
- `services/chroma.py` (new): `ChromaSubsampler` converts to YUV with the existing `ColorTranslator`, averages U and V over 1x2 (4:2:2) or 2x2 (4:2:0) pixel groups, and converts back to RGB.
- `services/mini_jpeg.py`: new `to_grayscale(image)` (taken out of `load_image`) and `evaluate(image, quality)` (encode + decode, returns RLE pairs, MSE and PSNR, like S1 exercise 8).
- Validation: out-of-range values, a wrong mode or a missing field -> 422; a file that is not an image -> 400; resize limited to 8000 px per side; an infinite PSNR (identical image) is returned as `null`, since JSON has no infinity.
- `requirements.txt`: numpy, scipy, pillow, PyWavelets added, same versions as the local venv. `Dockerfile`: also copies `services/`.

**What the AI fixed during testing:**
- Two chroma tests were too strict: with full-range random colours, clipping to 0-255 moves U/V slightly. Replaced with exact tests of the averaging step and a mid-range colour test.
- The chroma route dropped transparency to the hidden pixel colour (often black); changed to composite on white, like Mini-JPEG.

**How it was verified:**
- `pytest` -> 109 passed, 2 skipped (new tests for `images`, `chroma`, `MiniJPEG.evaluate` and every endpoint, including invalid inputs).
- Built and ran the Docker image and called each endpoint with `curl` and `images/original.png`: `/color/rgb-to-yuv` red -> `y=76.245`, `r=300` -> 422; `/image/resize` -> 200x100 PNG; `/image/chroma` 4:2:0 and 4:2:2 -> PNG of the same size; `/jpeg/encode` quality 50 -> 107,690 RLE pairs and PSNR 37.31 dB, the same values as the S1 README (exercise 8).
- `/docs`, `POST /color/rgb-to-yuv` with `{"r": 255, "g": 0, "b": 0}` -> 200, `y=76.245, u=-37.518, v=156.825`. Screenshots: [`screenshots/ex4_rgb_to_yuv_request.png`](screenshots/ex4_rgb_to_yuv_request.png), [`screenshots/ex4_rgb_to_yuv_response.png`](screenshots/ex4_rgb_to_yuv_response.png).
- `/docs`, `POST /image/resize` with `original.png`, `width=200`, `height=100` -> 200, `image/png` shown in the response. Screenshots: [`screenshots/ex4_resize_request.png`](screenshots/ex4_resize_request.png), [`screenshots/ex4_resize_response.png`](screenshots/ex4_resize_response.png).
- `/docs`, `POST /image/chroma` with `original.png` -> 200, `image/png` of the same size. Screenshots: [`screenshots/ex4_chroma_444.png`](screenshots/ex4_chroma_444.png) (mode 4:4:4), [`screenshots/ex4_chroma_420.png`](screenshots/ex4_chroma_420.png) (mode 4:2:0).
- `/docs`, `POST /jpeg/encode` with `original.png`, `quality=50` -> 200, 18,750 blocks, 107,690 RLE pairs (vs 1,200,000 pixels), MSE 12.08, PSNR 37.31 dB. Screenshot: [`screenshots/ex4_jpeg_encode_q50.png`](screenshots/ex4_jpeg_encode_q50.png).
- Same with `quality=90` -> 178,369 RLE pairs, MSE 0.96, PSNR 48.29 dB: higher quality gives a bigger output (+66% RLE pairs) and +11 dB PSNR. Screenshot: [`screenshots/ex4_jpeg_encode_q90.png`](screenshots/ex4_jpeg_encode_q90.png).

## Exercise 5 - API and FFmpeg containers working together

**Tool:** Claude Code (Claude Opus 5.5)

**Prompt:**
> ex 5 I've decided to use a shared volume mounted at /data: the API writes a job file into /data/jobs, and a small script in the FFmpeg container watches that folder, runs ffmpeg and writes the result. The API waits for the result (with a timeout so it doesn't wait forever).

**Decisions asked by the AI:**
- Which endpoints use the FFmpeg container -> **new endpoints** `/ffmpeg/resize` and `/ffmpeg/jpeg`; the ex4 endpoints stay in Python, so both versions can be compared.
- Watcher language -> **Python** (`python3` added to the FFmpeg image).

**What the AI produced:**
- Job protocol: each job is a folder that moves `/data/tmp` -> `/data/jobs` -> `/data/running` -> `/data/done` with `os.rename`, which is atomic, so neither container ever sees a half-written job. `job.json` holds the ffmpeg arguments as a list, run without a shell.
- `ffmpeg/watcher.py`: polls `/data/jobs` every 0.2 s, claims a job, runs `ffmpeg` inside its folder (60 s limit), writes `result.json` and moves the job to `done/`; deletes results nobody collected after 10 min.
- `ffmpeg/Dockerfile`: adds `python3` and `watcher.py`; the entrypoint is still `ffmpeg`, so exercise 2 (`docker run ffmpeg-p1 -version`) still works.
- `services/ffmpeg.py`: `run_job` (write job, publish, wait with timeout, read result, clean up; takes the job back if it was never started), the ffmpeg commands, `resize` and `jpeg_report` (file size + PSNR, like S1 exercise 8).
- Endpoints: `POST /ffmpeg/resize` (PNG) and `POST /ffmpeg/jpeg` (`quality` 2-31 = `-q:v`, optional `gray`; returns size in bytes and PSNR). FFmpeg failure -> 502, no answer in time -> 504.
- `compose.yaml`: services `api` and `ffmpeg`, named volume `shared` mounted at `/data` in both, `FFMPEG_TIMEOUT=30`.
- Tests: `conftest.py` runs the real watcher code in a thread on a temp folder with a Pillow-based fake ffmpeg, so the whole queue is tested without Docker; `test_watcher.py`, new `test_ffmpeg.py`, and API tests for 400/422/502/504.

**How it was verified:**
- `pytest` -> 138 passed, 2 skipped (the two real-ffmpeg tests skip on a host without ffmpeg).
- `docker compose up --build` -> both images built, network and both containers created; `ffmpeg-1` logs `watching /data/jobs` and `api-1` starts Uvicorn on port 8000. Screenshot: [`screenshots/ex5_compose_up.png`](screenshots/ex5_compose_up.png).
- In `/docs`, `POST /ffmpeg/resize` and `POST /ffmpeg/jpeg` -> each request appears in the logs as a job in `ffmpeg-1` (`returncode=0 error=None`) followed by `200 OK` in `api-1`. Screenshot: [`screenshots/ex5_logs.png`](screenshots/ex5_logs.png).
- `docker compose up --build`: `/ffmpeg/resize` 250x300 -> 200 PNG in 0.47 s; `/ffmpeg/jpeg` with `gray=true` on `original.png`: q=2 -> 121,723 B, 50.10 dB; q=10 -> 60,044 B, 37.63 dB; q=31 -> 35,195 B, 31.48 dB (S1 README: 50.50 / 37.68 / 31.45 dB). Watcher log shows each job with `returncode=0`, and `/data/{tmp,jobs,running,done}` are empty afterwards.
- `docker compose stop ffmpeg` -> the request answers 504 after 30 s and leaves nothing in `/data`; after `docker compose start ffmpeg` -> 200 again.
- `docker run --rm ffmpeg-p1 -version` still prints `ffmpeg version 6.1.2`.
