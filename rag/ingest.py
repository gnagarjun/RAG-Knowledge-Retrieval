import os
import re
import sys
import argparse
import chromadb
from chromadb.utils import embedding_functions

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_TXT_PATH = os.path.join(BASE_DIR, "..", "src", "main", "resources", "data.txt")
CHROMA_DB_PATH = os.path.join(BASE_DIR, "chroma_db")
COLLECTION_NAME = "distributed_systems"
EMBEDDING_MODEL = "all-MiniLM-L6-v2"


def parse_documents(filepath):
    documents = []
    current = None
    mode = None

    with open(filepath, "r") as f:
        for line in f:
            line = line.rstrip("\n")
            stripped = line.strip()

            if re.match(r"^\[DOC \d+\]$", stripped):
                if current:
                    documents.append(current)
                doc_num = int(re.search(r"\d+", stripped).group())
                current = {"id": f"doc_{doc_num}", "doc_num": doc_num, "title": "", "content": ""}
                mode = "header"
            elif stripped.startswith("Title:") and mode == "header":
                current["title"] = stripped[len("Title:"):].strip()
                mode = "title"
            elif stripped == "Content:" and current:
                mode = "content"
            elif stripped == "---":
                mode = None
            elif mode == "content" and stripped:
                current["content"] += stripped + " "

    if current:
        documents.append(current)

    return documents


def main():
    parser = argparse.ArgumentParser(description="Ingest data.txt into ChromaDB")
    parser.add_argument("--force", action="store_true", help="Delete and recreate the collection")
    args = parser.parse_args()

    print(f"Loading embedding model: {EMBEDDING_MODEL}")
    ef = embedding_functions.SentenceTransformerEmbeddingFunction(model_name=EMBEDDING_MODEL)

    client = chromadb.PersistentClient(path=CHROMA_DB_PATH)

    if args.force:
        try:
            client.delete_collection(COLLECTION_NAME)
            print(f"Deleted existing collection '{COLLECTION_NAME}'")
        except Exception:
            pass

    collection = client.get_or_create_collection(
        name=COLLECTION_NAME,
        embedding_function=ef,
        metadata={"hnsw:space": "cosine"},
    )

    if collection.count() > 0 and not args.force:
        print(f"Collection '{COLLECTION_NAME}' already has {collection.count()} documents.")
        print("Run with --force to re-ingest.")
        return

    print(f"Parsing documents from: {os.path.normpath(DATA_TXT_PATH)}")
    docs = parse_documents(DATA_TXT_PATH)
    print(f"Parsed {len(docs)} documents")

    print("Embedding and storing in ChromaDB...")
    collection.add(
        ids=[d["id"] for d in docs],
        documents=[f"Title: {d['title']}\n{d['content'].strip()}" for d in docs],
        metadatas=[{"doc_num": d["doc_num"], "title": d["title"]} for d in docs],
    )

    print(f"Done. Collection '{COLLECTION_NAME}' now has {collection.count()} documents.")
    print(f"ChromaDB persisted at: {os.path.normpath(CHROMA_DB_PATH)}")


if __name__ == "__main__":
    main()
