import os

from google.api_core.client_options import ClientOptions
from google.cloud import documentai, storage
from google.cloud.storage import transfer_manager
from google.oauth2 import service_account

from src.constants import *


def transcribe_files(
        project_id, processor_id, processor_version_id,
        storage_client,
        bucket_prefix, input_bucket, output_bucket,
        input_dir, output_dir,
        **kwargs):

    upload_to_gcs(storage_client, input_dir, bucket_prefix, output_dir)

    process(project_id, processor_id, processor_version_id, input_bucket, output_bucket)


def upload_to_gcs(storage_client, input_dir, bucket_name, output_dir, location):
    bucket = get_bucket(storage_client, bucket_name, location)

    filenames = get_filenames(input_dir)

    print(f"Uploading file in {input_dir} to Cloud Storage...")

    results = transfer_manager.upload_many_from_filenames(
        bucket,
        filenames,
        source_directory=input_dir,
        blob_name_prefix=output_dir,
        max_workers=8
    )

    for name, result in zip(filenames, results):
        if isinstance(result, Exception):
            print(f"Failed to upload {name} due to exception: {result}")
        else:
            print(f"Uploaded {name} to {bucket.name}.")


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


def process(
        project_id, processor_id, processor_version_id,
        input_bucket, output_bucket
    ):
    prefix = documentai.GcsPrefix(gcs_uri_prefix=input_bucket)
    input_config = documentai.BatchDocumentsInputConfig(gcs_prefix=prefix)

    sharding_config = documentai.DocumentOutputConfig.GcsOutputConfig.ShardingConfig(pages_per_shard=10)
    gcs_output_config = documentai.DocumentOutputConfig.GcsOutputConfig(
        gcs_uri=output_bucket,
        field_mask=FIELD_MASK,
        sharding_config=sharding_config
        )
    output_config = documentai.DocumentOutputConfig(gcs_output_config=gcs_output_config)

    doc_creds = service_account.Credentials.from_service_account_file(DOC_AI)
    opts = ClientOptions(api_endpoint=f"{LOCATION}-documentai.googleapis.com")
    process_client = documentai.DocumentProcessorServiceClient(credentials=doc_creds, client_options=opts)

    if processor_version_id:
        name = process_client.processor_version_path(
            project_id, LOCATION, processor_id, processor_version_id
        )
    else:
        name = process_client.processor_path(project_id, LOCATION, processor_id)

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
