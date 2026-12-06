from src.constants import *
from src.transcription import *


def main():
    native_pdf = {
        "A Carib Dictionary - Dict",
        "Wayuu Dictionary - Dict"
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

    transcribe_files()


if __name__ == "__main__":
    main()
