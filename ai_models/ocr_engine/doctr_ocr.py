import logging

try:
    from doctr.models import ocr_predictor
    from doctr.io import DocumentFile
except ImportError:
    pass

logger = logging.getLogger(__name__)

class OCREngine:
    def __init__(self):
        self.enabled = False
        try:
            self.model = ocr_predictor(pretrained=True)
            self.enabled = True
        except Exception:
            self.model = None

    def extract_text(self, file_path: str) -> str:
        logger.info(f"Running OCR on {file_path}")
        if not self.enabled:
            logger.warning("DocTR not available. Returning empty OCR text.")
            return ""
        
        try:
            doc = DocumentFile.from_pdf(file_path)
            result = self.model(doc)
            text = ""
            for page in result.pages:
                for block in page.blocks:
                    for line in block.lines:
                        for word in line.words:
                            text += word.value + " "
                        text += "\n"
            return text
        except Exception as e:
            logger.error(f"OCR failed: {e}")
            return ""
