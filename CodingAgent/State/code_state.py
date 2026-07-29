from typing import Annotated, TypedDict, Sequence, Literal

from langchain_core.messages import BaseMessage
from langgraph.graph import add_messages


class CodeState(TypedDict):
    messages: Annotated[Sequence[BaseMessage], add_messages]
    next_step: str
