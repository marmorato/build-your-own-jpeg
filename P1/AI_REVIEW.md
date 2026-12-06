
# Exercise 9 - AI Infrastructure Review

## 1. Objective

The objective of this exercise was to critically review the Docker infrastructure of our JPEG as a Service project using AI assistance.

The review focused on Docker image size, container permissions, build efficiency, security, service health and reliability.

We evaluated each suggestion before deciding whether to implement it. Our priority was to improve the infrastructure without unnecessarily increasing complexity or breaking existing functionality.

**AI tool:** ChatGPT (GPT-6)

## 2. Files reviewed

The following files were provided for the AI review:

- `Dockerfile` - FastAPI container.
- `Dockerfile.test` - Automated testing container.
- `ffmpeg/Dockerfile` - FFmpeg worker container.
- `compose.yaml` - Docker Compose configuration.
- `.dockerignore` - Files excluded from the Docker build context.

We also reviewed the implementation of `ffmpeg/watcher.py` when investigating the worker healthcheck.

## 3. Suggestions and decisions

| Suggestion | Decision | Justification |
|---|---|---|
| Run containers as non-root users | Accepted | Reduces the privileges of the processes running inside the containers. We implemented it after checking the permissions of the shared Docker volume. |
| Add a healthcheck for the FFmpeg watcher | Accepted | Docker previously only checked whether the FFmpeg container was running, not whether the watcher was making progress. |
| Make the API and tests depend on FFmpeg health | Accepted | Using `condition: service_healthy` makes Compose wait for a healthy FFmpeg service before starting dependent services. |
| Reduce the testing image size | Rejected | The image contains FFmpeg and the dependencies required to run the full test suite. We prioritized maintaining testing functionality over a relatively small disk-space optimization. |
| Restrict the API port to localhost | Rejected | The project may be used for demonstrations or testing from other devices. Restricting the binding to localhost would prevent remote access to the running API. |
| Replace the current base images with smaller alternatives | Rejected | The project already uses `python:3.12-slim` and `alpine:3.22`. Switching to other images could complicate dependency installation without a demonstrated benefit. |
| Improve `.dockerignore` | Already implemented | Temporary Python files, the virtual environment, Git metadata and unnecessary images are already excluded. |
| Improve Docker layer caching | Already implemented | The Dockerfile copies and installs requirements before copying application code, allowing Docker to reuse dependency layers. |


## 4. Accepted improvement: Non-root containers

### Initial situation

We checked the user identity inside each container using:

```bash
docker compose exec api id
docker compose exec ffmpeg id
docker compose run --rm --no-deps tests id
```

All three containers initially returned `uid=0(root)`.

Running as root gives application processes more privileges than they normally need.

### Investigation

Before making changes, we inspected the shared Docker volume:

```bash
docker compose exec api ls -ld /data
docker compose exec ffmpeg ls -ld /data
docker compose run --rm --no-deps tests ls -ld /data
```

The volume was owned by `root:root`, with permissions `drwxr-xr-x`.

We identified that simply changing the container user could prevent the application and FFmpeg worker from writing jobs and results to `/data`.

### Changes implemented

We created a non-root user with UID 10001 in all three Docker images.

The Dockerfiles use the `USER` instruction to execute application processes with this user.

We also configured the required directory permissions and updated the ownership of the existing shared volume:

```bash
docker compose down
docker compose build
docker compose run --rm --no-deps --user root api chown -R 10001:10001 /data
```

This ownership adjustment was performed as a one-time migration for the existing volume, without deleting its contents.

### Verification

After rebuilding and starting the services, we repeated the user identity checks.

All three containers returned `uid=10001(appuser)` instead of `uid=0(root)`.

We then tested the `/battle` endpoint with a real image and executed the complete automated test suite.

Results:

- `/battle` returned the expected JPEG and JPEG2000 metrics.
- 151 tests passed.
- 0 tests skipped.
- 99% code coverage.

**Decision:** Accepted and successfully verified.

## 5. Accepted improvement: FFmpeg worker healthcheck

### Initial situation

The original Compose configuration used:

```yaml
depends_on:
  - ffmpeg
```

This ensured that Docker Compose started the FFmpeg container before the API, but it did not verify that `watcher.py` was actually making progress.

### Investigation

We reviewed `ffmpeg/watcher.py`.

The watcher continuously:

1. Checks the shared volume for pending jobs.
2. Processes available jobs using FFmpeg.
3. Cleans up old results.
4. Sleeps briefly before repeating the loop.

We decided to use this existing loop to maintain a heartbeat file.

### Changes implemented

We added a heartbeat file at `/tmp/watcher-heartbeat`.

The watcher updates the file's modification time after completing its processing and cleanup cycle.

We then added a Docker healthcheck to `compose.yaml` that checks whether the heartbeat file exists and has been updated recently.

The healthcheck configuration uses:

- Interval: 10 seconds.
- Timeout: 5 seconds.
- Retries: 3.
- Start period: 10 seconds.
- Maximum heartbeat age: 120 seconds.

We also updated the `depends_on` configuration of the API and testing services to use:

```yaml
depends_on:
  ffmpeg:
    condition: service_healthy
```

### Verification

After rebuilding and starting the services, Docker Compose displayed the FFmpeg container as healthy.

We also checked its status directly:

```bash
docker inspect --format='{{.State.Health.Status}}' p1-ffmpeg-1
```

Result:

```text
healthy
```

We tested `/battle` again using the real FFmpeg worker. The request completed successfully with the same metrics as before.

Finally, we ran the full test suite:

- 151 tests passed.
- 0 tests skipped.
- 99% code coverage.

### Limitations

This healthcheck confirms that the watcher has recently completed an iteration of its loop. It does not guarantee that every FFmpeg compression operation will succeed.

The heartbeat is updated after job processing, so a long-running job or sustained workload could temporarily make the heartbeat appear stale.

We verified the healthy state and normal processing, but did not perform a controlled failure test to demonstrate the transition to `unhealthy`.

**Decision:** Accepted, with the limitations documented.

## 6. Rejected suggestions

### 6.1 Reducing the testing image size

The testing image initially occupied approximately 952 MB.

The AI proposed investigating ways to reduce its size. We decided not to prioritize this optimization because the image contains FFmpeg and all dependencies needed for the complete automated test suite.

In Exercise 7, FFmpeg was added to the testing image to allow previously skipped tests to run.

Removing required dependencies would undermine the testing improvements already achieved.

We would consider future optimizations that preserve all tests, but do not consider reducing the current image size necessary for this project.

**Decision:** Rejected.

### 6.2 Restricting the API to localhost

The AI suggested changing the port mapping from:

```yaml
ports:
  - "8000:8000"
```

to:

```yaml
ports:
  - "127.0.0.1:8000:8000"
```

The second configuration would restrict access to the host machine.

After discussing how other people would run or access the API, we decided to keep the original mapping.

This allows access from other devices when the host network and firewall permit it, which may be useful for demonstrations and testing.

We understand that restricting network exposure can improve security, especially in other deployment environments.

**Decision:** Rejected. The original port mapping was retained.

## 7. Existing good practices

The AI review also identified practices that were already present and did not require changes.

### Lightweight base images

The project uses `python:3.12-slim` for Python-based containers and `alpine:3.22` for FFmpeg.

We decided to keep these base images rather than introducing different distributions without a demonstrated benefit.

### Docker build caching

The Python Dockerfile installs dependencies before copying the application code.

This allows Docker to reuse dependency layers when the application code changes without modifying its requirements.

### Docker ignore rules

The existing `.dockerignore` excludes:

```text
__pycache__/
*.pyc
.venv/
.git/
.pytest_cache/
images/
screenshots/
.DS_Store
```

These exclusions reduce unnecessary files in the Docker build context.

### Secrets

No hardcoded credentials or secrets were identified in the Docker configuration files reviewed.

This does not constitute a complete security audit of the application.

## 8. Docker image size comparison

We measured image sizes with `docker images` before and after the implemented improvements.

| Docker image | Before | After | Difference |
|---|---:|---:|---:|
| `p1-api` | 536 MB | 536 MB | 0 MB |
| `p1-ffmpeg` | 157 MB | 157 MB | 0 MB |
| `p1-tests` | 952 MB | 953 MB | +1 MB |
| **Total** | **1645 MB** | **1646 MB** | **+1 MB** |

The values are rounded sizes reported by Docker. The total is a simple sum and does not represent exact physical disk usage because images may share layers.

The implemented changes had almost no effect on image size.

This was expected because our main objective was improving security and service health rather than minimizing disk usage.

## 9. Final verification

After implementing the accepted changes, we verified:

- All three containers run as non-root users with UID 10001.
- The FFmpeg watcher reports a healthy status.
- The `/battle` endpoint works with real JPEG and JPEG2000 compression.
- The shared Docker volume remains accessible.
- The complete test suite passes: 151 passed, 0 skipped.
- Overall code coverage remains at 99%.
- Docker image sizes were measured before and after the changes.

## 10. Conclusion

The AI review helped identify possible infrastructure improvements, but we did not accept every suggestion.

We implemented non-root execution and a healthcheck for the FFmpeg watcher because they offered meaningful security and reliability benefits.

We rejected or deferred other suggestions when the benefits did not justify the added complexity or conflicted with our intended use of the project.

The main outcome was an improved Docker configuration that preserved the existing application functionality and automated test results.
