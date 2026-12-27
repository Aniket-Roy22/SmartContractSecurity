from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings
from split_documents import split_documents
from load_web import load_swc_pages


def get_database():
    embeddings = HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")
    database = Chroma(
        collection_name="smart_contract_kb",
        embedding_function=embeddings,
        persist_directory="chroma_db",
    )
    return database


if __name__ == "__main__":
    chunks = split_documents()
    swc_pages = load_swc_pages()
    database = get_database()
    database.reset_collection()

    for start in range(0, len(chunks), 500):
        database.add_documents(chunks[start:start + 500])
        print("Stored up to chunk", min(start + 500, len(chunks)))

    database.add_documents(swc_pages)

    print("Knowledge base ready!")