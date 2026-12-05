# metrics.py - image quality metrics shared by Mini-JPEG, DWT and FFmpeg.

import numpy as np


def psnr_value(original, compressed):
    # cast to float first: in uint8, 0 - 255 would wrap around
    mse = np.mean((original.astype(float) - compressed.astype(float)) ** 2)
    if mse == 0:
        return mse, float("inf")
    return mse, 10 * np.log10(255 ** 2 / mse)
