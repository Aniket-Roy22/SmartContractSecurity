from langchain_text_splitters import RecursiveCharacterTextSplitter
from load_documents import load_documents
from load_dataset import load_dataset


def split_documents():
    documents = load_documents() + load_dataset()
    splitter = RecursiveCharacterTextSplitter(chunk_size=800, chunk_overlap=100)
    chunks = splitter.split_documents(documents)
    return chunks


if __name__ == "__main__":
    chunks = split_documents()
    print("Chunks created:", len(chunks))
    print("Source:", chunks[0].metadata["source"])
    print(chunks[0].page_content)