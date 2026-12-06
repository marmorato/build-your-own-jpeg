# P1 - JPEG as a Service

A FastAPI app that exposes the Seminar 1 JPEG code, running in Docker as two containers:

- **`api`**: the FastAPI app.
- **`ffmpeg`**: runs FFmpeg jobs sent by the API.

The AI prompts used for each exercise are logged in [PROMPTS.md](PROMPTS.md).
## Prerequisites

Docker Desktop must be installed and running. All commands below should be executed from the `P1/` directory unless otherwise stated.

## Run

From this `P1/` folder:

```bash
docker compose up --build
```

Then open **http://localhost:8000/docs**. Stop with `Ctrl+C` and `docker compose down`.

## Endpoints

| Endpoint | Does |
|---|---|
| `GET /health` | Checks that the API is up |
| `POST /color/rgb-to-yuv` | RGB (0-255) → YUV |
| `POST /image/resize` | Resizes an image (Pillow) |
| `POST /image/chroma` | Applies 4:4:4, 4:2:2 or 4:2:0 chroma subsampling |
| `POST /jpeg/encode` | Mini-JPEG: size in RLE pairs + PSNR |
| `POST /ffmpeg/resize` | Resizes an image in the FFmpeg container |
| `POST /ffmpeg/jpeg` | FFmpeg JPEG: file size + PSNR |
| `POST /battle` | Compares JPEG and JPEG2000 at a target file size, returning PSNR and SSIM |


## API examples

The following commands assume the API is running at `http://localhost:8000` and are executed from the `P1/` directory.

The examples use the original image from Seminar 1, located at `../seminarOldContent/images/original.png`.

### Health check

```bash
curl http://localhost:8000/health
```

### RGB to YUV

```bash
curl -X POST http://localhost:8000/color/rgb-to-yuv \
  -H "Content-Type: application/json" \
  -d '{"r":255,"g":0,"b":0}'
```

### Resize image

```bash
curl -X POST http://localhost:8000/image/resize \
  -F "file=@../seminarOldContent/images/original.png" \
  -F "width=200" \
  -F "height=100" \
  -o resized.png
```

### Chroma subsampling

```bash
curl -X POST http://localhost:8000/image/chroma \
  -F "file=@../seminarOldContent/images/original.png" \
  -F "mode=4:2:0" \
  -o chroma.png
```

### Mini-JPEG compression

```bash
curl -X POST http://localhost:8000/jpeg/encode \
  -F "file=@../seminarOldContent/images/original.png" \
  -F "quality=50"
```

### FFmpeg resize

```bash
curl -X POST http://localhost:8000/ffmpeg/resize \
  -F "file=@../seminarOldContent/images/original.png" \
  -F "width=200" \
  -F "height=100" \
  -o ffmpeg_resized.png
```

### FFmpeg JPEG compression

```bash
curl -X POST http://localhost:8000/ffmpeg/jpeg \
  -F "file=@../seminarOldContent/images/original.png" \
  -F "quality=10" \
  -F "gray=false"
```

### JPEG vs JPEG2000 battle

```bash
curl -X POST http://localhost:8000/battle \
  -F "file=@../seminarOldContent/images/original.png" \
  -F "target_size=500000"
```

The `/battle` endpoint returns JSON containing the actual compressed file size, PSNR, and SSIM for each codec. The requested target size is approximate and may not always be achievable.

## Structure

```text
app/              FastAPI routes, request validation and response schemas
services/         Image processing, JPEG, JPEG2000 and quality metrics
tests/            Unit tests, API tests and FFmpeg integration tests
ffmpeg/           FFmpeg container: Dockerfile and watcher.py
screenshots/      Evidence of the exercises and test results
compose.yaml      Docker Compose services: api, ffmpeg and tests
Dockerfile        Production API image
Dockerfile.test   Separate image for running automated tests
requirements.txt  Python dependencies
pytest.ini        Pytest configuration
PROMPTS.md        AI prompts, decisions and verification results
```

The original Seminar 1 material not used by P1 is kept in [`../seminarOldContent/`](../seminarOldContent/).


## Architecture

The application uses two main containers managed by Docker Compose. The API receives HTTP requests and handles input validation, while the FFmpeg container processes compression and image conversion jobs.

Both containers share a Docker volume mounted at `/data`. The API writes jobs to the shared volume, and `watcher.py` processes them using FFmpeg. The API then retrieves the results.



```mermaid
flowchart TD
    Client["Client"]

    subgraph API["API Container"]
        FastAPI["FastAPI"]
        Services["Python Services"]
        FastAPI --> Services
    end

    Volume[("Shared Volume /data")]

    subgraph FF["FFmpeg Container"]
        Watcher["watcher.py"]
        Encoder["FFmpeg"]
        Watcher --> Encoder
    end

    subgraph Testing["Tests Container"]
        Pytest["pytest"]
    end

    Client -->|Request| FastAPI
    FastAPI -->|Response| Client

    Services -->|Jobs| Volume
    Volume -->|Jobs| Watcher
    Encoder -->|Results| Volume
    Volume -->|Results| Services

    Pytest -.->|Tests API| FastAPI
    Pytest -.->|Integration tests| Volume
```

All three containers run as a non-root user (UID 10001).

The FFmpeg container includes a healthcheck that monitors a heartbeat file updated by `watcher.py`. Docker Compose waits until the FFmpeg service is healthy before starting the API and test services.

Solid arrows represent the normal application workflow, while dashed arrows indicate testing relationships.


The project also includes a separate testing container. It runs pytest with coverage and can use the FFmpeg container for integration tests.

## Tests
Automated tests were implemented throughout the previous exercises using pytest and FastAPI's TestClient.

The recommended way to run the complete test suite is through Docker, which includes the required dependencies, FFmpeg integration tests, and code coverage measurement.

From the `P1/` directory:

```bash
docker compose run --build --rm tests
```

For local testing, install the dependencies and pytest:

```bash
pip install -r requirements.txt pytest
python -m pytest
```

The final Docker execution completed with 151 passed, 0 skipped, and 99% code coverage.

## Exercises

### 1. API with `/health` in Docker
Screenshot: [ex1](screenshots/ex1.png)

### 2. FFmpeg container
`docker run --rm ffmpeg-p1 -version`

Screenshots: [version](screenshots/ex2_ffmpeg_version.png), [encoders](screenshots/ex2_encoders.png)

### 3. Seminar 1 code split into `app/`, `services/`, `tests/`
Screenshots: [pytest](screenshots/ex3_pytest.png), [structure](screenshots/ex3_structure.png)

### 4. Endpoints
Screenshots:
- [RGB → YUV](screenshots/ex4_rgb_to_yuv_response.png)
- [resize](screenshots/ex4_resize_response.png)
- chroma: [4:4:4](screenshots/ex4_chroma_444.png), [4:2:0](screenshots/ex4_chroma_420.png)
- Mini-JPEG: [q50](screenshots/ex4_jpeg_encode_q50.png), [q90](screenshots/ex4_jpeg_encode_q90.png)

### 5. API and FFmpeg containers working together


We linked the API and FFmpeg container together using a common data volume (/data) for data transfer, rather than using networking. As part of its functionality, the API stores an image and job.json file into a temporary folder. This is then transferred to the jobs folder when everything is set up. Within the FFmpeg container there is a mini python program which scans for new folders every 0.2 seconds. It processes the job within FFmpeg and then stores the finished product into a ‘done’ folder. Finally, the API collects this information and removes the job folder.

This method was favoured as it is simple to implement and neither container needs to know the other’s IP address. Extra ports do not need to be opened. Although we looked at using the Docker socket, we decided against this as it would allow the API to have too much influence over Docker and therefore potentially present a security risk. We also analysed the possibility of setting up an HTTP server in the FFmpeg container. However, as the shared volume already provides the required functionality we did not feel this was necessary.

Whilst using this method, the API must continually scan for the outcome of a job which slightly increases processing time. Should the python program malfunction then the API will not recognise this until 30 seconds later and will return a 504 error. Despite this, for this project we believe that this is a suitable method as it is uncomplicated, and also maintains both a good level of security and separation between the containers. For a genuine service dealing with numerous requests however, we would likely implement a message queue.


### 6. POST /battle

This endpoint receives an image and a target file size in bytes. It uses FFmpeg to compress the image with JPEG and JPEG2000, trying different quality settings to find an output close to the requested size.
It then compares each reconstructed image with the original using PSNR and SSIM.

Limitations:

- The target file size is approximate, not guaranteed.

- Compression is limited to the quality settings tested by the implementation (2 to 31).

- If the requested size cannot be reached within this range, the endpoint returns the closest result it found.

- File sizes may differ between codecs, so quality comparisons should also take the actual output sizes into account.

For example, when testing a target size of 500,000 bytes, JPEG produced a 464,734-byte file and JPEG2000 produced a 502,289-byte file. Both codecs returned valid PSNR and SSIM values, but neither was guaranteed to match the target exactly.
---

The Seminar 1 material that P1 doesn't use is in [`../seminarOldContent/`](../seminarOldContent/).

### 7.Tests
The API is tested using pytest and FastAPI's TestClient. The tests cover the API endpoints, input validation, error handling, image processing, and FFmpeg job execution.

The project includes a separate `Dockerfile.test` to run the test suite inside Docker without adding testing dependencies to the production API image. This testing image uses Python 3.12 and includes pytest, pytest-cov, and FFmpeg.

To run all tests with coverage from the `P1/` directory:

```bash
docker compose run --build --rm tests
```

The test container is temporary and is removed after execution. It uses the shared Docker volume to communicate with the FFmpeg container.

The tests include:
- Unit tests for image processing and compression functions.
- API tests using FastAPI's TestClient.
- Tests using a simulated FFmpeg worker to verify job handling and error responses.
- Tests that execute FFmpeg directly.
- An integration test for `/battle` using the real FFmpeg container.
- Tests checking that the target-size search selects the closest result among the tested compression settings.

**Final results:** 151 passed, 0 skipped, 99% code coverage.

Initially, two tests were skipped because FFmpeg was not installed in the testing container. After adding FFmpeg to `Dockerfile.test`, the full suite could run successfully.

During the review of the AI-generated tests, we also identified that the original `/battle` API test only checked a mocked response. We added tests for the actual target-size selection logic and an integration test using real FFmpeg.

Screenshots:
- [Initial Docker test results](screenshots/ex7_initial_tests.png)
- [Final test results and coverage](screenshots/ex7_final_coverage.png)