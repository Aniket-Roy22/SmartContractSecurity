from pathlib import Path
from ask_rag import database
from llm import ask_llm

topics = [
    "reentrancy attack and prevention",
    "integer overflow and underflow",
    "unchecked arithmetic in Solidity 0.8",
    "unchecked external call return value",
]


def audit_contract(code):
    context = ""
    for topic in topics:
        for document in database.similarity_search(topic, k=2):
            context = context + document.page_content + "\n\n"

    prompt = f"""You are a smart contract auditor.
Check the Solidity contract below for security problems.
Use the reference notes to help you. Report only problems that you can see in the contract.
For each problem give: name, function, severity, reason and fix.
If you find no problem, say "No issues found in this review", and that this does not guarantee the contract is safe.

Reference notes:
{context}

Contract:
{code}
"""

    return ask_llm(prompt)


if __name__ == "__main__":
    file_path = Path(input("Path of .sol file: "))
    if file_path.is_file():
        code = file_path.read_text(encoding="utf-8")
        print(audit_contract(code))
    else:
        print("File not found")