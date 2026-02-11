import os
from dotenv import load_dotenv
from openai import AzureOpenAI

load_dotenv()  

client = AzureOpenAI(
    api_key=os.getenv("AZURE_OPENAI_API_KEY"),
    azure_endpoint=os.getenv("AZURE_OPENAI_ENDPOINT"),
    api_version="2024-12-01-preview",
)

def call_llm(deployment_name: str, messages: list, max_tokens: int, temperature: float = 0.7):
    response = client.chat.completions.create(
        model=deployment_name,  # MUST be deployment name
        messages=messages,
        max_tokens=max_tokens,
        temperature=temperature
    )
    
    # Debug info
    choice = response.choices[0]
    print(f"\n[DEBUG] LLM Response Info:")
    print(f"  Finish Reason: {choice.finish_reason}")
    if hasattr(response, 'usage'):
        print(f"  Token Usage: {response.usage}")
    
    return choice.message.content



