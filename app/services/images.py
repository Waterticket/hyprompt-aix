"""Validate bounded photos before adding them to the transaction."""
from io import BytesIO
import warnings

from PIL import Image, UnidentifiedImageError

from ..models import InspectionImage

MAX_IMAGES = 5
MAX_IMAGE_BYTES = 5 * 1024 * 1024
MAX_IMAGE_PIXELS = 20_000_000
IMAGE_TYPES = {'JPEG': 'image/jpeg', 'PNG': 'image/png', 'WEBP': 'image/webp'}


def inspection_images(files, errors):
    return uploaded_images(files, errors, InspectionImage)


def uploaded_images(files, errors, image_model):
    uploads = [file for file in files if file.filename]
    if len(uploads) > MAX_IMAGES:
        errors['images'] = f'이미지는 최대 {MAX_IMAGES}장까지 첨부할 수 있습니다.'
        return []
    images = []
    for file in uploads:
        data = file.read(MAX_IMAGE_BYTES + 1)
        if len(data) > MAX_IMAGE_BYTES:
            errors['images'] = '이미지는 한 장당 5MB 이하로 첨부해주세요.'
            return []
        try:
            with warnings.catch_warnings():
                warnings.simplefilter('error', Image.DecompressionBombWarning)
                with Image.open(BytesIO(data)) as image:
                    mimetype = IMAGE_TYPES.get(image.format)
                    if not mimetype:
                        raise ValueError()
                    if image.width * image.height > MAX_IMAGE_PIXELS:
                        errors['images'] = '이미지는 한 장당 2,000만 화소 이하로 첨부해주세요.'
                        return []
                    image.verify()
                # verify() alone does not decode JPEG pixel data.
                with Image.open(BytesIO(data)) as image:
                    image.load()
        except (UnidentifiedImageError, OSError, SyntaxError, ValueError,
                Image.DecompressionBombError, Image.DecompressionBombWarning):
            errors['images'] = '올바른 JPEG·PNG·WebP 이미지 파일을 첨부해주세요.'
            return []
        filename = file.filename.replace('\\', '/').rsplit('/', 1)[-1]
        filename = ''.join(char for char in filename if char.isprintable())[:120] or '점검 사진'
        images.append(image_model(filename=filename, mimetype=mimetype, data=data))
    return images
