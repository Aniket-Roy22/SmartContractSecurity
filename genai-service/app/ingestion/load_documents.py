from pathlib import Path
from pypdf import PdfReader
from langchain_core.documents import Document

folder = Path("knowledge_base/sources")
skip_words = ["solana", "zecwallet", "zcoin", "mobilecoin", "dfinity", "filecoin", "snap"]


def is_skipped(file_name):
    for word in skip_words:
        if word in file_name.lower():
            return True
    return False


def load_documents():
    documents = []

    for pdf_file in folder.rglob("*.pdf"):
        if is_skipped(pdf_file.name):
            continue
        reader = PdfReader(pdf_file)
        text = ""
        for page in reader.pages:
            text = text + " " + page.extract_text()
        text = " ".join(text.split())
        if len(text) > 500:
            document = Document(page_content=text, metadata={"source": pdf_file.name})
            documents.append(document)

    for text_file in folder.rglob("*.txt"):
        text = text_file.read_text(encoding="utf-8", errors="ignore")
        document = Document(page_content=text, metadata={"source": text_file.name})
        documents.append(document)

    return documents


if __name__ == "__main__":
    documents = load_documents()
    print("Documents loaded:", len(documents))