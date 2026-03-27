from collections import Counter
import chromadb
from chromadb.config import Settings

def print_collection_stats(collection, sample_n: int = 20) -> None:
    """
    Print basic statistics about a Chroma collection using a small sample.
    Designed to be safe for large collections (doesn't pull everything).
    """
    name = getattr(collection, "name", "<unknown>")
    print("\n" + "=" * 80)
    print(f"Collection: {name}")

    # 1) Count
    try:
        total = collection.count()
        print(f"Total items: {total}")
    except Exception as e:
        print(f"Total items: <error> ({e})")
        total = None

    # If empty, nothing else to inspect
    if total == 0:
        print("Empty collection.")
        return

    # 2) Sample records (peek is the most convenient)
    sample = None
    try:
        # peek returns a dict with keys: ids, documents, metadatas, embeddings (optional)
        sample = collection.peek(min(sample_n, total if isinstance(total, int) else sample_n))
    except Exception as e:
        print(f"peek() failed ({e}). Trying get() as fallback...")
        try:
            # fallback: get a small sample; if your Chroma version doesn't support 'limit',
            # you'll need a different approach.
            sample = collection.get(
                include=["ids", "documents", "metadatas", "embeddings"]
            )
            # If this returns everything, trim locally to sample_n
            for k in ["ids", "documents", "metadatas", "embeddings"]:
                if k in sample and sample[k] is not None:
                    sample[k] = sample[k][:sample_n]
        except Exception as e2:
            print(f"get() fallback failed ({e2}). Unable to sample records.")
            sample = None

    if not sample:
        print("No sample available.")
        return

    ids = sample.get("ids") or []
    docs = sample.get("documents")
    metas = sample.get("metadatas")
    embs = sample.get("embeddings")

    # 3) Sample IDs
    print(f"Sample size: {len(ids)}")
    print(f"Sample IDs (first 10): {ids[:10]}")

    # 4) Presence + quick checks
    has_docs = isinstance(docs, list) and any(d is not None and d != "" for d in docs)
    has_metas = isinstance(metas, list) and any(m is not None for m in metas)
    has_embs = isinstance(embs, list) and len(embs) > 0 and embs[0] is not None

    print(f"Has documents in sample: {has_docs}")
    print(f"Has metadatas in sample: {has_metas}")
    print(f"Has embeddings in sample: {has_embs}")

    # 5) Embedding dimensionality (if embeddings exist)
    if has_embs:
        try:
            # embeddings are typically list[list[float]]
            dim = len(embs[0])
            print(f"Embedding dimension (from first sample): {dim}")
        except Exception as e:
            print(f"Embedding dimension: <error> ({e})")

    # 6) Metadata key frequency (from sample)
    if has_metas:
        key_counter = Counter()
        for m in metas:
            if isinstance(m, dict):
                key_counter.update(m.keys())

        if key_counter:
            top_keys = key_counter.most_common(10)
            print("Top metadata keys (sample):")
            for k, v in top_keys:
                print(f"  - {k}: present in {v}/{len(metas)} sampled rows")

    # 7) Optional: average document length (sample)
    if has_docs:
        try:
            lengths = [len(d) for d in docs if isinstance(d, str)]
            if lengths:
                avg_len = sum(lengths) / len(lengths)
                print(f"Avg document length (sample): {avg_len:.1f} chars")
        except Exception as e:
            print(f"Avg document length: <error> ({e})")


def delete_all_collections_with_stats(client, sample_n: int = 20) -> None:
    """
    Lists all collections, prints stats for each, then deletes it.
    """
    collections = client.list_collections()
    print(f"Found {len(collections)} collections")

    for c in collections:
        # c may be a Collection object or a lightweight wrapper depending on client
        name = getattr(c, "name", None) or str(c)
        try:
            collection = client.get_collection(name=name)
        except Exception:
            # Some versions already return Collection objects in list_collections()
            collection = c

        # Print stats before deletion
        print_collection_stats(collection, sample_n=sample_n)

        # Delete
        print(f"Deleting collection: {name}")
        client.delete_collection(name=name)

    print("\n✅ All collections deleted.")


# -------------------------------
# Choose ONE client configuration:
# -------------------------------

# (A) Local in-memory / default local
client = chromadb.Client()

# (B) Persistent on-disk (uncomment + set path)
# client = chromadb.Client(Settings(persist_directory="./chroma_data", anonymized_telemetry=False))

# (C) Remote HTTP server (uncomment + set host/port)
# client = chromadb.HttpClient(host="from collections import Counter
import chromadb
from chromadb.config import Settings

def print_collection_stats(collection, sample_n: int = 20) -> None:
    """
    Print basic statistics about a Chroma collection using a small sample.
    Designed to be safe for large collections (doesn't pull everything).
    """
    name = getattr(collection, "name", "<unknown>")
    print("\n" + "=" * 80)
    print(f"Collection: {name}")

    # 1) Count
    try:
        total = collection.count()
        print(f"Total items: {total}")
    except Exception as e:
        print(f"Total items: <error> ({e})")
        total = None

    # If empty, nothing else to inspect
    if total == 0:
        print("Empty collection.")
        return

    # 2) Sample records (peek is the most convenient)
    sample = None
    try:
        # peek returns a dict with keys: ids, documents, metadatas, embeddings (optional)
        sample = collection.peek(min(sample_n, total if isinstance(total, int) else sample_n))
    except Exception as e:
        print(f"peek() failed ({e}). Trying get() as fallback...")
        try:
            # fallback: get a small sample; if your Chroma version doesn't support 'limit',
            # you'll need a different approach.
            sample = collection.get(
                include=["ids", "documents", "metadatas", "embeddings"]
            )
            # If this returns everything, trim locally to sample_n
            for k in ["ids", "documents", "metadatas", "embeddings"]:
                if k in sample and sample[k] is not None:
                    sample[k] = sample[k][:sample_n]
        except Exception as e2:
            print(f"get() fallback failed ({e2}). Unable to sample records.")
            sample = None

    if not sample:
        print("No sample available.")
        return

    ids = sample.get("ids") or []
    docs = sample.get("documents")
    metas = sample.get("metadatas")
    embs = sample.get("embeddings")

    # 3) Sample IDs
    print(f"Sample size: {len(ids)}")
    print(f"Sample IDs (first 10): {ids[:10]}")

    # 4) Presence + quick checks
    has_docs = isinstance(docs, list) and any(d is not None and d != "" for d in docs)
    has_metas = isinstance(metas, list) and any(m is not None for m in metas)
    has_embs = isinstance(embs, list) and len(embs) > 0 and embs[0] is not None

    print(f"Has documents in sample: {has_docs}")
    print(f"Has metadatas in sample: {has_metas}")
    print(f"Has embeddings in sample: {has_embs}")

    # 5) Embedding dimensionality (if embeddings exist)
    if has_embs:
        try:
            # embeddings are typically list[list[float]]
            dim = len(embs[0])
            print(f"Embedding dimension (from first sample): {dim}")
        except Exception as e:
            print(f"Embedding dimension: <error> ({e})")

    # 6) Metadata key frequency (from sample)
    if has_metas:
        key_counter = Counter()
        for m in metas:
            if isinstance(m, dict):
                key_counter.update(m.keys())

        if key_counter:
            top_keys = key_counter.most_common(10)
            print("Top metadata keys (sample):")
            for k, v in top_keys:
                print(f"  - {k}: present in {v}/{len(metas)} sampled rows")

    # 7) Optional: average document length (sample)
    if has_docs:
        try:
            lengths = [len(d) for d in docs if isinstance(d, str)]
            if lengths:
                avg_len = sum(lengths) / len(lengths)
                print(f"Avg document length (sample): {avg_len:.1f} chars")
        except Exception as e:
            print(f"Avg document length: <error> ({e})")


def delete_all_collections_with_stats(client, sample_n: int = 20) -> None:
    """
    Lists all collections, prints stats for each, then deletes it.
    """
    collections = client.list_collections()
    print(f"Found {len(collections)} collections")

    for c in collections:
        # c may be a Collection object or a lightweight wrapper depending on client
        name = getattr(c, "name", None) or str(c)
        try:
            collection = client.get_collection(name=name)
        except Exception:
            # Some versions already return Collection objects in list_collections()
            collection = c

        # Print stats before deletion
        print_collection_stats(collection, sample_n=sample_n)

        # Delete
        print(f"Deleting collection: {name}")
        client.delete_collection(name=name)

    print("\n✅ All collections deleted.")



# (C) Remote HTTP server (uncomment + set host/port)
client = chromadb.HttpClient(host="10.2.234.43", port=8000)

# -------------------------------
# Optional safety gate:
# -------------------------------

delete_all_collections_with_stats(client, sample_n=20)

# -------------------------------
# Optional safety gate:
# -------------------------------


delete_all_collections_with_stats(client, sample_n=20)