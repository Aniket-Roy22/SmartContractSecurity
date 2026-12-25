import os
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI

load_dotenv()

model_name = os.getenv("LLM_MODEL")
print("Using model:", model_name)

llm = ChatGoogleGenerativeAI(model=model_name)

response = llm.invoke("Explain reentrancy in Solidity in 5 simple lines.")

print(response.text)