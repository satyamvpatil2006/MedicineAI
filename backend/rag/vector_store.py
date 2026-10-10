
import json
import shutil
import uuid
from pathlib import Path

import faiss

from .embeddings import encode_documents, get_embedding_model
from .ingest import DEFAULT_CSV_PATH, iter_clean_records


PROJECT_ROOT = Path(__file__).resolve().parents[2]

DEFAULT_INDEX_DIR = (
    PROJECT_ROOT / "backend" / "data" / "processed" / "rag_index"
)

INDEX_FILE = "medicines.faiss"
RECORDS_FILE = "medicines.jsonl"
CURRENT_FILE = "CURRENT"


def build_index(
    csv_path=DEFAULT_CSV_PATH,
    index_dir=DEFAULT_INDEX_DIR,
    max_rows=None,
    chunksize=1000,
    batch_size=16,
):
    """
    Build a new index in a separate generation.

    The active index is switched only after the new generation
    has been written and checked successfully.
    """
    if max_rows is not None and max_rows < 1:
        raise ValueError("max_rows must be at least 1 or None.")

    if chunksize < 1 or batch_size < 1:
        raise ValueError("chunksize and batch_size must be positive.")

    index_dir = Path(index_dir)
    generations_dir = index_dir / "generations"
    generations_dir.mkdir(parents=True, exist_ok=True)

    generation_id = uuid.uuid4().hex
    staging_dir = index_dir / f".building-{generation_id}"
    final_generation_dir = generations_dir / f"generation-{generation_id}"

    model = get_embedding_model()
    dimension = model.get_embedding_dimension()
    index = faiss.IndexFlatIP(dimension)

    batch_records = []
    indexed_count = 0

    def add_batch(records, output_file):
        nonlocal indexed_count

        if not records:
            return

        texts = [record["search_text"] for record in records]
        vectors = encode_documents(texts, batch_size=batch_size)

        if vectors.shape != (len(records), dimension):
            raise ValueError(
                f"Unexpected embedding shape: {vectors.shape}; "
                f"expected ({len(records)}, {dimension})."
            )

        index.add(vectors)

        for record in records:
            output_file.write(
                json.dumps(record, ensure_ascii=False) + "\n"
            )

        indexed_count += len(records)
        print(f"Indexed {indexed_count} medicine records...")

    print(f"Source CSV: {csv_path}")
    print(f"Index directory: {index_dir}")

    try:
        staging_dir.mkdir()

        records_path = staging_dir / RECORDS_FILE

        with records_path.open("w", encoding="utf-8") as output_file:
            for record in iter_clean_records(
                csv_path=csv_path,
                chunksize=chunksize,
            ):
                batch_records.append(record)

                limit_reached = (
                    max_rows is not None
                    and indexed_count + len(batch_records) >= max_rows
                )

                if len(batch_records) >= batch_size or limit_reached:
                    add_batch(batch_records, output_file)
                    batch_records = []

                if max_rows is not None and indexed_count >= max_rows:
                    break

            if batch_records:
                add_batch(batch_records, output_file)

        if indexed_count == 0:
            raise ValueError(
                "No usable medicine records were indexed. "
                "Check the CSV path and column names."
            )

        if index.ntotal != indexed_count:
            raise ValueError(
                f"Index has {index.ntotal} vectors, "
                f"but {indexed_count} records were written."
            )

        index_path = staging_dir / INDEX_FILE
        faiss.write_index(index, str(index_path))

        # Validate the saved index and record file before activation.
        saved_index = faiss.read_index(str(index_path))

        with records_path.open("r", encoding="utf-8") as file:
            saved_record_count = sum(
                1 for line in file if line.strip()
            )

        if (
            saved_index.ntotal != indexed_count
            or saved_record_count != indexed_count
        ):
            raise ValueError(
                "Saved index validation failed. "
                "The existing active index will not be switched."
            )

        # Publish the complete generation as one directory.
        staging_dir.rename(final_generation_dir)

        # Switch the active generation through one atomic file replacement.
        current_temp = index_dir / f".CURRENT-{generation_id}.tmp"
        current_temp.write_text(
            final_generation_dir.name,
            encoding="utf-8",
        )

        try:
            current_temp.replace(index_dir / CURRENT_FILE)
        finally:
            if current_temp.exists():
                current_temp.unlink()

        print("\nIndex built and validated successfully.")
        print(f"Records indexed: {indexed_count}")
        print(f"Active generation: {final_generation_dir}")
        print(f"FAISS index: {final_generation_dir / INDEX_FILE}")
        print(f"Medicine records: {final_generation_dir / RECORDS_FILE}")

        return indexed_count

    except Exception:
        # Remove incomplete staging output; don't change the active index.
        if staging_dir.exists():
            shutil.rmtree(staging_dir, ignore_errors=True)
        raise


def load_index(index_dir=DEFAULT_INDEX_DIR):
    """Load the active, validated generation."""
    index_dir = Path(index_dir)
    current_path = index_dir / CURRENT_FILE

    if not current_path.exists():
        raise FileNotFoundError(
            "No active RAG index exists. Run build_index() first."
        )

    generation_name = current_path.read_text(
        encoding="utf-8"
    ).strip()

    # Reject unexpected paths in the pointer file.
    if (
        not generation_name.startswith("generation-")
        or Path(generation_name).name != generation_name
    ):
        raise ValueError("The active index pointer is invalid.")

    generation_dir = index_dir / "generations" / generation_name
    index_path = generation_dir / INDEX_FILE
    records_path = generation_dir / RECORDS_FILE

    if not index_path.exists() or not records_path.exists():
        raise FileNotFoundError(
            "The active index generation is incomplete."
        )

    index = faiss.read_index(str(index_path))

    records = []
    with records_path.open("r", encoding="utf-8") as file:
        for line in file:
            if line.strip():
                records.append(json.loads(line))

    if index.ntotal != len(records):
        raise ValueError(
            f"Index contains {index.ntotal} vectors but "
            f"{len(records)} records were loaded."
        )

    return index, records
