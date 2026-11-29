import subprocess

from PIL import Image
import numpy as np
from scipy.fft import dctn, idctn
import pywt
import matplotlib.pyplot as plt

class ColorTranslator:
    def rgb_to_yuv(self, r, g, b):
        
        y = 0.299 * r + 0.587 * g + 0.114 * b
        u = -0.14713 * r - 0.28886 * g + 0.436 * b
        v = 0.615 * r - 0.51499 * g - 0.10001 * b
        return (y, u, v)

    def yuv_to_rgb(self, y, u, v):
        r = y + 1.13983 * v
        g = y - 0.39465 * u - 0.58060 * v
        b = y + 2.03211 * u
        return (r, g, b)

    def resize(self, input_path, output_path, factor):
        scale_filter = f"scale=iw/{factor}:ih/{factor}"
        # -y: overwrite the output, otherwise ffmpeg stops asking "Overwrite? [y/N]"
        command = ["ffmpeg", "-y", "-i", input_path, "-vf", scale_filter, output_path]
        subprocess.run(command, check=True)

    def _zigzag_order(self):
        # (row, col) positions of an 8x8 block in zigzag order.
        # Shared by zigzag and inverse_zigzag so the walk is written only once.
        row = 0
        col = 0
        order = []
        for i in range(64):
            order.append((row, col))
            # Diagonal going up
            if (row + col) % 2 == 0:
                if col == 7:
                    row += 1
                elif row == 0:
                    col += 1
                else:
                    row -= 1
                    col += 1
            # Diagonal going down
            else:
                if row == 7:
                    col += 1
                elif col == 0:
                    row += 1
                else:
                    row += 1
                    col -= 1
        return order

    def zigzag(self, matrix):
        result = []
        for row, col in self._zigzag_order():
            result.append(matrix[row][col])
        return result

    def inverse_zigzag(self, array):
        matrix = []
        for i in range(8):
            matrix.append([0] * 8)

        for i, (row, col) in enumerate(self._zigzag_order()):
            matrix[row][col] = array[i]

        return matrix


class EncoderDecoder:

    # Standard JPEG luminance quantization table
    LUMINANCE_TABLE = np.array([
        [16, 11, 10, 16, 24, 40, 51, 61],
        [12, 12, 14, 19, 26, 58, 60, 55],
        [14, 13, 16, 24, 40, 57, 69, 56],
        [14, 17, 22, 29, 51, 87, 80, 62],
        [18, 22, 37, 56, 68, 109, 103, 77],
        [24, 35, 55, 64, 81, 104, 113, 92],
        [49, 64, 78, 87, 103, 121, 120, 101],
        [72, 92, 95, 98, 112, 100, 103, 99]
    ])

    def dct(self, matrix):
        return dctn(matrix, type=2, norm='ortho')

    def idct(self, matrix):
        return idctn(matrix, type=2, norm='ortho')

    def quantization_table(self, quality):

        if quality < 1 or quality > 100:
            raise ValueError("Quality must be between 1 and 100")

        if quality < 50:
            scale = 5000 / quality
        else:
            scale = 200 - 2 * quality

        table = self.LUMINANCE_TABLE * scale
        table = np.floor((table + 50) / 100)

        # keep every step between 1 and 255
        table = np.clip(table, 1, 255)

        return table.astype(int)

    def quantize(self, coefficients, quality):

        Q = self.quantization_table(quality)

        result = coefficients / Q
        result = np.round(result)

        return result.astype(int)

    def dequantize(self, coefficients, quality):

        Q = self.quantization_table(quality)

        result = coefficients * Q

        return result

    def encode(self, block, quality):

        block = np.asarray(block, dtype=float)

        if block.shape != (8, 8):
            raise ValueError("Block must be 8x8")

        # Level shift
        block = block - 128

        # DCT
        coefficients = self.dct(block)

        # Quantization
        result = self.quantize(coefficients, quality)

        return result

    def decode(self, coefficients, quality):

        coefficients = np.asarray(coefficients)

        if coefficients.shape != (8, 8):
            raise ValueError("Coefficients must be 8x8")

        # Dequantization
        coefficients = self.dequantize(coefficients, quality)

        # Inverse DCT
        block = self.idct(coefficients)

        # Reverse level shift
        block = block + 128

        return np.clip(np.round(block), 0, 255).astype(np.uint8)

    def rle(self, array):
        result = []
        if len(array) == 0:
            return result
        count = 1

        for i in range(1, len(array)):
            # count consecutive values
            if array[i] == array[i - 1]:   
                count += 1
            else:
                result.append((array[i-1], count))
                count = 1

        # add the last group
        result.append((array[-1], count))

        return result
    
    def inverse_rle(self, array):
        result = []

        for value, count in array:
            # Repeat each value
            for i in range(count):
                result.append(value)

        return result
    
class MiniJPEG:
    def __init__(self):
        self.translator = ColorTranslator()
        self.codec = EncoderDecoder()

    def load_image(self, image_path):
        image = Image.open(image_path).convert("RGBA")

        background = Image.new("RGBA", image.size, (255, 255, 255, 255))
        image = Image.alpha_composite(background, image)

        image = image.convert("L")

        return np.array(image)

    def _padded_size(self, size):
        # round up to the next multiple of 8
        return ((size + 7) // 8) * 8

    def encode_image(self, image, quality):
        height, width = image.shape

        # If the size is not a multiple of 8, repeat the last row/column
        # so the border pixels are also encoded (like real JPEG does).
        pad_h = self._padded_size(height) - height
        pad_w = self._padded_size(width) - width
        image = np.pad(image, ((0, pad_h), (0, pad_w)), mode="edge")

        encoded_blocks = []
        for i in range(0, image.shape[0], 8):
            for j in range(0, image.shape[1], 8):
                block = image[i:i+8, j:j+8]

                coefficients = self.codec.encode(block, quality)
                values = self.translator.zigzag(coefficients)
                encoded = self.codec.rle(values)

                encoded_blocks.append(encoded)

        return encoded_blocks

    def decode_image(self, encoded_blocks, image_shape, quality):
        height, width = image_shape
        padded_h = self._padded_size(height)
        padded_w = self._padded_size(width)
        image = np.zeros((padded_h, padded_w), dtype=np.uint8)

        block_index = 0

        for i in range(0, padded_h, 8):
            for j in range(0, padded_w, 8):
                values = self.codec.inverse_rle(encoded_blocks[block_index])
                coefficients = self.translator.inverse_zigzag(values)
                block = self.codec.decode(coefficients, quality)

                image[i:i+8, j:j+8] = block
                block_index += 1

        # remove the padding added by encode_image
        return image[:height, :width]

class DWT:
    # We got stuck in this task and asked AI for help to 
    # implement the dwt and idwt functions (we use pywt with the haar wavelet)

    def encode(self, image, step):
        LL, (LH, HL, HH) = pywt.dwt2(image, 'haar')
        # quantize: divide by the step and round
        return [np.round(band / step) for band in (LL, LH, HL, HH)]

    def decode(self, bands, step, shape=None):
        # dequantize: multiply back by the step
        LL, LH, HL, HH = [band * step for band in bands]
        image = pywt.idwt2((LL, (LH, HL, HH)), 'haar')
        # With an odd width/height, idwt2 returns one extra row/column:
        # crop back to the original size when we know it.
        if shape is not None:
            image = image[:shape[0], :shape[1]]
        return np.clip(np.round(image), 0, 255).astype(np.uint8)

    def show_subbands(self, bands):
        for i, (name, band) in enumerate(zip(["LL", "LH", "HL", "HH"], bands)):
            plt.subplot(2, 2, i + 1)
            plt.imshow(band, cmap='gray')
            plt.title(name)
            plt.axis("off")
        plt.show()
