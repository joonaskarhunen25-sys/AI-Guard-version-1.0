from fastapi import FastAPI
from pydantic import BaseModel

from ai_guard import GuardConfig, GuardResult, guarded_call

app = FastAPI(title="AI-Guard Example")
CONFIG = GuardConfig(max_chars=2000)


class AskRequest(BaseModel):
    text: str
    system_prompt: str | None = None


def demo_llm(messages: list[dict[str, str]]) -> str:
    return f"OK: {messages[-1]['content']}"


@app.post("/ask", response_model=GuardResult)
def ask(req: AskRequest) -> GuardResult:
    # Kaikki validointi, salaisuusestot ja virheet kulkevat yhden portin läpi.
    return guarded_call(demo_llm, req.text, system_prompt=req.system_prompt, config=CONFIG)
