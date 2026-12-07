import os
import json

from google.api_core.client_options import ClientOptions
from google.cloud import documentai
from google.cloud.storage import transfer_manager
from google.oauth2 import service_account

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


def process(
        project_id,
        ocr_processor_id, ocr_processor_version_id,
        layout_processor_id, layout_processor_version_id,
        uploaded, output_bucket,
        native_pdf, two_columned
    ):
    native_pdf_uris, layout_uris, standard_ocr_uris = select_documents(
        uploaded, native_pdf, two_columned
    )

    doc_creds = service_account.Credentials.from_service_account_file(DOC_AI)
    opts = ClientOptions(api_endpoint=f"{LOCATION}-documentai.googleapis.com")
    process_client = documentai.DocumentProcessorServiceClient(
        credentials=doc_creds,
        client_options=opts,
    )

    output_bucket = output_bucket.rstrip("/")
    run_batch(
            process_client,
            project_id,
            ocr_processor_id,
            ocr_processor_version_id,
            standard_ocr_uris,
            output_bucket,
            native_pdf=False,
        )
    run_batch(
        process_client,
        project_id,
        ocr_processor_id,
        ocr_processor_version_id,
        native_pdf_uris,
        output_bucket,
        native_pdf=True,
    )
    run_batch(
        process_client,
        project_id,
        layout_processor_id,
        layout_processor_version_id,
        layout_uris,
        output_bucket,
        native_pdf=False,
    )


def select_documents(uploaded, native_pdf, two_columned):
    native_pdf_uris = []
    layout_uris = []
    standard_ocr_uris = []

    for uri in uploaded:
        name = os.path.splitext(os.path.split(uri)[-1])[0]

        if name in native_pdf:
            native_pdf_uris.append(uri)
        elif name in two_columned:
            layout_uris.append(uri)
        else:
            standard_ocr_uris.append(uri)

    return native_pdf_uris, layout_uris, standard_ocr_uris


def run_batch(
        process_client,
        project_id,
        processor_id,
        processor_version_id,
        input_uris,
        output_uri,
        native_pdf
    ):
    if not input_uris:
        raise ValueError("No input URIs provided for batch processing.")

    documents = [
        documentai.GcsDocument(
            gcs_uri=uri,
            mime_type=PDF_MIME,
        ) for uri in input_uris
    ]
    input_config = documentai.BatchDocumentsInputConfig(
        gcs_documents=documentai.GcsDocuments(documents=documents)
    )

    sharding_config = (
        documentai.DocumentOutputConfig.GcsOutputConfig.ShardingConfig(
            pages_per_shard=10
        )
    )
    gcs_output_config = documentai.DocumentOutputConfig.GcsOutputConfig(
        gcs_uri=output_uri,
        sharding_config=sharding_config,
    )
    output_config = documentai.DocumentOutputConfig(
        gcs_output_config=gcs_output_config
    )

    if processor_version_id:
        name = process_client.processor_version_path(
            project_id, LOCATION, processor_id, processor_version_id
        )
    else:
        name = process_client.processor_path(project_id, LOCATION, processor_id)

    # TODO (later) - Add style processing options for two-columned documents
    process_options = documentai.ProcessOptions(
        ocr_config=documentai.OcrConfig(
            enable_native_pdf_parsing=native_pdf
        )
    )

    request = documentai.BatchProcessRequest(
        name=name,
        input_documents=input_config,
        document_output_config=output_config,
        process_options=process_options
    )

    print("Processing...")
    operation = process_client.batch_process_documents(request=request)
    operation.result(timeout=86400)

    metadata = documentai.BatchProcessMetadata(operation.metadata)

    if metadata.state != documentai.BatchProcessMetadata.State.SUCCEEDED:
        raise ValueError(f"Batch Process Failed: {metadata.state_message}")

    print("Batch process complete!")
