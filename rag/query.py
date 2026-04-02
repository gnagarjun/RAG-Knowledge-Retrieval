import os
import sys
import anthropic
import chromadb
from chromadb.utils import embedding_functions

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CHROMA_DB_PATH = os.path.join(BASE_DIR, "chroma_db")
COLLECTION_NAME = "distributed_systems"
EMBEDDING_MODEL = "all-MiniLM-L6-v2"
N_RESULTS = 3

SYSTEM_PROMPT = (
    "You are a helpful assistant that answers questions about distributed systems and software architecture. "
    "Answer ONLY based on the provided context. "
    "If the context does not contain enough information to answer the question, say so clearly. "
    "Do not make up information."
)


def build_collection():
    ef = embedding_functions.SentenceTransformerEmbeddingFunction(model_name=EMBEDDING_MODEL)
    client = chromadb.PersistentClient(path=CHROMA_DB_PATH)
    try:
        collection = client.get_collection(name=COLLECTION_NAME, embedding_function=ef)
    except Exception:
        print("Error: ChromaDB collection not found. Run 'python ingest.py' first.")
        sys.exit(1)

    if collection.count() == 0:
        print("Error: Collection is empty. Run 'python ingest.py' first.")
        sys.exit(1)

    return collection


def ask(collection, claude_client, question):
    results = collection.query(
        query_texts=[question],
        n_results=N_RESULTS,
        include=["documents", "metadatas", "distances"],
    )

    docs = results["documents"][0]
    metas = results["metadatas"][0]

    context_block = "\n\n".join(
        f"[{meta['title']}]\n{doc}" for doc, meta in zip(docs, metas)
    )

    user_message = f"Context from knowledge base:\n{context_block}\n\nQuestion: {question}\n\nAnswer:"

    response = claude_client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=1024,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": user_message}],
    )

    return response.content[0].text


def main():
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        print("Error: ANTHROPIC_API_KEY environment variable is not set.")
        sys.exit(1)

    collection = build_collection()
    claude_client = anthropic.Anthropic(api_key=api_key)

    # Single question mode
    if len(sys.argv) > 1:
        question = " ".join(sys.argv[1:])
        answer = ask(collection, claude_client, question)
        print(answer)
        return

    # Interactive REPL mode
    print("RAG Query CLI — type your question and press Enter. Type 'quit' to exit.\n")
    while True:
        try:
            question = input("> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break

        if not question:
            continue
        if question.lower() in ("quit", "exit", "q"):
            break

        answer = ask(collection, claude_client, question)
        print(f"\n{answer}\n")


if __name__ == "__main__":
    main()
