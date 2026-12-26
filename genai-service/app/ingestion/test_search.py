from build_database import get_database

database = get_database()

question = input("Ask a question: ")
results = database.similarity_search(question, k=3)

for document in results:
    print("------------------------------")
    print("Source:", document.metadata["source"])
    print(document.page_content)