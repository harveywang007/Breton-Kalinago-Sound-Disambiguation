from google.oauth2 import service_account
from google.cloud import storage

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

    gcs_creds = service_account.Credentials.from_service_account_file(GCS)
    storage_client = storage.Client(credentials=gcs_creds)

    uploaded = upload_to_gcs(
        storage_client, BUCKET, BUCKET_INPUT_FOLDER, DICT_FOLDER
    )

    process(
        project_id=PROJ_ID,
        ocr_processor_id=OCR_PROC_ID,
        ocr_processor_version_id=OCR_PROC_VERS_ID,
        layout_processor_id=LAYOUT_PROC_ID,
        layout_processor_version_id=LAYOUT_PROC_VERS_ID,
        uploaded=uploaded,
        output_bucket=OUTPUT_BUCKET,
        native_pdf=native_pdf,
        two_columned=two_columned,
    )


if __name__ == "__main__":
    main()
