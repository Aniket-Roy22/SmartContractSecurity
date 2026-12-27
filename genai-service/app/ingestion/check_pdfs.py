from pathlib import Path
from pypdf import PdfReader

folder = Path("knowledge_base/sources")

for pdf_file in folder.rglob("*.pdf"):
    reader = PdfReader(pdf_file)
    text = ""
    for page in reader.pages:
        text = text + page.extract_text()
    print(pdf_file.name, len(text))