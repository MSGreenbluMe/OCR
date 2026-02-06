"""PP-StructureV3 OCR wrapper — initializes once, reused per request."""

from paddleocr import PPStructureV3

_pipeline = None


def get_pipeline() -> PPStructureV3:
    """Return the singleton PPStructureV3 pipeline (lazy init)."""
    global _pipeline
    if _pipeline is None:
        _pipeline = PPStructureV3()
    return _pipeline


def run_ocr(image_path: str) -> str:
    """Run OCR on an image and return the extracted markdown/text.

    Args:
        image_path: Path to the image file.

    Returns:
        Concatenated markdown text from all prediction results.
    """
    pipeline = get_pipeline()
    result = pipeline.predict(image_path)

    texts = []
    for item in result:
        if hasattr(item, "markdown") and item.markdown:
            texts.append(item.markdown)
        elif hasattr(item, "text") and item.text:
            texts.append(item.text)
        elif isinstance(item, dict):
            texts.append(item.get("markdown") or item.get("text", ""))

    return "\n".join(texts)
