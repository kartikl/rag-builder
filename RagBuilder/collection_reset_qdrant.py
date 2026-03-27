"""
Qdrant Collection Reset Script
Displays statistics and optionally deletes all collections from Qdrant.
"""

from collections import Counter
from qdrant_client import QdrantClient
from qdrant_client.models import Filter, FieldCondition, MatchValue


def print_collection_stats(client: QdrantClient, collection_name: str, sample_n: int = 20) -> None:
    """
    Print basic statistics about a Qdrant collection using a small sample.
    Designed to be safe for large collections (doesn't pull everything).
    """
    print("\n" + "=" * 80)
    print(f"Collection: {collection_name}")

    # 1) Get collection info
    try:
        collection_info = client.get_collection(collection_name)
        print(f"Total points: {collection_info.points_count}")
        print(f"Vector size: {collection_info.config.params.vectors.size}")
        print(f"Distance metric: {collection_info.config.params.vectors.distance}")
    except Exception as e:
        print(f"Collection info: <error> ({e})")
        return

    # If empty, nothing else to inspect
    if collection_info.points_count == 0:
        print("Empty collection.")
        return

    # 2) Sample records using scroll
    try:
        sample_size = min(sample_n, collection_info.points_count)
        result = client.scroll(
            collection_name=collection_name,
            limit=sample_size,
            with_payload=True,
            with_vectors=False  # Don't fetch vectors to save bandwidth
        )
        
        points, _ = result
        print(f"Sample size: {len(points)}")
        
        if not points:
            print("No points retrieved from sample.")
            return
        
        # 3) Sample IDs
        sample_ids = [str(p.id) for p in points[:10]]
        print(f"Sample IDs (first 10): {sample_ids}")
        
        # 4) Analyze payloads
        has_docs = any('document' in p.payload for p in points)
        has_metadata = any(len(p.payload) > 1 for p in points)
        
        print(f"Has documents in sample: {has_docs}")
        print(f"Has metadata in sample: {has_metadata}")
        
        # 5) Metadata key frequency
        key_counter = Counter()
        doc_lengths = []
        
        for p in points:
            if p.payload:
                key_counter.update(p.payload.keys())
                if 'document' in p.payload:
                    doc_lengths.append(len(p.payload['document']))
        
        if key_counter:
            top_keys = key_counter.most_common(10)
            print("Top payload keys (sample):")
            for k, v in top_keys:
                print(f"  - {k}: present in {v}/{len(points)} sampled points")
        
        # 6) Average document length
        if doc_lengths:
            avg_len = sum(doc_lengths) / len(doc_lengths)
            print(f"Avg document length (sample): {avg_len:.1f} chars")
            
    except Exception as e:
        print(f"Error sampling collection: {e}")


def delete_all_collections_with_stats(client: QdrantClient, sample_n: int = 20) -> None:
    """
    Lists all collections, prints stats for each, then deletes it.
    """
    collections = client.get_collections()
    print(f"Found {len(collections.collections)} collections")

    for col in collections.collections:
        name = col.name
        
        # Print stats before deletion
        print_collection_stats(client, name, sample_n=sample_n)

        # Delete
        print(f"Deleting collection: {name}")
        client.delete_collection(collection_name=name)

    print("\n✅ All collections deleted.")


def list_collections_only(client: QdrantClient, sample_n: int = 20) -> None:
    """
    Lists all collections and prints stats without deleting.
    """
    collections = client.get_collections()
    print(f"Found {len(collections.collections)} collections")

    for col in collections.collections:
        name = col.name
        print_collection_stats(client, name, sample_n=sample_n)

    print("\n✅ Statistics display complete.")


# -------------------------------
# Configuration
# -------------------------------

# Update host and port to match your Qdrant instance
QDRANT_HOST = "10.2.234.43"
QDRANT_PORT = 6333

# Create Qdrant client
client = QdrantClient(host=QDRANT_HOST, port=QDRANT_PORT)

# -------------------------------
# Optional safety gate:
# -------------------------------

# OPTION 1: Just view statistics (safer, doesn't delete)
list_collections_only(client, sample_n=20)

# OPTION 2: View statistics AND delete all collections (DANGEROUS!)
# Uncomment the line below to enable deletion:
# delete_all_collections_with_stats(client, sample_n=20)

print("\n" + "=" * 80)
print("Script complete!")
print("=" * 80)
