from ocr_pipeline.cli.ocr_cli import main as ocr_main
from ocr_pipeline.cli.json_cli import main as json_main
from ocr_pipeline.cli.tasks_cli import main as tasks_main


def main() -> None:
    # 1. OCR über alle PDFs laufen lassen
    ocr_main()
    # 2. JSON erzeugen + Metadaten
    json_main()
    # 3. JSON's befüllen
    tasks_main()    


if __name__ == "__main__":
    main()
