import sys
import time

from PIL import Image

from backend.ocr.config import get_settings
from backend.ocr.engines import get_engine
from backend.ocr.engines.runner import ocr_best_variant
from backend.ocr.preprocessing.normalize import normalize


s = get_settings()
rgb = normalize(Image.open(sys.argv[1]), s.work_long_side)

t = time.time()
lines, variant = ocr_best_variant(rgb, get_engine(), s)

print(f"Best variant: {variant}   Time: {time.time() - t:.1f}s")

for line in lines:
    print(f"{line.confidence:.2f}  {line.text}")