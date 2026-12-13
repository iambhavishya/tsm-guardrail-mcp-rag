import json
from pathlib import Path
import chromadb
from chromadb.utils import embedding_functions

KB_SOURCES_DIR = Path("data/kb_sources")
CHROMA_PATH = "./chroma_kb_db"
COLLECTION_NAME = "itsm_kb_multi_source"

def ingest_all_kb_sources():
    local_ef = embedding_functions.SentenceTransformerEmbeddingFunction(
        model_name="all-MiniLM-L6-v2"
    )

    client = chromadb.PersistentClient(path=CHROMA_PATH)
    collection = client.get_or_create_collection(
        name=COLLECTION_NAME,
        embedding_function=local_ef,
        metadata={"hnsw:space": "cosine"},
    )

    ids = []
    documents = []
    metadatas = []

    json_files = sorted(KB_SOURCES_DIR.glob("*.json"))
    if not json_files:
        raise FileNotFoundError(f"No KB JSON files found in {KB_SOURCES_DIR}")

    for file_path in json_files:
        with open(file_path, "r", encoding="utf-8") as f:
            records = json.load(f)

        for rec in records:
            doc_id = rec["doc_id"]
            source_name = rec.get("source_name", file_path.stem)
            title = rec["title"]
            category = rec.get("category", "General")
            content = rec["content"]

            enriched_text = (
                f"Source: {source_name}\n"
                f"Document ID: {doc_id}\n"
                f"Category: {category}\n"
                f"Title: {title}\n"
                f"Content: {content}"
            )

            ids.append(doc_id)
            documents.append(enriched_text)
            metadatas.append({
                "doc_id": doc_id,
                "source_name": source_name,
                "source_file": file_path.name,
                "title": title,
                "category": category,
            })

    collection.upsert(ids=ids, documents=documents, metadatas=metadatas)
    print(f"Indexed {len(ids)} documents from {len(json_files)} KB sources into '{COLLECTION_NAME}'.")

if __name__ == "__main__":
    ingest_all_kb_sources()