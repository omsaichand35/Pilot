import os
import time
from langchain_openai import ChatOpenAI
from openai import InternalServerError, APIError, APITimeoutError

llm = ChatOpenAI(
    base_url="https://integrate.api.nvidia.com/v1",
    api_key=os.getenv("NVIDIA_API_KEY"),
    model="nvidia/nemotron-3-ultra-550b-a55b",
    temperature=0.5,
    top_p=0.95,
    max_tokens=16384,
    max_retries=6,
    timeout=120.0
)

review_llm = ChatOpenAI(
    base_url="https://integrate.api.nvidia.com/v1",
    api_key=os.getenv("NVIDIA_API_KEY"),
    model="nvidia/nemotron-3-ultra-550b-a55b",
    temperature=0.5,
    top_p=0.95,
    max_tokens=16384,
    max_retries=6,
    timeout=120.0
)

test_llm = ChatOpenAI(
    base_url="https://integrate.api.nvidia.com/v1",
    api_key=os.getenv("NVIDIA_API_KEY"),
    model="nvidia/nemotron-3-ultra-550b-a55b",
    temperature=0.5,
    top_p=0.95,
    max_tokens=16384,
    max_retries=6,
    timeout=120.0
)

doc_llm = ChatOpenAI(
    base_url="https://integrate.api.nvidia.com/v1",
    api_key=os.getenv("NVIDIA_API_KEY"),
    model="nvidia/nemotron-3-ultra-550b-a55b",
    temperature=0.5,
    top_p=0.95,
    max_tokens=16384,
    max_retries=6,
    timeout=120.0
)

def safe_llm_invoke(llm_instance, messages, retries=5, initial_delay=2.0):
    """
    Safely invoke LLM with automatic exponential backoff retry for transient 5xx server errors and 504 timeouts.
    """
    delay = initial_delay
    for attempt in range(1, retries + 1):
        try:
            return llm_instance.invoke(messages)
        except (InternalServerError, APIError, APITimeoutError, Exception) as e:
            if attempt == retries:
                raise e
            print(f"\n[API Notice] Transient LLM error ({e}). Retrying in {delay}s (Attempt {attempt}/{retries})...")
            time.sleep(delay)
            delay *= 2