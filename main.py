from first_seminar import ColorTranslator
from first_seminar import EncoderDecoder
from first_seminar import MiniJPEG
from first_seminar import DWT

import numpy as np
from PIL import Image

#SEMINAR 1 COMPROBATION

translator = ColorTranslator()
codec = EncoderDecoder()


def psnr_value(original, compressed):
    mse = np.mean((original.astype(float) - compressed.astype(float)) ** 2)
    if mse == 0:
        return mse, float("inf")
    return mse, 10 * np.log10(255 ** 2 / mse)


# Exercise 2 - RGB <-> YUV
def exercise_2():
    r = int(input("Enter value r "))
    g = int(input("Enter value g "))
    b = int(input("Enter value b "))
    yuv = translator.rgb_to_yuv(r, g, b)
    print(f"YUV: {yuv}")
    rgb = translator.yuv_to_rgb(*yuv)
    print(f"RGB: {rgb}")


# Exercise 4 - Resize
def exercise_4():
    translator.resize("images/original.png", "images/resized2.png", 2)
    translator.resize("images/original.png", "images/resized4.png", 4)
    translator.resize("images/original.png", "images/resized8.png", 8)
    print("Resized images saved in images/")


# Exercise 5 - Zigzag
def exercise_5():
    zigzag_matrix = [
        [1, 2, 3, 4, 5, 6, 7, 8],
        [9, 10, 11, 12, 13, 14, 15, 16],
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


# Exercise 6 - DCT and Quantization
def exercise_6():
    block = np.random.randint(0, 256, (8, 8))
    quality = int(input("Enter quality (1-100): "))
    encoded = codec.encode(block, quality)
    decoded = codec.decode(encoded, quality)

    print("\nQuality:", quality)
    print("Encoded:", encoded)
    print("Decoded:", decoded)


# Exercise 7 - Run Length Encoding
def exercise_7():
    array = np.random.randint(0, 10, 10).tolist()

    encoded = codec.rle(array)
    decoded = codec.inverse_rle(encoded)

    print("Original:", array)
    print("RLE:", encoded)
    print("Inverse RLE:", decoded)


# Exercise 8 - Mini JPEG
def exercise_8():
    jpeg = MiniJPEG()
    image = jpeg.load_image("images/original.png")
    quality = int(input("Enter quality: "))

    encoded = jpeg.encode_image(image, quality)
    decoded = jpeg.decode_image(encoded, image.shape, quality)
    Image.fromarray(decoded).save("images/reconstructed.png")

    mse, psnr = psnr_value(image, decoded)

    compressed_size = 0
    for block in encoded:
        compressed_size += len(block)

    print("\nQuality:", quality)
    print("Compressed size:", compressed_size)
    print("PSNR:", psnr)


# FFmpeg PSNR comparison
def ffmpeg_test():
    original = np.array(Image.open("images/original.png").convert("L"))

    files = [
        "images/ffmpegN2_gray.jpg",
        "images/ffmpegN10_gray.jpg",
        "images/ffmpegN31_gray.jpg"
    ]

    for file in files:
        compressed = np.array(Image.open(file).convert("L"))
        mse, psnr = psnr_value(original, compressed)

        print("\nFile:", file)
        print("MSE:", mse)
        print("PSNR:", psnr)
    
# Exercise 9 - DWT
def exercise_9():
    dwt = DWT()
    image = np.array(Image.open("images/original.png").convert("L"))
    step = int(input("Enter quantization step: "))

    bands = dwt.encode(image, step)
    decoded = dwt.decode(bands, step, image.shape)
    Image.fromarray(decoded).save("images/dwt_reconstructed.png")

    mse, psnr = psnr_value(image, decoded)
    print("Quantization step:", step)
    print("PSNR:", psnr)

    dwt.show_subbands(bands)


exercises = {
    "2": ("RGB <-> YUV", exercise_2),
    "4": ("Resize", exercise_4),
    "5": ("Zigzag", exercise_5),
    "6": ("DCT and Quantization", exercise_6),
    "7": ("RLE", exercise_7),
    "8": ("Mini JPEG", exercise_8),
    "9": ("DWT", exercise_9),
    "f": ("FFmpeg PSNR comparison", ffmpeg_test),
}

def menu():
    while True:
        print("\nSeminar 1 ")
        for key, (name, _) in exercises.items():
            print(f"{key}) {name}")
        print("0) Exit")

        ex = input("exercise: ").strip()

        if ex == "0":
            break
        elif ex in exercises:
            exercises[ex][1]()
        else:
            print("Choose one of: " + ", ".join(exercises) + " or 0")


# Only start the menu when running "python main.py",
# not when the file is imported (e.g. by pytest).
if __name__ == "__main__":
    menu()
