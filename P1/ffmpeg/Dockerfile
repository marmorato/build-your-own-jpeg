# Dockerfile - a container whose only job is running FFmpeg.
# Usage: docker run --rm <image> <ffmpeg arguments>
#   e.g. docker run --rm ffmpeg-p1 -version

# 1. Base image: Alpine Linux, a minimal distribution (~8 MB) that keeps
#    the final image much smaller than a Debian/Ubuntu-based one.
#    The version is pinned so every build gets the same packages.
FROM alpine:3.22

# 2. Install FFmpeg from Alpine's package manager (apk).
#    --no-cache downloads the package index on the fly and does not keep
#    it inside the image, so no extra megabytes are left behind.
RUN apk add --no-cache ffmpeg

# 3. Folder inside the container where FFmpeg works. Mount your files here
#    with `-v` so FFmpeg can read inputs and write outputs.
WORKDIR /data

# 4. ENTRYPOINT turns the container into the `ffmpeg` command itself:
#    whatever you write after the image name in `docker run` is passed
#    to ffmpeg as arguments. Exec form (a JSON list) means no shell in
#    between, so Ctrl+C / docker stop reach FFmpeg directly.
ENTRYPOINT ["ffmpeg"]

# 5. Default arguments when none are given: just print the version.
#    Any arguments you pass to `docker run` replace this.
CMD ["-version"]
