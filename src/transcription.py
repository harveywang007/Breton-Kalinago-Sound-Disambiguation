import os

from google.api_core.client_options import ClientOptions
from google.cloud import documentai, storage
from google.cloud.storage import transfer_manager
from google.oauth2 import service_account

from src.constants import *


native_pdf = [
    "A Carib Dictionary - Dict",
    "Wayuu Dictionary - Dict"
]
non_native_pdf = [

]


def transcribe_files(processor_version_id, project_id, processor_id,
                     prefix_name, directory, bucket_name):
    gcs_creds = service_account.Credentials.from_service_account_file(GCS)
    storage_client = storage.Client(credentials=gcs_creds)

    upload_to_gcs(storage_client, directory, bucket_name, prefix_name)

    _ = process(GCS_INPUT, GCS_OUTPUT,
                processor_version_id, project_id,
                LOCATION, processor_id)

    return storage_client


def upload_to_gcs(storage_client, directory, bucket_name, prefix):
    bucket = get_bucket(storage_client, bucket_name)

    filenames = get_filenames(SPLITTED_FOLDER)

    print(f"Uploading file in {directory} to Cloud Storage...")

    results = transfer_manager.upload_many_from_filenames(
        bucket,
        filenames,
        source_directory=SPLITTED_FOLDER,
        blob_name_prefix=prefix,
        max_workers=8
    )

    for name, result in zip(filenames, results):
        if isinstance(result, Exception):
            print(f"Failed to upload {name} due to exception: {result}")
        else:
            print(f"Uploaded {name} to {bucket.name}.")


def get_bucket(storage_client, bucket_name, location=LOCATION):
    bucket = storage_client.lookup_bucket(bucket_name)

    if bucket:
        print(f"{bucket_name.capitalize()} already exists.")

        return storage_client.bucket(bucket_name)
    else:
        print(f"{bucket_name.capitalize()} does not exist. Creating...")

        return storage_client.create_bucket(bucket_name, location=location)


def get_filenames(directory):
    return os.listdir(directory)


def process(prefix_name, output_path, processor_version_id, project_id, location, processor_id):
    prefix = documentai.GcsPrefix(gcs_uri_prefix=prefix_name)
    input_config = documentai.BatchDocumentsInputConfig(gcs_prefix=prefix)

    sharding_config = documentai.DocumentOutputConfig.GcsOutputConfig.ShardingConfig(pages_per_shard=10)
    gcs_output_config = documentai.DocumentOutputConfig.GcsOutputConfig(
        gcs_uri=output_path,
        field_mask=FIELD_MASK,
        sharding_config=sharding_config
        )
    output_config = documentai.DocumentOutputConfig(gcs_output_config=gcs_output_config)

    doc_creds = service_account.Credentials.from_service_account_file(DOC_AI)
    opts = ClientOptions(api_endpoint=f"{location}-documentai.googleapis.com")
    process_client = documentai.DocumentProcessorServiceClient(credentials=doc_creds, client_options=opts)

    if processor_version_id:
        name = process_client.processor_version_path(
            project_id, location, processor_id, processor_version_id
        )
    else:
        name = process_client.processor_path(project_id, location, processor_id)

    request = documentai.BatchProcessRequest(
        name=name,
        input_documents=input_config,
        document_output_config=output_config
    )

    print("Processing...")
    operation = process_client.batch_process_documents(request=request)

    try:
        operation.result(timeout=86400)
    except Exception as e:
        print(e)

    metadata = documentai.BatchProcessMetadata(operation.metadata)

    if metadata.state != documentai.BatchProcessMetadata.State.SUCCEEDED:
        raise ValueError(f"Batch Process Failed: {metadata.state_message}")

    print("Batch process complete!")
