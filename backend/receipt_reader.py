from functools import lru_cache
from pathlib import Path

from transformers import DonutProcessor, VisionEncoderDecoderModel


MODEL_DIR = Path(__file__).resolve().parent.parent / "models" / "receipt_extractor"


@lru_cache(maxsize=1)
def load_receipt_model():
    processor = DonutProcessor.from_pretrained(MODEL_DIR, local_files_only=True)
    model = VisionEncoderDecoderModel.from_pretrained(MODEL_DIR, local_files_only=True)
    model.eval()
    return processor, model