import json
import re

from google.cloud import documentai
from google.cloud.documentai_toolbox import document

from src.constants import *


def build_document(bucket, input_folder, output_folder, file_name):
    print(f"Building JSON for {file_name} in bucket {bucket}...")

    wrapped_doc = document.Document.from_gcs(
        gcs_bucket_name=bucket,
        gcs_prefix=input_folder
    )

    built_json = wrapped_doc.to_merged_documentai_document()

    print(f"Built JSON for {file_name} in bucket {bucket}.")
    print(f"Saving JSON for {file_name} to {output_folder}.")

    save_to_json(built_json, output_folder, file_name)


def build_documents(documents, download=False):
    for doc_id, shards in documents.items():
        print(f"Processing {doc_id} with {len(shards)} shards...")

        shards.sort(key=sort_number)

        full_text = ""
        for shard_blob in shards:
            json_data = json.loads(shard_blob.download_as_text())
            full_text += json_data.get("text", "")

        print(f"{doc_id} reassembled.")

        if download:
            download_text(TRANSCRIPT_FOLDER, doc_id, full_text)


def save_to_json(merged_document, output_folder, file_name):
    with open(output_folder + file_name + JSON_SUFFIX, "w") as f:
        f.write(documentai.Document.to_json(merged_document))

    print(f"Saved JSON for {file_name} to {output_folder}.")
