import os
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI

load_dotenv()


def ask_llm(question):
    try:
        model_name = os.getenv("LLM_MODEL")
        llm = ChatGoogleGenerativeAI(model=model_name)
        response = llm.invoke(question)
        return response.text
    except Exception as error:
        print("LLM error:", error)
        return None


if __name__ == "__main__":
    print(ask_llm("Say hello in one line."))