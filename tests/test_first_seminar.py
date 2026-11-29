"""Unit tests for first_seminar.py (Exercise 10 - AI generated, reviewed by us).

Run with:  pytest -v
"""
import shutil
from unittest import mock

import matplotlib
matplotlib.use("Agg")  # no window when testing show_subbands

import numpy as np
import pytest
from PIL import Image

from first_seminar import DWT, ColorTranslator, EncoderDecoder, MiniJPEG


# ---------------------------------------------------------------- fixtures
@pytest.fixture
def translator():
    return ColorTranslator()


@pytest.fixture
def codec():
    return EncoderDecoder()


@pytest.fixture
def jpeg():
    return MiniJPEG()


@pytest.fixture
def dwt():
    return DWT()


@pytest.fixture
def matrix_1_to_64():
    return [[r * 8 + c + 1 for c in range(8)] for r in range(8)]


# Expected zigzag order of a 1..64 matrix (standard JPEG scan order)
ZIGZAG_1_TO_64 = [
    1, 2, 9, 17, 10, 3, 4, 11, 18, 25, 33, 26, 19, 12, 5, 6,
    13, 20, 27, 34, 41, 49, 42, 35, 28, 21, 14, 7, 8, 15, 22, 29,
    36, 43, 50, 57, 58, 51, 44, 37, 30, 23, 16, 24, 31, 38, 45, 52,
    59, 60, 53, 46, 39, 32, 40, 47, 54, 61, 62, 55, 48, 56, 63, 64,
]


# ======================================================== ColorTranslator
class TestRgbToYuv:
    def test_black_is_zero(self, translator):
        assert translator.rgb_to_yuv(0, 0, 0) == (0, 0, 0)

    def test_white_has_full_luma_and_no_chroma(self, translator):
        y, u, v = translator.rgb_to_yuv(255, 255, 255)
        assert y == pytest.approx(255, abs=1e-6)
        # The BT.601 U coefficients are rounded (-0.14713 - 0.28886 + 0.436 =
        # 0.00001), so white gives U = 0.00255, not exactly 0. Tolerance 0.01.
        assert u == pytest.approx(0, abs=0.01)
        assert v == pytest.approx(0, abs=0.01)

    def test_pure_red_bt601(self, translator):
        y, u, v = translator.rgb_to_yuv(255, 0, 0)
        assert y == pytest.approx(0.299 * 255)
        assert u < 0 < v  # red: negative U, positive V


class TestYuvToRgb:
    def test_grey_stays_grey(self, translator):
        assert translator.yuv_to_rgb(100, 0, 0) == (100, 100, 100)

    @pytest.mark.parametrize("rgb", [(0, 0, 0), (255, 255, 255), (12, 200, 99), (255, 0, 128)])
    def test_round_trip_is_close(self, translator, rgb):
        back = translator.yuv_to_rgb(*translator.rgb_to_yuv(*rgb))
        assert back == pytest.approx(rgb, abs=0.05)


class TestResize:
    def test_builds_correct_ffmpeg_command(self, translator):
        with mock.patch("subprocess.run") as run:
            translator.resize("in.png", "out.png", 4)
        args = run.call_args[0][0]
        assert args[0] == "ffmpeg"
        assert "scale=iw/4:ih/4" in args
        assert args[-1] == "out.png"
        assert run.call_args[1].get("check") is True

    @pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="ffmpeg not installed")
    def test_real_resize_halves_size(self, translator, tmp_path):
        src = tmp_path / "in.png"
        dst = tmp_path / "out.png"
        Image.new("RGB", (64, 32), (10, 20, 30)).save(src)
        translator.resize(str(src), str(dst), 2)
        assert Image.open(dst).size == (32, 16)

    @pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="ffmpeg not installed")
    def test_resize_overwrites_existing_output(self, translator, tmp_path):
        # Running the exercise twice must not hang asking "Overwrite? [y/N]"
        src = tmp_path / "in.png"
        dst = tmp_path / "out.png"
        Image.new("RGB", (64, 32)).save(src)
        Image.new("RGB", (5, 5)).save(dst)
        translator.resize(str(src), str(dst), 2)
        assert Image.open(dst).size == (32, 16)


class TestZigzag:
    def test_known_order(self, translator, matrix_1_to_64):
        assert translator.zigzag(matrix_1_to_64) == ZIGZAG_1_TO_64

    def test_works_with_numpy_array(self, translator, matrix_1_to_64):
        assert translator.zigzag(np.array(matrix_1_to_64)) == ZIGZAG_1_TO_64

    def test_visits_every_cell_once(self, translator, matrix_1_to_64):
        assert sorted(translator.zigzag(matrix_1_to_64)) == list(range(1, 65))


class TestInverseZigzag:
    def test_known_order(self, translator, matrix_1_to_64):
        assert translator.inverse_zigzag(ZIGZAG_1_TO_64) == matrix_1_to_64

    def test_round_trip(self, translator):
        m = np.random.default_rng(0).integers(-50, 50, (8, 8))
        assert np.array_equal(translator.inverse_zigzag(translator.zigzag(m)), m)


# ========================================================= EncoderDecoder
class TestDct:
    def test_constant_block_only_has_dc(self, codec):
        coeffs = codec.dct(np.full((8, 8), 10.0))
        assert coeffs[0, 0] == pytest.approx(80.0)  # 10 * 8 with ortho norm
        coeffs[0, 0] = 0
        assert np.allclose(coeffs, 0)

    def test_energy_is_preserved(self, codec):
        block = np.random.default_rng(1).random((8, 8))
        assert np.sum(codec.dct(block) ** 2) == pytest.approx(np.sum(block ** 2))


class TestIdct:
    def test_inverts_dct(self, codec):
        block = np.random.default_rng(2).random((8, 8)) * 255
        assert np.allclose(codec.idct(codec.dct(block)), block)


class TestQuantizationTable:
    def test_quality_50_is_the_standard_table(self, codec):
        assert np.array_equal(codec.quantization_table(50), EncoderDecoder.LUMINANCE_TABLE)

    def test_quality_100_is_all_ones(self, codec):
        assert np.all(codec.quantization_table(100) == 1)

    def test_values_are_clamped_to_1_255(self, codec):
        for q in (1, 10, 90, 100):
            t = codec.quantization_table(q)
            assert t.min() >= 1 and t.max() <= 255

    def test_lower_quality_means_bigger_steps(self, codec):
        assert np.all(codec.quantization_table(10) >= codec.quantization_table(90))

    @pytest.mark.parametrize("q", [0, 101, -5])
    def test_invalid_quality_raises(self, codec, q):
        with pytest.raises(ValueError):
            codec.quantization_table(q)


class TestQuantize:
    def test_divides_and_rounds(self, codec):
        coeffs = codec.quantization_table(50) * 2.4  # -> rounds to 2
        assert np.all(codec.quantize(coeffs, 50) == 2)

    def test_returns_integers(self, codec):
        assert np.issubdtype(codec.quantize(np.ones((8, 8)), 50).dtype, np.integer)


class TestDequantize:
    def test_multiplies_by_table(self, codec):
        ones = np.ones((8, 8), dtype=int)
        assert np.array_equal(codec.dequantize(ones, 50), EncoderDecoder.LUMINANCE_TABLE)


class TestEncode:
    def test_flat_grey_128_encodes_to_zeros(self, codec):
        assert np.all(codec.encode(np.full((8, 8), 128), 50) == 0)

    def test_wrong_shape_raises(self, codec):
        with pytest.raises(ValueError):
            codec.encode(np.zeros((4, 4)), 50)

    def test_lower_quality_gives_more_zeros(self, codec):
        block = np.random.default_rng(3).integers(0, 256, (8, 8))
        zeros_q90 = np.sum(codec.encode(block, 90) == 0)
        zeros_q10 = np.sum(codec.encode(block, 10) == 0)
        assert zeros_q10 > zeros_q90


class TestDecode:
    def test_zeros_decode_to_grey_128(self, codec):
        assert np.all(codec.decode(np.zeros((8, 8)), 50) == 128)

    def test_output_is_uint8_in_range(self, codec):
        out = codec.decode(np.full((8, 8), 50), 1)  # huge values -> clipped
        assert out.dtype == np.uint8

    def test_wrong_shape_raises(self, codec):
        with pytest.raises(ValueError):
            codec.decode(np.zeros((8, 7)), 50)

    def test_high_quality_round_trip_is_almost_lossless(self, codec):
        block = np.random.default_rng(4).integers(0, 256, (8, 8))
        out = codec.decode(codec.encode(block, 100), 100)
        assert np.max(np.abs(out.astype(int) - block)) <= 2


class TestRle:
    def test_groups_consecutive_values(self, codec):
        assert codec.rle([5, 5, 5, 0, 0, 7]) == [(5, 3), (0, 2), (7, 1)]

    def test_single_value(self, codec):
        assert codec.rle([4]) == [(4, 1)]

    def test_no_repetitions(self, codec):
        assert codec.rle([1, 2, 3]) == [(1, 1), (2, 1), (3, 1)]

    def test_empty_input(self, codec):
        assert codec.rle([]) == []


class TestInverseRle:
    def test_expands_pairs(self, codec):
        assert codec.inverse_rle([(5, 3), (0, 2), (7, 1)]) == [5, 5, 5, 0, 0, 7]

    def test_empty_input(self, codec):
        assert codec.inverse_rle([]) == []

    def test_round_trip(self, codec):
        data = np.random.default_rng(5).integers(0, 3, 64).tolist()
        assert codec.inverse_rle(codec.rle(data)) == data


# ================================================================ MiniJPEG
class TestMiniJpegInit:
    def test_has_translator_and_codec(self, jpeg):
        assert isinstance(jpeg.translator, ColorTranslator)
        assert isinstance(jpeg.codec, EncoderDecoder)


class TestLoadImage:
    def test_returns_2d_uint8(self, jpeg, tmp_path):
        path = tmp_path / "rgb.png"
        Image.new("RGB", (16, 8), (255, 0, 0)).save(path)
        img = jpeg.load_image(str(path))
        assert img.shape == (8, 16) and img.dtype == np.uint8

    def test_transparent_pixels_become_white(self, jpeg, tmp_path):
        path = tmp_path / "alpha.png"
        Image.new("RGBA", (8, 8), (0, 0, 0, 0)).save(path)
        assert np.all(jpeg.load_image(str(path)) == 255)


class TestEncodeImage:
    def test_one_block_per_8x8_tile(self, jpeg):
        image = np.zeros((16, 24), dtype=np.uint8)
        assert len(jpeg.encode_image(image, 50)) == 6

    def test_flat_block_is_a_single_rle_pair(self, jpeg):
        image = np.full((8, 8), 128, dtype=np.uint8)
        assert jpeg.encode_image(image, 50) == [[(0, 64)]]


class TestDecodeImage:
    def test_round_trip_high_quality(self, jpeg):
        image = np.random.default_rng(6).integers(0, 256, (16, 16)).astype(np.uint8)
        out = jpeg.decode_image(jpeg.encode_image(image, 100), image.shape, 100)
        assert out.shape == image.shape
        assert np.max(np.abs(out.astype(int) - image)) <= 2

    def test_image_not_multiple_of_8_keeps_borders(self, jpeg):
        # 10x10 image of value 200: the last 2 rows/cols must not turn black
        image = np.full((10, 10), 200, dtype=np.uint8)
        out = jpeg.decode_image(jpeg.encode_image(image, 90), image.shape, 90)
        assert np.max(np.abs(out.astype(int) - 200)) <= 2


# ===================================================================== DWT
class TestDwtEncode:
    def test_returns_four_half_size_bands(self, dwt):
        bands = dwt.encode(np.zeros((16, 32)), 1)
        assert len(bands) == 4
        assert all(b.shape == (8, 16) for b in bands)

    def test_flat_image_has_no_detail(self, dwt):
        LL, LH, HL, HH = dwt.encode(np.full((8, 8), 100.0), 1)
        assert np.allclose(LL, 200)  # haar 2D: 2 * mean
        assert np.all(LH == 0) and np.all(HL == 0) and np.all(HH == 0)

    def test_bigger_step_gives_smaller_coefficients(self, dwt):
        image = np.random.default_rng(7).integers(0, 256, (16, 16))
        small = dwt.encode(image, 1)[0]
        big = dwt.encode(image, 10)[0]
        assert np.abs(big).sum() < np.abs(small).sum()


class TestDwtDecode:
    def test_step_1_is_almost_lossless(self, dwt):
        image = np.random.default_rng(8).integers(0, 256, (16, 16)).astype(np.uint8)
        out = dwt.decode(dwt.encode(image, 1), 1)
        assert out.dtype == np.uint8
        assert np.max(np.abs(out.astype(int) - image)) <= 1

    def test_odd_size_image_keeps_its_shape(self, dwt):
        image = np.full((15, 9), 50, dtype=np.uint8)
        out = dwt.decode(dwt.encode(image, 1), 1, image.shape)
        assert out.shape == image.shape
        assert np.all(out == 50)

    def test_without_shape_keeps_old_behaviour(self, dwt):
        image = np.zeros((16, 16), dtype=np.uint8)
        assert dwt.decode(dwt.encode(image, 1), 1).shape == (16, 16)


class TestShowSubbands:
    def test_draws_four_panels(self, dwt):
        import matplotlib.pyplot as plt
        bands = dwt.encode(np.zeros((8, 8)), 1)
        with mock.patch.object(plt, "show"):
            dwt.show_subbands(bands)
        assert len(plt.gcf().axes) == 4
        plt.close("all")
