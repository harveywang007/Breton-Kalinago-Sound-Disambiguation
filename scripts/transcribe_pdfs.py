from src.constants import *
from src.transcription import *


def main():
    native_pdf = {
        "A Carib Dictionary - Dict",
        "Wayuu Dictionary - Wayuu"
    }

    two_columned = {
        "Dictionaire caraibe-francois - Dict",
        "Dictionaire francois-caraibe - Dict",
        "Grammaire caraibe - Grammaire",
        "Grammaire caraibe - Introduction",
        "Grammaire caraibe - Catéchisme",
        "Grammaire caraibe - Chanson",
        "Grammaire caraibe - Lettre",
        "La langue arawak de Guyane - Lokono"
    }

    pickled = get_from_pickle(PICKLED)

    process(
        project_id=PROJ_ID,
        ocr_processor_id=OCR_PROC_ID,
        ocr_processor_version_id=OCR_PROC_VERS_ID,
        layout_processor_id=LAYOUT_PROC_ID,
        layout_processor_version_id=LAYOUT_PROC_VERS_ID,
        uploaded=pickled,
        output_bucket=OUTPUT_BUCKET,
        native_pdf=native_pdf,
        two_columned=two_columned,
    )


if __name__ == "__main__":
    main()
