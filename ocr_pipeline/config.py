from pathlib import Path
import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]

DATA_DIR = PROJECT_ROOT / "data"
INPUT_PDF_DIR = DATA_DIR / "input" / "pdf"
OUTPUT_LOG_DIR = DATA_DIR / "output" / "log"
OUTPUT_TEXT_DIR = DATA_DIR / "output" / "text"
TMP_IMAGE_DIR = DATA_DIR / "output" / "tmp_images"

OUTPUT_JSON_DIR = DATA_DIR / "output" / "json"

VLLM_HOST = os.getenv("VLLM_HOST", "demo6.ki-ansbach.de/hostedmodels")
API_BASE_URL = f"https://{VLLM_HOST}/v1/chat/completions"
DEEPSEEK_OCR_MODEL = os.getenv("DEEPSEEK_OCR_MODEL", "DeepSeek-OCR")

CLEAN_TMP_IMAGES_AFTER_RUN = True
