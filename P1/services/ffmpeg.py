# ffmpeg.py - everything that runs the external ffmpeg program.
# For now it calls the `ffmpeg` installed on the machine; this is the only
# file to change when the API has to use the FFmpeg container instead.

import subprocess


def resize(input_path, output_path, factor):
    scale_filter = f"scale=iw/{factor}:ih/{factor}"
    # -y: overwrite the output, otherwise ffmpeg stops asking "Overwrite? [y/N]"
    command = ["ffmpeg", "-y", "-i", input_path, "-vf", scale_filter, output_path]
    subprocess.run(command, check=True)
