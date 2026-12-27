from langchain_community.document_loaders import WebBaseLoader


def load_swc_pages():
    documents = []

    for number in range(100, 137):
        swc_id = "SWC-" + str(number)
        url = "https://swcregistry.io/docs/" + swc_id + "/"

        page = WebBaseLoader(url).load()[0]
        page.page_content = swc_id + "\n" + page.page_content[:4000]
        page.metadata["swc_id"] = swc_id

        documents.append(page)
        print("Loaded", swc_id)

    return documents