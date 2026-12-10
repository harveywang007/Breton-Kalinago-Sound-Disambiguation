import os
import pickle

from google.api_core.client_options import ClientOptions
from google.cloud import documentai

from src.constants import *


def get_from_pickle(filename):
    with open(filename, "rb") as f:
        return pickle.load(f)


def process(
        project_id,
        ocr_processor_id, ocr_processor_version_id,
        uploaded, output_bucket,
        native_pdf, two_columned
    ):
    native_pdf_uris, layout_uris, standard_ocr_uris = select_documents(
        uploaded, native_pdf, two_columned
    )

    opts = ClientOptions(api_endpoint=f"{LOCATION}-documentai.googleapis.com")
    process_client = documentai.DocumentProcessorServiceClient(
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
    # TODO (later) - Add layout processing for two-columned documents
    """
    run_batch(
        process_client,
        project_id,
        layout_processor_id,
        layout_processor_version_id,
        layout_uris,
        output_bucket,
        native_pdf=False,
    )
    """
    run_batch(
        process_client,
        project_id,
        ocr_processor_id,
        ocr_processor_version_id,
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
        return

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

    process_options = None
    # TODO (later) - Add style processing options for two-columned documents
    if "ocr" in processor_version_id:
        process_options = documentai.ProcessOptions(
            ocr_config=documentai.OcrConfig(
                enable_native_pdf_parsing=native_pdf
            )
        )
    # TODO (later) - Add layout processing options for two-columned documents
    """
    elif "layout" in processor_version_id:
        process_options = documentai.ProcessOptions(
            layout_config=documentai.ProcessOptions.LayoutConfig()
        )
    """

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
    for status in metadata.individual_process_statuses:
        print(status.input_gcs_source, status.status.code, status.status.message)

    if metadata.state != documentai.BatchProcessMetadata.State.SUCCEEDED:
        raise ValueError(f"Batch Process Failed: {metadata.state_message}")

    print("Batch process complete!")
