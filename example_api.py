from fastapi import FastAPI
from pydantic import BaseModel

from ai_guard import GuardConfig, GuardMode, GuardResult, guarded_call

app = FastAPI(title="AI-Guard Example")


class AskRequest(BaseModel):
    text: str
    system_prompt: str | None = None
    mode: GuardMode = "block"


def demo_llm(messages: list[dict[str, str]]) -> str:
    return f"OK: {messages[-1]['content']}"


@app.post("/ask", response_model=GuardResult)
def ask(req: AskRequest) -> GuardResult:
    config = GuardConfig(max_chars=2000, mode=req.mode)
    return guarded_call(demo_llm, req.text, system_prompt=req.system_prompt, config=config)
