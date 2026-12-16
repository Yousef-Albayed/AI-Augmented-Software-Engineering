"""AI-Native Teams: gateway + routing for Week 10.

All model calls go through call_model()/call_with_stats(), the single choke point.
Models and keys come from env vars (never committed).
"""
import os
import time

import litellm

# Models (override with env vars, no code changes needed).
EASY_MODEL = os.getenv("EASY_MODEL", "ollama/llama3.1:8b")   # cheap/fast, local = $0
HARD_MODEL = os.getenv("HARD_MODEL", "gpt-4o")               # stronger
FALLBACK_MODEL = os.getenv("FALLBACK_MODEL", "gpt-4o-mini")  # used if the primary errors/times out
TIMEOUT_S = float(os.getenv("TIMEOUT_S", "60"))

# Routing rule: task name -> model.
ROUTES = {"easy": EASY_MODEL, "hard": HARD_MODEL}


def call_with_stats(model: str, prompt: str) -> dict:
    """Call `model`; on error/timeout try FALLBACK_MODEL once.

    Loop guard: the candidate list is [model, FALLBACK_MODEL] with duplicates removed,
    so there is at most one fallback hop and a model is never retried against itself.
    """
    candidates = [model] if model == FALLBACK_MODEL else [model, FALLBACK_MODEL]
    errors = []
    started = time.time()
    for m in candidates:
        try:
            resp = litellm.completion(
                model=m,
                messages=[{"role": "user", "content": prompt}],
                timeout=TIMEOUT_S,
                num_retries=0,  # keep latency honest; the fallback is the recovery path
            )
            try:
                cost = litellm.completion_cost(completion_response=resp)
            except Exception:  # noqa: BLE001  (local/unpriced models -> $0)
                cost = 0.0
            return {
                "text": resp["choices"][0]["message"]["content"].strip(),
                "model_requested": model,
                "model_used": m,
                "fell_back": m != model,
                "latency_s": time.time() - started,  # includes any failed first attempt
                "cost_usd": cost or 0.0,
                "errors": errors,
            }
        except Exception as exc:  # noqa: BLE001
            errors.append(f"{m}: {type(exc).__name__}")
            print(f"[gateway] {m} failed ({type(exc).__name__})")
    raise RuntimeError(f"All models failed: {errors}")


def call_model(model: str, prompt: str) -> str:
    """Single choke point for all model calls: route, log, and fall back here."""
    return call_with_stats(model, prompt)["text"]


def route(task: str, prompt: str) -> str:
    """Easy task -> EASY_MODEL, hard task -> HARD_MODEL."""
    if task not in ROUTES:
        raise ValueError(f"unknown task: {task!r}")
    model = ROUTES[task]
    started = time.time()
    out = call_model(model, prompt)
    print(f"[{task}] model={model} latency={time.time() - started:.2f}s")
    return out


# --- The two tasks -----------------------------------------------------------------
def classify_sentiment(review: str) -> str:  # EASY
    return route("easy", f"Reply with one word (positive/negative/neutral): {review}")


def explain_bug(code: str) -> str:  # HARD
    return route("hard", f"Explain the bug in this code and suggest a fix:\n{code}")


if __name__ == "__main__":
    print(classify_sentiment("This product totally changed my morning routine!"))
    print(explain_bug("def avg(xs): return sum(xs) / len(xs)  # crashes on []"))
