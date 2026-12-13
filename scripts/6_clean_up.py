import shutil

from google.cloud import storage

from src.constants import *


def main():
    delete_cred_folder()

    delete_data_folder()

    delete_bucket()


def delete_cred_folder():
    shutil.rmtree(CRED_FOLDER, ignore_errors=True)

    print(f"{CRED_FOLDER} deleted!")


def delete_data_folder():
    shutil.rmtree(DATA_PREFIX, ignore_errors=True)

    print(f"{DATA_PREFIX} deleted!")


def delete_bucket():
    storage_client = storage.Client()

    bucket = storage_client.get_bucket(BUCKET)

    for folder in [BUCKET_INPUT_FOLDER, BUCKET_OUTPUT_FOLDER, BUCKET_RECON_FOLDER]:
        blobs = list(bucket.list_blobs(prefix=folder))

        bucket.delete_blobs(blobs)

    bucket.delete()

    print(f"Bucket {bucket.name} deleted")


if __name__ == "__main__":
    main()
