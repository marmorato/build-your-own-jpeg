from first_seminar import ColorTranslator 
from first_seminar import EncoderDecoder
from first_seminar import MiniJPEG
import numpy as np
from PIL import Image
#SEMINAR 1 COMPROBATION

r = int(input("Enter value r "))
g = int(input("Enter value g "))
b = int(input("Enter value b "))
translator = ColorTranslator()
yuv = translator.rgb_to_yuv(r, g, b)
print(f"YUV: {yuv}")    
rgb=translator.yuv_to_rgb(*yuv)
print(f"RGB: {rgb}")
# translator.resize("images/original.png", "images/resized2.png", 2)
# translator.resize("images/original.png", "images/resized4.png", 4)
# translator.resize("images/original.png", "images/resized8.png", 8)

zigzag_matrix = [
    [1, 2,3,4,5,6,7,8],
    [9, 10,11,12,13,14,15,16],
    [17, 18, 19, 20, 21, 22, 23, 24],
    [25, 26, 27, 28, 29, 30, 31, 32],
    [33, 34, 35, 36, 37, 38, 39, 40],
    [41, 42, 43, 44, 45, 46, 47, 48],
    [49, 50, 51, 52, 53, 54, 55, 56],
    [57, 58, 59, 60, 61, 62, 63, 64]
]   

zigzag_result = translator.zigzag(zigzag_matrix)
print(f"Zigzag: {zigzag_result}")

inverse_zigzag_result = translator.inverse_zigzag(zigzag_result)
print(f"Inverse Zigzag: {inverse_zigzag_result}")

# DCT and Quantization
codec = EncoderDecoder()

block = np.random.randint(0, 256, (8, 8))
quality = int(input("Enter quality (1-100): "))
encoded = codec.encode(block, quality)
decoded = codec.decode(encoded, quality)

print("\nQuality:", quality)
print("Encoded:", encoded)
print("Decoded:", decoded)

# Run Length Encoding
array = np.random.randint(0, 10, 10).tolist()

encoded = codec.rle(array)
decoded = codec.inverse_rle(encoded)

print("Original:", array)
print("RLE:", encoded)
print("Inverse RLE:", decoded)

# Exercise 8 - Mini JPEG

jpeg = MiniJPEG()

image = jpeg.load_image("images/original.png")

quality = int(input("Enter quality: "))

encoded = jpeg.encode_image(image, quality)

decoded = jpeg.decode_image(encoded, image.shape, quality)

Image.fromarray(decoded).save("images/reconstructed.png")

#PSNR
mse = np.mean((image.astype(float) - decoded.astype(float)) ** 2)

if mse == 0:
    psnr = float("inf")
else:
    psnr = 10 * np.log10(255 ** 2 / mse)

#compressed size
compressed_size = 0

for block in encoded:
    compressed_size += len(block)

print("\nQuality:", quality)
print("Compressed size:", compressed_size)
print("PSNR:", psnr)

# FFmpeg PSNR comparison

original = np.array(Image.open("images/original.png").convert("L"))

files = [
    "images/ffmpegN2_gray.jpg",
    "images/ffmpegN10_gray.jpg",
    "images/ffmpegN31_gray.jpg"
]

for file in files:
    compressed = np.array(Image.open(file).convert("L"))

    mse = np.mean((original.astype(float) - compressed.astype(float)) ** 2)

    psnr = 10 * np.log10(255 ** 2 / mse)

    print("\nFile:", file)
    print("MSE:", mse)
    print("PSNR:", psnr)