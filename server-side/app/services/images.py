"""ディスクへ退避せず、multipartを容量制限付きで受信してRGB画像にする。"""
from io import BytesIO
import warnings

from fastapi import Request
from PIL import Image, ImageOps, UnidentifiedImageError
from python_multipart import MultipartParser
from python_multipart.exceptions import MultipartParseError
from python_multipart.multipart import parse_options_header

from app.config import MAX_IMAGE_BYTES, MAX_IMAGE_PIXELS
from app.schemas.errors import ApiError

MAX_MULTIPART_OVERHEAD = 65_536
IMAGE_TYPES = {b"image/jpeg": "JPEG", b"image/png": "PNG"}


def invalid_form() -> ApiError:
    return ApiError("VALIDATION_ERROR", "multipartのimageに画像を1枚指定してください。")


async def receive_image(request: Request) -> tuple[bytearray, str]:
    content_type, options = parse_options_header(request.headers.get("content-type", ""))
    boundary = options.get(b"boundary", b"")
    if content_type != b"multipart/form-data" or not boundary or len(boundary) > 200:
        raise invalid_form()
    data = bytearray()
    header_name, header_value = bytearray(), bytearray()
    headers: dict[bytes, bytes] = {}
    parts, header_bytes = 0, 0
    complete = False
    image_format = ""

    def part_begin():
        nonlocal parts
        parts += 1
        if parts != 1:
            raise invalid_form()

    def header_field(chunk, start, end):
        header_name.extend(chunk[start:end])

    def header_data(chunk, start, end):
        header_value.extend(chunk[start:end])

    def header_end():
        name = bytes(header_name).lower()
        if name in headers:
            raise invalid_form()
        headers[name] = bytes(header_value)
        header_name.clear()
        header_value.clear()

    def headers_finished():
        nonlocal image_format
        disposition, params = parse_options_header(headers.get(b"content-disposition", b""))
        if disposition != b"form-data" or params.get(b"name") != b"image" or not params.get(b"filename"):
            raise invalid_form()
        mime, _ = parse_options_header(headers.get(b"content-type", b""))
        if mime not in IMAGE_TYPES:
            raise ApiError("UNSUPPORTED_IMAGE_TYPE", "JPEGまたはPNG画像を指定してください。")
        image_format = IMAGE_TYPES[mime]

    def part_data(chunk, start, end):
        if len(data) + end - start > MAX_IMAGE_BYTES:
            raise ApiError("IMAGE_TOO_LARGE", "画像は10MB以下にしてください。")
        data.extend(chunk[start:end])

    def end():
        nonlocal complete
        complete = True

    # ヘッダーを細かいチャンクに分けた場合もメモリー使用を制限する。
    def bounded_header(callback):
        def accept(chunk, start, end):
            nonlocal header_bytes
            header_bytes += end - start
            if header_bytes > MAX_MULTIPART_OVERHEAD:
                raise invalid_form()
            callback(chunk, start, end)
        return accept

    parser = MultipartParser(boundary, {
        "on_part_begin": part_begin, "on_header_field": bounded_header(header_field),
        "on_header_value": bounded_header(header_data), "on_header_end": header_end,
        "on_headers_finished": headers_finished, "on_part_data": part_data, "on_end": end,
    })
    received = 0
    try:
        async for chunk in request.stream():
            received += len(chunk)
            if received > MAX_IMAGE_BYTES + MAX_MULTIPART_OVERHEAD:
                raise ApiError("IMAGE_TOO_LARGE", "画像は10MB以下にしてください。")
            parser.write(chunk)
        parser.finalize()
    except (MultipartParseError, ValueError) as error:
        raise invalid_form() from error
    if not complete or parts != 1 or not image_format:
        raise invalid_form()
    return data, image_format


def decode_image(data: bytes | bytearray, declared_format: str) -> Image.Image:
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(BytesIO(data)) as source:
                if source.format not in IMAGE_TYPES.values():
                    raise ApiError("UNSUPPORTED_IMAGE_TYPE", "JPEGまたはPNG画像を指定してください。")
                if source.format != declared_format:
                    raise ApiError("INVALID_IMAGE", "画像形式とContent-Typeが一致しません。")
                if source.width * source.height > MAX_IMAGE_PIXELS or getattr(source, "n_frames", 1) != 1:
                    raise ApiError("INVALID_IMAGE", "画像の画素数またはフレーム数が対応範囲外です。")
                source.verify()
            # verifyと全画素のデコードは別途行い、EXIF方向を適用してRGBへ統一する。
            with Image.open(BytesIO(data)) as source:
                source.load()
                with ImageOps.exif_transpose(source) as oriented:
                    return oriented.convert("RGB")
    except (UnidentifiedImageError, OSError, ValueError, SyntaxError,
            Image.DecompressionBombError, Image.DecompressionBombWarning) as error:
        raise ApiError("INVALID_IMAGE", "画像を読み込めません。JPEGまたはPNG画像を確認してください。") from error
