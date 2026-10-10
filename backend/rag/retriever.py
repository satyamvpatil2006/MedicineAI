
from .embeddings import encode_query
from .vector_store import DEFAULT_INDEX_DIR, load_index


def search_medicines(
    query,
    top_k=5,
    index_dir=DEFAULT_INDEX_DIR,
):
    """
    Retrieve medicines with text similar to the user's query.

    Scores measure embedding similarity, not authenticity or
    clinical suitability.
    """
    if top_k < 1:
        raise ValueError("top_k must be at least 1.")

    index, records = load_index(index_dir)

    query_vector = encode_query(query)

    result_count = min(top_k, index.ntotal)

    scores, positions = index.search(query_vector, result_count)

    results = []

    for score, position in zip(scores[0], positions[0]):
        if position < 0:
            continue

        record = records[int(position)]

        results.append({
            "similarity_score": round(float(score), 4),
            "product_id": record.get("product_id"),
            "brand_name": record.get("brand_name"),
            "manufacturer": record.get("manufacturer"),
            "primary_ingredient": record.get("primary_ingredient"),
            "primary_strength": record.get("primary_strength"),
            "active_ingredients": record.get("active_ingredients_text"),
            "dosage_form": record.get("dosage_form"),
            "therapeutic_class": record.get("therapeutic_class"),
            "price_inr": record.get("price_inr"),
            "search_text": record.get("search_text"),
        })

    return results
