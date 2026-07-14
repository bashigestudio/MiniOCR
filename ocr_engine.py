import os
import tempfile
from typing import Optional

import numpy as np
from PIL import Image
from rapidocr import RapidOCR


class OCREngine:
    def __init__(self, lang: str = 'ch', use_gpu: bool = False):
        self.lang = lang
        self.use_gpu = use_gpu
        self._ocr: Optional[RapidOCR] = None

    def _get_engine(self) -> RapidOCR:
        if self._ocr is None:
            params = None
            if self.use_gpu:
                params = {
                    'EngineConfig': {
                        'onnxruntime': {
                            'use_cuda': True,
                            'cuda_ep_cfg': {'device_id': 0},
                        }
                    }
                }
            self._ocr = RapidOCR(params=params)
        return self._ocr

    def recognize(self, image_path: str) -> str:
        engine = self._get_engine()
        result = engine(image_path)
        return self._parse_result(result)

    def recognize_from_image(self, image: Image.Image) -> str:
        engine = self._get_engine()
        result = engine(np.array(image))
        return self._parse_result(result)

    @staticmethod
    def _parse_result(result) -> str:
        if result is None or result.txts is None:
            return ''
        return '\n'.join(result.txts)

    def reload(self):
        self._ocr = None

    def set_language(self, lang: str):
        self.lang = lang
        self._ocr = None

    def set_gpu(self, use_gpu: bool):
        if use_gpu != self.use_gpu:
            self.use_gpu = use_gpu
            self._ocr = None
