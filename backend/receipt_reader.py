from functools import lru_cache
from pathlib import Path

from transformers import DonutProcessor, VisionEncoderDecoderModel

import torch
from PIL import Image

import re
from decimal import Decimal


MODEL_DIR = Path(__file__).resolve().parent.parent / "models" / "receipt_extractor"


@lru_cache(maxsize=1)
def load_receipt_model():
    processor = DonutProcessor.from_pretrained(MODEL_DIR, local_files_only=True)
    model = VisionEncoderDecoderModel.from_pretrained(MODEL_DIR, local_files_only=True)
    model.eval()
    return processor, model

@torch.inference_mode()
def read_receipt(image: Image.Image) -> dict:
    processor, model = load_receipt_model()

    # Prepare the image and tell Donut to use its CORD receipt-parsing task.
    pixels = processor(image.convert("RGB"), return_tensors="pt").pixel_values
    prompt = processor.tokenizer(
        "<s_cord-v2>",
        add_special_tokens=False,
        return_tensors="pt",
    ).input_ids

    output = model.generate(
        pixel_values=pixels.to(model.device),
        decoder_input_ids=prompt.to(model.device),
        max_length=model.decoder.config.max_position_embeddings,
        pad_token_id=processor.tokenizer.pad_token_id,
        eos_token_id=processor.tokenizer.eos_token_id,
    )

    # Keep the field tags: token2json uses them to identify names and prices.
    text = processor.batch_decode(output, skip_special_tokens=False)[0]
    for token in (processor.tokenizer.pad_token, processor.tokenizer.eos_token):
        if token:
            text = text.replace(token, "")

    receipt_text = text.partition("<s_cord-v2>")[2]
    if not receipt_text.strip():
        raise ValueError(f"No receipt fields found in model output: {text[:200]!r}")

    return processor.token2json(receipt_text)

def extract_subtotal(receipt: dict) -> Decimal:
    entries = receipt.get("sub_total", [])

    # Donut can return one dictionary or a list of dictionaries.
    if isinstance(entries, dict):
        entries = [entries]

    if not isinstance(entries, list):
        raise ValueError("Unreadable subtotal section.")

    amounts = set()

    for entry in entries:
        if not isinstance(entry, dict):
            continue

        raw = entry.get("subtotal_price")
        if raw is None:
            continue

        text = str(raw).strip().removeprefix("₹").removeprefix("$").strip()

        # Accept 17000, 17,000, 1,70,000 and amounts like 149.50.
        pattern = r"(?:\d+|\d{1,3}(?:,\d{3})+|\d{1,2}(?:,\d{2})+,\d{3})(?:\.\d{1,2})?"
        if re.fullmatch(pattern, text):
            amounts.add(Decimal(text.replace(",", "")))

    if len(amounts) != 1:
        raise ValueError("Could not identify one clear subtotal.")

    return amounts.pop()