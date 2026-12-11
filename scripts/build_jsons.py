from concurrent.futures import ProcessPoolExecutor

from google.cloud import documentai
from google.cloud.documentai_toolbox import document

from src.constants import *
from src.splitting import create_folder
from src.building import *


def main():
    mapping = {
        "URI 1": "1654 - Boyer - Véritable relation - Dict",
        "URI 2": "1655 - Pelleprat - Introduction à la langue des galibis",
        "URI 3": "Biet - Voyage de la France equinoxiale en lisle de Cayenne",
        "URI 4": "Carib Grammar - Dict",
        "URI 5": "Dictionaire caraibe-francois - Dict",
        "URI 6": "Dictionaire francois-caraibe - Dict",
        "URI 7": "Grammaire caraibe - Catéchisme",
        "URI 8": "Grammaire caraibe - Chanson",
        "URI 9": "Grammaire caraibe - Grammaire",
        "URI 10": "Grammaire caraibe - Introduction",
        "URI 11": "Grammaire caraibe - Lettre",
        "URI 12": "La langue arawak de Guyane - Lokono",
        "URI 13": "A Carib Dictionary - Dict",
        "URI 14": "Wayuu Dictionary - Wayuu"
    }

    create_folder(JSON_FOLDER)

    parallelize_building(mapping, BUCKET, JSON_FOLDER)


def parallelize_building(mapping, bucket, output_folder):
    if not mapping:
        raise ValueError("No files provided for building!")

    print(f"Starting the building process for {len(mapping)} files...")

    with ProcessPoolExecutor() as executor:
        futures = []

        for uri, name in mapping.items():
            futures.append(executor.submit(build_jsons, bucket, uri, output_folder, name))

        for future in futures:
            future.result()

    print("Finished building all files.")


def build_jsons(bucket, input_folder, output_folder, file_name):
    print(f"Building JSON for {file_name} in bucket {bucket}...")

    wrapped_doc = document.Document.from_gcs(
        gcs_bucket_name=bucket,
        gcs_prefix=input_folder
    )

    built_json = wrapped_doc.to_merged_documentai_document()

    print(f"Built JSON for {file_name} in bucket {bucket}.")
    print(f"Saving JSON for {file_name} to {output_folder}.")

    save_to_json(built_json, output_folder, file_name)


def save_to_json(merged_document, output_folder, file_name):
    with open(output_folder + file_name + JSON_SUFFIX, "w") as f:
        f.write(documentai.Document.to_json(merged_document))

    print(f"Saved JSON for {file_name} to {output_folder}.")


if __name__ == "__main__":
    main()
