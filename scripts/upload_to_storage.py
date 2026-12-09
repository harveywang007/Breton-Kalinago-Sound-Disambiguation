from google.cloud import storage

from src.constants import *
from src.storage_uploading import *


def main():
    storage_client = storage.Client(project=PROJ_ID)

    uploaded = upload_to_gcs(
        storage_client, BUCKET, BUCKET_INPUT_FOLDER, DICT_FOLDER
    )

    save_to_pickle(uploaded, PICKLED)


if __name__ == "__main__":
    main()
