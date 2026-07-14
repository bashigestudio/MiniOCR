from typing import List

from PIL import Image
import fitz


class PDFHandler:
    @staticmethod
    def convert_to_images(pdf_path: str, dpi: int = 300) -> List[Image.Image]:
        images: List[Image.Image] = []
        doc = fitz.open(pdf_path)
        scale = dpi / 72.0
        mat = fitz.Matrix(scale, scale)
        for page_num in range(len(doc)):
            page = doc[page_num]
            pix = page.get_pixmap(matrix=mat)
            img = Image.frombytes('RGB', [pix.width, pix.height], pix.samples)
            images.append(img)
        doc.close()
        return images

    @staticmethod
    def get_page_count(pdf_path: str) -> int:
        doc = fitz.open(pdf_path)
        count = len(doc)
        doc.close()
        return count
