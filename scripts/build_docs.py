from concurrent.futures import ProcessPoolExecutor

from google.cloud import storage

from src.constants import *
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

    storage_client = storage.Client(project=PROJ_ID)
    for uri, name in mapping.items():
        build_document(
            storage_client,
            BUCKET, uri, BUCKET_RECON_FOLDER,
            name,
            save_json=True, download_json=True
        )

    """
    parallelize_building(
        storage_client,
        mapping,
        BUCKET, BUCKET_RECON_FOLDER,
        True, True
    )
    """


def parallelize_building(
        storage_client,
        mapping,
        bucket, output_subbucket,
        save_json, download_json
    ):
    if not mapping:
        raise ValueError("No files provided for building!")

    print(f"Starting the building process for {len(mapping)} files...")

    with ProcessPoolExecutor() as executor:
        futures = []

        for uri, name in mapping.items():
            futures.append(
                executor.submit(
                    build_document,
                    storage_client,
                    bucket, uri, output_subbucket,
                    name,
                    save_json, download_json
                )
            )

        for future in futures:
            future.result()

    print("Finished building all files.")


if __name__ == "__main__":
    main()
