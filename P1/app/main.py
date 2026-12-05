# main.py - entry point of the "JPEG as a Service" API.
#
# FastAPI reads the Python type hints and decorators below to build the
# HTTP routes, validate inputs, and generate the interactive docs at /docs.
# The routes only handle HTTP (inputs, errors, responses): all the image
# and compression logic lives in services/.

import math
from typing import Annotated

import numpy as np
from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import Response
from PIL import Image

from app.schemas import RGB, YUV, ChromaMode, JPEGResult
from services import images
from services.chroma import ChromaSubsampler
from services.color import ColorTranslator
from services.mini_jpeg import MiniJPEG

# The application object. Uvicorn (the web server that `fastapi run` starts)
# looks for this variable to know what to serve. The title shows up in /docs.
app = FastAPI(title="JPEG as a Service")

# Largest width/height accepted by /image/resize, so one request
# cannot ask for a huge image and use up the server's memory.
MAX_SIDE = 8000

# Tells /docs that these routes answer with a PNG image, not JSON.
PNG_RESPONSE = {200: {"content": {"image/png": {}}, "description": "The processed image, as PNG."}}


def read_upload(file: UploadFile) -> Image.Image:
    # Uploaded bytes -> Pillow image; a file that is not an image gives 400.
    try:
        return images.open_image(file.file.read())
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))


def png_response(image: Image.Image) -> Response:
    return Response(content=images.to_png(image), media_type="image/png")


# @app.get("/health") registers the function below as the handler for
# HTTP GET requests to the path /health.
@app.get("/health", tags=["status"])
def health() -> dict[str, str]:
    """Liveness check: if this answers, the server is up."""
    # FastAPI converts the returned dict to JSON automatically,
    # so the client receives: {"status": "ok"} with HTTP 200.
    return {"status": "ok"}


# The routes are plain `def`, not `async def`: the work is CPU-heavy, and
# FastAPI runs plain functions in a thread pool so the server stays responsive.

@app.post("/color/rgb-to-yuv", tags=["color"], summary="Convert an RGB colour to YUV")
def rgb_to_yuv(color: RGB) -> YUV:
    """Converts one RGB colour (each channel 0-255) to YUV with the BT.601
    coefficients. Values outside 0-255 are rejected with a 422 error."""
    y, u, v = ColorTranslator().rgb_to_yuv(color.r, color.g, color.b)
    return YUV(y=y, u=u, v=v)


@app.post("/image/resize", tags=["image"], summary="Resize an image",
          response_class=Response, responses=PNG_RESPONSE)
def resize_image(
    file: Annotated[UploadFile, File(description="Image to resize (PNG, JPEG, ...)")],
    width: Annotated[int, Form(gt=0, le=MAX_SIDE, description="New width in pixels")],
    height: Annotated[int, Form(gt=0, le=MAX_SIDE, description="New height in pixels")],
):
    """Resizes the uploaded image to exactly `width` x `height` pixels with
    bicubic interpolation and returns it as PNG. The aspect ratio is not kept."""
    image = read_upload(file)
    return png_response(images.resize(image, width, height))


@app.post("/image/chroma", tags=["image"], summary="Apply chroma subsampling",
          response_class=Response, responses=PNG_RESPONSE)
def chroma_subsampling(
    file: Annotated[UploadFile, File(description="Image to process")],
    mode: Annotated[ChromaMode, Form(description="4:4:4 keeps all colour, 4:2:2 halves it horizontally, 4:2:0 in both directions")],
):
    """Converts the image to YUV, keeps the luma (Y) intact and averages the
    chroma (U, V) over groups of pixels according to `mode`, then returns
    the result as PNG so you can see the colour detail that is lost."""
    image = read_upload(file)
    rgb = np.array(images.to_rgb(image))
    result = ChromaSubsampler().apply(rgb, mode.value)
    return png_response(Image.fromarray(result))


@app.post("/jpeg/encode", tags=["jpeg"], summary="Compress an image with Mini-JPEG")
def jpeg_encode(
    file: Annotated[UploadFile, File(description="Image to compress (converted to grayscale)")],
    quality: Annotated[int, Form(ge=1, le=100, description="JPEG quality, 1 (smallest) to 100 (best)")],
) -> JPEGResult:
    """Runs the Mini-JPEG from Seminar 1 on the grayscale image (8x8 blocks,
    DCT, quantization, zigzag, RLE), decodes it back and returns the
    compressed size in RLE pairs and the PSNR against the original.
    Large images take a few seconds: every block is processed in Python."""
    image = read_upload(file)
    jpeg = MiniJPEG()
    result = jpeg.evaluate(jpeg.to_grayscale(image), quality)
    # JSON has no "infinity": an identical image (PSNR = inf) is sent as null
    if math.isinf(result["psnr_db"]):
        result["psnr_db"] = None
    return JPEGResult(**result)
