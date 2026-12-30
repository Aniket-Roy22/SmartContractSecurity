import json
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
Check the Solidity contract below for security problems and bugs.
Use the reference notes to help you. Report only problems that you can see in the contract.
Reply with only a JSON list, with no other text.
Each item must have these keys: "vulnerability", "severity", "function", "explanation", "fix".
The severity must be High, Medium or Low.
If you find no problem, reply with an empty list: []

Reference notes:
{context}

Contract:
{code}
"""

    answer = ask_llm(prompt)
    if answer is None:
        raise RuntimeError("The LLM call failed")

    # keep only the part from [ to ], in case the model adds extra text
    start = answer.find("[")
    end = answer.rfind("]") + 1
    if start == -1 or end == 0:
        raise ValueError("The model did not return a list: " + answer)

    # turn the text into a Python list
    return json.loads(answer[start:end])


if __name__ == "__main__":
    file_path = Path(input("Path of .sol file: "))
    if file_path.is_file():
        code = file_path.read_text(encoding="utf-8")
        findings = audit_contract(code)
        print(json.dumps(findings, indent=2))
    else:
        print("File not found")