"""Build the FAISS medicine index from backend/data/raw/indian_pharma_data.csv.

Usage (from the project root):
    python -m scripts.build_index [--max-rows N]
"""
import argparse

from backend.rag.vector_store import build_index

parser = argparse.ArgumentParser()
parser.add_argument("--max-rows", type=int, default=None)
args = parser.parse_args()

build_index(max_rows=args.max_rows)
