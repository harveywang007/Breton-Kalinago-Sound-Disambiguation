import os
import pickle

from google.cloud.storage import transfer_manager

from src.constants import *


def upload_to_gcs(storage_client, bucket_name, bucket_folder, input_dir):
    bucket = get_bucket(storage_client, bucket_name)
    bucket_folder_mod = bucket_folder + "/"

    filenames = get_filenames(input_dir)

    print(f"Uploading file in {input_dir} to Cloud Storage...")

    results = transfer_manager.upload_many_from_filenames(
        bucket,
        filenames,
        source_directory=input_dir,
        blob_name_prefix=bucket_folder_mod,
        max_workers=8
    )

    uploaded = []
    failed = []
    for name, result in zip(filenames, results):
        if isinstance(result, Exception):
            print(f"Failed to upload {name} due to exception: {result}")
            failed.append(name)
        else:
            print(f"Uploaded {name} to {bucket.name}.")
            uploaded.append(
                f"gs://{bucket.name}/{bucket_folder_mod}{name}"
            )

    if failed:
        raise RuntimeError(
            "Could not upload: " + ", ".join(failed)
        )

    return uploaded


def get_bucket(storage_client, bucket_prefix):
    bucket = storage_client.lookup_bucket(bucket_prefix)

    if bucket:
        print(f"{bucket_prefix.capitalize()} already exists.")

        return storage_client.bucket(bucket_prefix)
    else:
        print(f"{bucket_prefix.capitalize()} does not exist. Creating...")

        return storage_client.create_bucket(bucket_prefix, location=LOCATION)


def get_filenames(input_dir):
    return os.listdir(input_dir)


def save_to_pickle(obj, filename):
    with open(filename, "wb") as f:
        pickle.dump(obj, f)
