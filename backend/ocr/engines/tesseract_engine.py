
import numpy as np
import pytesseract
from pytesseract import Output

from backend.ocr.engines.base import OCREngine, OCRLine


class TesseractEngine(OCREngine):
    name = "tesseract"

    def __init__(
        self,
        psm_modes: list[int],
        tesseract_cmd: str | None = None,
    ):
        self.psm_modes = psm_modes

        if tesseract_cmd:
            pytesseract.pytesseract.tesseract_cmd = tesseract_cmd

    def read(self, image: np.ndarray) -> list[OCRLine]:
        best: list[OCRLine] = []
        best_score = -1.0

        for psm in self.psm_modes:
            data = pytesseract.image_to_data(
                image,
                config=f"--oem 3 --psm {psm}",
                output_type=Output.DICT,
            )

            lines = self._group_lines(data)

            if not lines:
                continue

            total_chars = sum(
                len(line.text.strip()) for line in lines
            )

            avg_confidence = sum(
                line.confidence for line in lines
            ) / len(lines)

            text_bonus = min(total_chars / 100, 1.0) * 0.05
            score = avg_confidence + text_bonus

            if score > best_score:
                best = lines
                best_score = score

        return best

    @staticmethod
    def _group_lines(data) -> list[OCRLine]:
        groups: dict[tuple, list] = {}

        for i, raw in enumerate(data["text"]):
            text = raw.strip()
            conf = float(data["conf"][i])

            if not text or conf < 0:
                continue

            key = (
                data["block_num"][i],
                data["par_num"][i],
                data["line_num"][i],
            )

            groups.setdefault(key, []).append(
                (
                    data["left"][i],
                    data["top"][i],
                    data["width"][i],
                    data["height"][i],
                    text,
                    conf,
                )
            )

        lines = []

        for words in groups.values():
            words.sort(key=lambda w: w[0])

            bbox = (
                min(w[0] for w in words),
                min(w[1] for w in words),
                max(w[0] + w[2] for w in words),
                max(w[1] + w[3] for w in words),
            )

            lines.append(
                OCRLine(
                    " ".join(w[4] for w in words),
                    sum(w[5] for w in words) / len(words) / 100.0,
                    bbox,
                )
            )

        lines.sort(key=lambda line: (line.bbox[1], line.bbox[0]))
        return lines
