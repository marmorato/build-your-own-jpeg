# build-your-own-jpeg
JPEG and JPEG2000 - Seminar 1

2) RGB -YUV
    - We don't get the exact values after the round trip because we don't have infinite precision to describe the coefficients that do the transformation from RGB to YUV so when we do the change from RGB to YUB we itroduce a small "value error" and when we do the YUV to RGB same thing happens again, resulting in not the exacy precise number.If we applied rounding to the RGB converted result (since RGB doesn't use decimals) we would obtain the same result in our code, but we kept the float result so that we can see that the real result isn't exactly the same.
    Also, if we did the first conversion in BT.601 and then tried to recover the RGB values using BT.709 or the other way around, this would give the wrong result since we need to make sure we make the conversions using the same method.

3) 
    - If we take a look at the terminal screenshot of the file sizes we can see that 4:1:1 and 4:2:0 are the images that resulted with a smaller file size, and they have the same value, this is beacuse they store fewer samples and they have the same value because they end up storing the same number of samples per block, although the distribution between horizontal and vertical of these is different.
    Then 4:2:2 has larger file size, followed by 4:4:4 which has the largest file size because it preserves the full resolution of Luma and Chroma
    - If we observe the different results on blurring Chroma or Luma we can see that blurring Chroma makes the colors a bit more pale or plane since they are being averaged between neighbouring pixels but the overall image is pretty much conserved. But if we look at the Luma blurring, the image is visually more affected since the edges are very softened and its harder to look at fine details. This happens because human vision needs more information about illumination than color to be able to interpret an image so when we blurry the Luma which accounts for the illumination, we lose a bit of that image idea.
    -  JPEG and video codecs do this because chroma subsampling is a way of preserving a good quality of the image and at the same time saving space because their file size is reduced, which is a typical problem when storing images whith a lot of quality. This is possible due to the previous mentioned reasons, if we reduce the information of Luma our vision of the image will be affected, while reducing the information of Chroma isn't as noticable.

4) 
    - By default FFmpeg uses bicubic interpolation as a default method. We tried chossing ourselfs the algorithm and did the resampling with bilinear interpolation (result stored in images folder)

5) 
    - This order is because DCT accumulates high frequencies in the bottom right of the matrix, and usually in the high frequencies is where there are more zeros, so when we read the matrix this way we end up accumulating most of the zeros together to the end of the lecture, making it easier for RLE which goes next.

6) 
    -As the quality factor drops, the quantization values increase. This means that the DCT coefficients are divided by larger values, leading to more coefficients being rounded to zero.
    High-frequency coefficients are particularly affected by this, as the JPEG quantization table assigns them larger values compared to low-frequency coefficients. As a result, high-frequency details are gradually lost as the quality diminishes.
    Our experiments showed that the number of zero coefficients rose from 1 at quality 100 to 15 at quality 50, 46 at quality 10, and 58 at quality 1. It demonstrates that by lowering the quality, more frequency information is discarded, which leads to a less precise reconstruction of the original block.

7) 
    -In this task, we applied Run-Length Encoding (RLE) to compress a sequence of values by tallying up consecutive repetitions.
    The rle() function transforms the input array into pairs that consist of each value and the count of its consecutive repetitions. The original sequence is reconstructed by the inverse_rle() method, which decodes these pairs.
    A randomly generated array was used to test both methods. The fact that the decoded array matched the original one proves that RLE is a lossless encoding method.

8) 
    - From the above tasks we built a Mini-JPEG encoder-decoder based on 8x8 blocks, DCT, quantization, zigzag and RLE scanning.

    We used Mini-JPEG for the following quality levels:

    - Quality 25: 86,153 RLE symbols, PSNR of 34.68.
    - Quality 50: 107,690 RLE symbols, PSNR of 37.31 dB.
    - Quality 100: 245,963 RLE symbols, PSNR of 66.00 dB.

    We also compared against FFmpeg:

    - Quality 2: 121 KiB file size, PSNR of 50.50.
    - Quality 10: 62 KiB file size, PSNR of 37.68.
    - Quality 31: 38 KiB file size, PSNR of 31.45.

    Clearly, we expected that the increase in image quality would lead to a larger file. However, since Mini-JPEG counts the RLE symbols rather than the file size, we are unable to directly compare with FFmpeg which used different compression techniques resulting in significantly smaller files.
    We also created a grayscale version using FFmpeg with the highest compression (`-q:v 31`). The resulting image has a size of 38 KiB and a PSNR of 31.45 dB. The image is smaller, but some details and quality are lost due to compression.

9) 

    We implemented a DWT encoder and decoder using the Haar wavelet and PyWavelets. The image is decomposed into four subbands: LL, LH, HL and HH.

    We also added quantization to the wavelet coefficients. We tested different quantization steps and obtained the following PSNR values:

    - Step 1: 60.37.
    - Step 5: 50.48.
    - Step 15: 42.55.
    - Step 30: 37.10.

    As the quantization step increases, more information is lost and the reconstructed image quality decreases, resulting in a lower PSNR.

    We used the FFmpeg software to compress the same black and white image into JPEG and JPEG2000 compression formats by varying the quality level to achieve similar file sizes. JPEG created a file with size 63,510 bytes, PSNR 37.68 dB and SSIM 0.983647. JPEG2000 produced a file with size 64,361 bytes, PSNR 41.79 dB and SSIM 0.992101.
    It can be said that, while there is a 1.34% increase in size, JPEG2000 shows an improvement in PSNR and SSIM. JPEG is based on block DCT which can produce block boundary issues especially in high compression settings. JPEG2000 is based on wavelet transforms and it avoids block boundaries, but it can still have some other artifacts such as ringing and blurring.

    And the final question, why we thing the whole world uses JPEG;
    Though JPEG2000 provides better compression results, JPEG is more commonly used because it has been supported for many years by cameras, browsers, operating systems, and image-editing applications. The limited popularity of JPEG2000 and compatibility with currently utilized systems make JPEG more popular.