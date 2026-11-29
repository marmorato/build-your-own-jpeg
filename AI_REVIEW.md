# Exercise 10 – AI code review

**AI used:** Claude Code (model Claude Opus 5.5), with access to the repository folder.
**Files reviewed:** `first_seminar.py` (classes `ColorTranslator`, `EncoderDecoder`, `MiniJPEG`, `DWT`) and `main.py`.
**Tests produced:** `tests/test_first_seminar.py`, `tests/test_main.py` (+ `pytest.ini`).

How to run the tests:

```
pip install pytest
pytest -v
```

---

## 1. Prompts used

**Prompt 1** (original, in Spanish, with a screenshot of the exercise statement attached):

> ayudame a hacer el ejercicio 10 the el lab, que nos pide lo siguiente que te adjunto en la imagen, el repo es https://github.com/marmorato/build-your-own-jpeg.git

The attached statement asked for: (a) a code review, (b) unit tests for each class and method, a table of suggestions accepted/rejected with the reason, and that the tests run with `pytest`.

Translated, the prompt meant: *"Review the code of this repository (a code review) and write `pytest` unit tests for every class and method. Run the tests and, for every failing test, tell us whether the bug is in our code or in your test."*

Workflow we followed:
1. The AI wrote the tests **against our original code**, without changing it.
2. We ran `pytest` → **5 failed, 51 passed**.
3. We analysed each failure (section 3) and decided which review suggestions to accept (section 2).
4. We applied the accepted ones and ran `pytest` again → **61 passed**.
5. We re-ran exercises 8 and 9 on `images/original.png` to check our README results did not change (Q25: 86,153 symbols / 34.68 dB, Q50: 107,690 / 37.31 dB, DWT step 1: 60.37 dB, step 15: 42.55 dB, all the same).

---

## 2. Suggestions: accepted / rejected

| # | Where | AI suggestion | Decision | Why |
|---|-------|---------------|----------|-----|
| 1 | `EncoderDecoder.rle` | `rle([])` crashes with `IndexError` (`array[-1]` on an empty list). Return `[]` for an empty input. | ✅ Accepted | Real bug, shown by a failing test. It is a 2-line fix and `inverse_rle([])` already returned `[]`, so now both are consistent. |
| 2 | `MiniJPEG.encode_image` / `decode_image` | If width or height is not a multiple of 8, the last pixels are skipped when encoding and left **black (0)** when decoding. Pad the image (repeat the last row/column) up to a multiple of 8, and crop after decoding. | ✅ Accepted | Real bug, shown by a failing test (a 10×10 grey image came back with a black border). Our test image is 1000×1200 (multiple of 8), which is why we never saw it. Real JPEG also pads the borders. Results on our image are unchanged. |
| 3 | `DWT.decode` | With an odd width/height, `pywt.idwt2` returns one extra row/column (15×9 → 16×10), so `psnr_value` would fail because the shapes differ. Crop to the original size. | ✅ Accepted (with a change) | Real bug, shown by a failing test. The decoder cannot know the original size from the bands, so we added an **optional** `shape` parameter (like `decode_image` already receives `image_shape`). Without it, the old behaviour is kept. `main.py` now passes `image.shape`. |
| 4 | `ColorTranslator.resize` | Add `-y` to the ffmpeg command: if the output file already exists, ffmpeg stops asking `Overwrite? [y/N]` (or fails when there is no terminal). Also move `import subprocess` to the top of the file. | ✅ Accepted | Real problem: running exercise 4 twice blocked the menu waiting for an answer. The test failed with "File exists". |
| 5 | `main.py` | The menu (`while True`) runs at import time, so `main.py` cannot be imported or tested. Wrap it in `menu()` + `if __name__ == "__main__":`. | ✅ Accepted | Without it `psnr_value` could not be tested at all (pytest would hang on `input()`). `python main.py` works exactly as before. |
| 6 | `main.py` | The error message says "2-9 please" but the menu also has `f` and `0`. | ✅ Accepted | Small, but the message was wrong. Now it lists the real options. |
| 7 | `ColorTranslator.zigzag` / `inverse_zigzag` | The 25-line diagonal walk is copied twice. Write it once in a helper (`_zigzag_order`) that returns the list of `(row, col)` positions. | ✅ Accepted | Removes duplicated code: a bug fixed in one copy could stay in the other. The tests (known zigzag order of 1..64 and round trip) passed before and after, so the behaviour is the same. |
| 8 | `EncoderDecoder.quantization_table` | Replace the double `for` loop that clamps the values to 1..255 with `np.clip(table, 1, 255)`. | ✅ Accepted | Same result, shorter and clearer. Covered by the quantization table tests (Q50 = standard table, Q100 = all ones, range 1–255). |
| 9 | `ColorTranslator.yuv_to_rgb` | Round and clip the RGB output to integers 0–255, because RGB has no decimals. | ❌ Rejected | We keep the float output **on purpose**: in exercise 2 (README) we explain that the round trip RGB→YUV→RGB is not exact, and the decimals are what show that error. Rounding would hide what the exercise asks us to observe. |
| 10 | `EncoderDecoder.rle` | Use the real JPEG RLE: pairs of (number of zeros before, value) + an End-Of-Block marker, instead of (value, count). | ❌ Rejected | Out of scope: exercise 7 asks for a simple RLE of consecutive repetitions, and our README results for exercise 8 (number of RLE symbols) are computed with this one. Changing it would invalidate those numbers without being asked to. |
| 11 | `MiniJPEG` | Measure the real compressed size in bytes (add Huffman / entropy coding) instead of counting RLE pairs, so it can be compared with FFmpeg. | ❌ Rejected | It is a whole new stage of the codec, not a code fix. In the README (exercise 8) we already explain that our symbol count cannot be directly compared with FFmpeg's file size. |
| 12 | `MiniJPEG.load_image` | Support colour images (Y, Cb, Cr with chroma subsampling) instead of converting to grayscale. | ❌ Rejected | The Mini-JPEG of exercise 8 is grayscale (luminance table only). Adding colour would mean a chroma quantization table and subsampling: a new feature, not a review fix. |
| 13 | `DWT` | Use several decomposition levels and a different quantization step per subband (e.g. smaller step for LL). | ❌ Rejected | Good idea for real JPEG2000, but exercise 9 asks for one level with one step, and our PSNR table in the README was made that way. |
| 14 | All classes | Turn the methods into `@staticmethod`s or plain functions, since they don't use `self`. | ❌ Rejected | No functional gain. The seminar asked us to organise the code in classes, and `main.py` uses them as objects. |
| 15 | `ColorTranslator` | Move `zigzag` / `inverse_zigzag` to `EncoderDecoder`, because they are not colour operations. | ❌ Rejected (for now) | The class name is indeed not the best fit, but moving the methods changes the interface used by `main.py` and the tests just to rename things. We prefer to keep the structure of the previous exercises. |

---

## 3. Failing tests: whose fault was it?

First run on our **original** code: `5 failed, 51 passed`.

| Failing test | Error | Whose fault? | What we did |
|--------------|-------|--------------|-------------|
| `TestRle::test_empty_input` | `IndexError: list index out of range` | **Ours.** `rle` assumed the list is never empty. | Fixed the code (suggestion 1). |
| `TestDecodeImage::test_image_not_multiple_of_8_keeps_borders` | the last 2 rows/columns came back as 0 instead of 200 | **Ours.** Border blocks were silently skipped. | Fixed the code (suggestion 2). |
| `TestDwtDecode::test_odd_size_image_keeps_its_shape` | `(16, 10) != (15, 9)` | **Ours.** We did not handle odd sizes. | Fixed the code (suggestion 3) and the test now passes the original shape. |
| `TestResize::test_resize_overwrites_existing_output` | `CalledProcessError … File exists` | **Ours.** ffmpeg does not overwrite without `-y`. | Fixed the code (suggestion 4). |
| `TestRgbToYuv::test_white_has_full_luma_and_no_chroma` | `U = 0.00255`, expected `0 ± 0.001` | **The AI's.** Our code is right: the BT.601 coefficients are rounded to 5 decimals (−0.14713 − 0.28886 + 0.436 = 0.00001, × 255 = 0.00255). The AI chose a tolerance that was too strict for those constants. | Fixed the **test** (tolerance 0.01 with a comment explaining why). We did *not* change the coefficients of the code to make the test pass. |

So: 4 out of 5 failures were real bugs in our code (all in edge cases our test image never triggers: empty input, sizes that are not multiples of 8 or are odd, running a command twice), and 1 was a bad expectation written by the AI.

Final run, after the accepted changes: **61 passed** (57 tests in `test_first_seminar.py`, covering every method of the 4 classes, and 4 in `test_main.py` for `psnr_value` and the menu).

---

## 4. Conclusion

- The AI's most useful contribution was the **tests on edge cases**: they found bugs that our manual checks with `original.png` (1000×1200) could never show.
- Not every suggestion should be accepted: several (9–15) were reasonable in general but would have changed what the exercises ask for, or invalidated results we already explained in the README.
- A failing test does not automatically mean the code is wrong: in one case the test itself was wrong, and the right fix was in the test, not the code.
