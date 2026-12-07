
# AI-assisted security attacks

## Scope and method

Exercise 10 — AI as attacker.

We used ChatGPT to suggest adversarial inputs for our locally running JPEG-as-a-Service API (`http://localhost:8000`). We executed the requests ourselves and inspected their HTTP responses.

The focus was on upload-size limits, image validation, malicious filenames, FFmpeg timeouts, and concurrent requests.

HTTP 200 confirms that a request completed, but does not necessarily mean that the resulting image or metrics are correct.

## Attacks performed

| Attack | Input / endpoint | Result | Assessment |
|---|---|---|---|
| Fake image | Text content named `broken.png` sent to `/image/resize` | HTTP 400 | Invalid image correctly rejected. |
| Path traversal | Valid image with filename `../../etc/passwd` sent to `/jpeg/encode` | HTTP 200 | No path traversal observed. |
| Excessive dimensions | Resize request for 100000 × 100000 pixels | HTTP 422 | Existing dimension validation worked. |
| Large valid image | Approximately 10 MB PNG sent to `/image/resize` | HTTP 200 | No explicit upload-size limit was present. |
| Concurrent requests | 20 FFmpeg resize requests, up to 5 simultaneously | HTTP 200 for 18 visible results | No observed failure in the captured results. |
| Repeated requests | 100 FFmpeg resize requests, up to 5 simultaneously | 100/100 HTTP 200 | No failure observed. |
| Truncated image | Incomplete PNG sent to `/image/chroma` | HTTP 400 | Correctly rejected. |
| Tiny images | 1 × 1 and 3 × 5 images sent to `/image/chroma` | HTTP 200 | No server error observed. |
| Empty file | Empty PNG sent to `/jpeg/encode` | HTTP 400 | Correctly rejected. |
| Unusual format | CMYK TIFF sent to `/image/chroma` | HTTP 200 | Converted successfully to RGB PNG. |
| Tiny image comparison | 3 × 3 image sent to `/battle` | HTTP 200 | No server error observed. |
| Tiny JPEG encoding | 1 × 1 image with quality 100 | HTTP 200 | No server error observed. |
| Oversized upload before fix | 21 MiB file named `large.png` | HTTP 400 | Invalid contents rejected, but no explicit size limit existed. |
| Oversized upload after fix | Same 21 MiB file | HTTP 413 | Upload-size protection verified. |
| Normal upload after fix | Valid PNG sent to `/jpeg/encode` | HTTP 200 | Existing functionality preserved. |
| Forced FFmpeg timeout | `/ffmpeg/resize` with `FFMPEG_TIMEOUT=0` | HTTP 504 | Timeout handled correctly. |

## Vulnerability identified: Missing upload-size limit

### Problem

The original `read_upload()` function used:

```python
file.file.read()
```

This read the entire uploaded file without an explicit application-level size limit.

Large uploads could therefore consume unnecessary resources before image decoding.

Although our tests did not demonstrate a server crash, this was a missing security protection.

### Attack before the fix

We created a 21 MiB file:

```bash
dd if=/dev/zero of=/tmp/p1_oversized.bin bs=1048576 count=21
```

We uploaded it using:

```bash
curl -sS -w '\nHTTP status: %{http_code}\n' \
  -X POST http://localhost:8000/image/resize \
  -F 'file=@/tmp/p1_oversized.bin;filename=large.png;type=image/png' \
  -F 'width=32' \
  -F 'height=32'
```

**Observed result:** HTTP 400.

The server rejected the contents as an invalid image, not because of their size.

### Fix

We introduced a 20 MiB limit in `app/main.py`.

The updated function reads at most `MAX_UPLOAD_BYTES + 1` bytes and returns HTTP 413 if the limit is exceeded.

The original HTTP 400 handling for invalid image data remains unchanged.

Relevant files:

- `app/main.py`
- `tests/test_api.py`

**Fix commit:** [Add upload size limit and regression test](https://github.com/marmorato/build-your-own-jpeg/commit/839675184c3783a4a40daae4b4f7577f8bc3085a)

### Verification

After applying the fix:

1. The same 21 MiB upload returned HTTP 413.
2. A normal JPEG encoding request returned HTTP 200.
3. The new `test_oversized_upload_is_413` passed individually.
4. The complete automated test suite passed.

One limitation remains: this check limits how much the application reads inside `read_upload()`, but does not prevent the HTTP layer from receiving and temporarily storing the multipart upload first.

## FFmpeg timeout verification

We also tested the FFmpeg timeout mechanism.

The application normally uses a default timeout of 30 seconds.

For this test, we temporarily set:

```bash
FFMPEG_TIMEOUT=0
```

We then submitted a valid image to `/ffmpeg/resize` using FastAPI's TestClient in a temporary test container.

**Observed response:**

```text
HTTP status: 504
Response: {"detail":"No answer from the FFmpeg container after 0 s"}
```

This confirms that the API handles an expired wait with a controlled HTTP response.

It does not prove that an FFmpeg process already running is terminated.

No change was needed.

## Additional observations

### Filename handling

The path-like filename `../../etc/passwd` did not result in observed path traversal.

The image-processing code does not use the uploaded filename directly as a filesystem path.

### Image validation

Corrupt, empty and incorrectly formatted image data were rejected with HTTP 400.

Other supported or convertible formats, including CMYK TIFF, were processed without an observed server error.

### Concurrent requests

We sent 100 FFmpeg resize requests with a maximum concurrency of five.

All 100 requests returned HTTP 200. This was not a test of 100 simultaneous requests.

### Transient connection reset

Immediately after rebuilding the API, one oversized-upload request returned `HTTP 000` with a connection reset.

The API subsequently responded to `/health` with HTTP 200, and repeating the oversized request returned HTTP 413.

We could not confirm the cause of the initial connection reset, so we did not classify it as a vulnerability.

## Conclusion

The main security issue identified was the absence of an explicit upload-size limit.

We fixed it by introducing a 20 MiB limit and verified the change using manual requests and an automated regression test.

Other tested inputs were rejected correctly or processed without an observed server error.

No successful path-traversal exploit, server crash, or resource-exhaustion exploit was demonstrated.
