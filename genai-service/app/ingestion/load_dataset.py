import csv
from langchain_core.documents import Document

file_path = "knowledge_base/processed/cleaned/train.csv"


def get_examples(label, label_name):
    examples = []
    with open(file_path, encoding="utf-8-sig") as file:
        for row in csv.DictReader(file):
            if float(row[label]) == 1 and len(row["code"]) < 3000:
                text = "Known vulnerability: " + label_name + "\n" + row["code"]
                source = "train.csv id " + row["id"]
                examples.append(Document(page_content=text, metadata={"source": source, "label": label_name}))
            if len(examples) == 20:
                break
    return examples


def load_dataset():
    reentrancy = get_examples("RE", "reentrancy")
    overflow = get_examples("OF", "integer overflow")
    return reentrancy + overflow


if __name__ == "__main__":
    print("Examples loaded:", len(load_dataset()))