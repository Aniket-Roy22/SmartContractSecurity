from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings
from config import CHROMA_DIR, COLLECTION_NAME
from llm import ask_llm

embeddings = HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")
database = Chroma(
    collection_name=COLLECTION_NAME,
    embedding_function=embeddings,
    persist_directory=str(CHROMA_DIR),
)


def ask_rag(question):
    results = []

    # if the question has SWC numbers, get those exact pages
    if "swc" in question.lower():
        for number in range(100, 137):
            if str(number) in question:
                swc_id = "SWC-" + str(number)
                results = results + database.similarity_search(question, k=1, filter={"swc_id": swc_id})

    # otherwise, search by meaning
    if len(results) == 0:
        results = database.similarity_search(question, k=4)

    context = ""
    sources = []
    for document in results:
        context = context + document.page_content + "\n\n"
        if document.metadata["source"] not in sources:
            sources.append(document.metadata["source"])

    prompt = f"""You are a smart contract security assistant.
Answer the question using only the context below, in simple words.
If the context does not contain the answer, say that you do not know.
Code examples from train.csv are only hints, because their labels describe a whole contract.

Context:
{context}

Question: {question}
"""

    answer = ask_llm(prompt)
    return answer, sources


if __name__ == "__main__":
    question = input("Ask a question: ")
    answer, sources = ask_rag(question)
    print("\nAnswer:", answer)
    print("\nSources:", sources)