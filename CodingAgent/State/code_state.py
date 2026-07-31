from typing import Annotated, TypedDict, Sequence

from langchain_core.messages import BaseMessage
from langgraph.graph import add_messages


class CodeState(TypedDict):
    messages: Annotated[Sequence[BaseMessage], add_messages]
    next_step: str
    # File-by-file pipeline state
    file_queue: list[str]       # Remaining file paths to generate (ordered)
    current_file: str           # The single file being generated right now
    file_retry_count: int       # How many times current_file was rejected (max 3)
