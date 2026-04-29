from __future__ import annotations

import os
from pathlib import Path

from wx_pay_notify.ocr.engine import OcrEngine


def _configure_paddle_runtime() -> None:
    os.environ.setdefault("FLAGS_use_mkldnn", "0")
    os.environ.setdefault("FLAGS_use_onednn", "0")
    os.environ.setdefault("FLAGS_enable_pir_api", "0")
    os.environ.setdefault("FLAGS_enable_pir_in_executor", "0")


class PaddleOcrEngine(OcrEngine):
    def __init__(self) -> None:
        self._ocr = None

    def read_texts(self, image_path: str | Path) -> list[str]:
        ocr = self._load()
        cv2, np = self._load_image_libs()
        img = cv2.imdecode(np.fromfile(str(image_path), dtype=np.uint8), cv2.IMREAD_COLOR)
        result = ocr.predict(img)

        texts: list[str] = []
        for item in result:
            rec_texts = item.get("rec_texts") or []
            texts.extend(str(text) for text in rec_texts)
        return texts

    def _load(self):
        if self._ocr is not None:
            return self._ocr

        _configure_paddle_runtime()
        import paddle
        from paddleocr import PaddleOCR

        self._set_paddle_flags(paddle)
        current_device = "gpu" if (paddle.is_compiled_with_cuda() and paddle.device.get_device().startswith("gpu")) else "cpu"
        self._ocr = PaddleOCR(
            device=current_device,
            use_doc_orientation_classify=False,
            use_doc_unwarping=False,
            use_textline_orientation=False,
        )
        return self._ocr

    def _set_paddle_flags(self, paddle) -> None:
        flags = {
            "FLAGS_use_mkldnn": False,
            "FLAGS_use_onednn": False,
            "FLAGS_enable_pir_api": False,
            "FLAGS_enable_pir_in_executor": False,
        }
        for name, value in flags.items():
            try:
                paddle.set_flags({name: value})
            except Exception:
                continue

    def _load_image_libs(self):
        import cv2
        import numpy as np

        return cv2, np
