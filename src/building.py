from google.cloud import documentai
from google.cloud.documentai_toolbox import document

from src.constants import *
from src.splitting import create_folder
from src.storage_uploading import *


def build_document(
        storage_client,
        bucket, input_subbucket, output_subbucket,
        file_name,
        save_json=False, download_json=False
    ):
    print(f"Building {file_name} in bucket {bucket}...")

    wrapped_doc = document.Document.from_gcs(
        gcs_bucket_name=bucket,
        gcs_prefix=input_subbucket
    )

    merged_doc = wrapped_doc.to_merged_documentai_document()

    if save_json:
        create_folder(JSON_FOLDER)

        json_file_name = file_name + JSON_SUFFIX
        print(f"Saving JSON for {json_file_name} to {JSON_FOLDER}.")

        save_to_json(merged_doc, JSON_FOLDER, json_file_name)

    built = build_document_from_shards(merged_doc)

    text_file_name = file_name + TXT_SUFFIX
    if download_json:
        create_folder(TEXT_FOLDER)

        print(f"Saving text for {text_file_name} to {TEXT_FOLDER}.")

        save_to_text(built, TEXT_FOLDER, text_file_name)

    blob_name = f"{output_subbucket}/{text_file_name}"

    bucket = storage_client.bucket(bucket)
    blob = bucket.blob(blob_name)
    blob.upload_from_string(built, content_type=f"{TXT_MIME}; charset=utf-8")

    print(f"Finished building {file_name} in bucket {bucket}.")


def build_document_from_shards(merged_doc):
    full_text = merged_doc.text
    pages = []

    for page in merged_doc.pages:
        body = get_groups(page, full_text)

        if body:
            pages.append(f"\n\n{body}")

    return "\n\n".join(pages)


def get_groups(page, full_text):
    groups = []

    if page.paragraphs:
        for paragraph in page.paragraphs:
            text = layout_to_text(paragraph.layout, full_text)

            if text:
                groups.append(text)
    elif page.blocks:
        for block in page.blocks:
            text = layout_to_text(block.layout, full_text)

            if text:
                groups.append(text)
    else:
        for line in page.lines:
            text = layout_to_text(line.layout, full_text)

            if text:
                groups.append(text)

    return "\n\n".join(groups)


def layout_to_text(layout, full_text):
    segments = layout.text_anchor.text_segments

    if not segments:
        raise ValueError("No text segments found.")

    return "".join(
        full_text[int(segment.start_index) : int(segment.end_index)] for segment in segments
    )


def save_to_json(merged_document, output_folder, file_name):
    with open(output_folder + file_name, encoding="utf-8", mode="w") as f:
        f.write(documentai.Document.to_json(merged_document))

    print(f"Saved JSON for {file_name} to {output_folder}.")


def save_to_text(merged_text, output_folder, file_name):
    with open(output_folder + file_name, encoding="utf-8", mode="w") as f:
        f.write(merged_text)

    print(f"Saved text for {file_name} to {output_folder}.")
