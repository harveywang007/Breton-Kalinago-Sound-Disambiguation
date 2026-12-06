from src.constants import *
from src.transcription import *





def main():
    native_pdf = [
        "A Carib Dictionary - Dict",
        "Wayuu Dictionary - Dict"
    ]

    two_columned = [

    ]


    gcs_creds = service_account.Credentials.from_service_account_file(GCS)
    storage_client = storage.Client(credentials=gcs_creds)

    storage_client = transcribe_files(PROC_VERS_ID, PROJ_ID, PROC_ID,
                                      GCS_TRANSCRIBING, SPLITTED_FOLDER, BUCKET)

    documents = get_documents(BUCKET, GCS_TRANSCRIBED, storage_client)

    build_documents(documents, download=True)


if __name__ == "__main__":
    main()
