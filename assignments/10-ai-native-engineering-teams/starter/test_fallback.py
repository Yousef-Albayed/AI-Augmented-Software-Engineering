"""Prove fallback and the loop guard work. Needs a working FALLBACK_MODEL key."""
import gateway_app as g

BAD = "openai/this-model-does-not-exist"

# 1. Primary fails -> falls back once.
r = g.call_with_stats(BAD, "Reply with one word: hello")
assert r["fell_back"] and r["model_used"] == g.FALLBACK_MODEL, r
print("fallback OK ->", r["model_used"])

# 2. Timeout -> falls back.
g.TIMEOUT_S = 0.001
try:
    g.call_with_stats(g.HARD_MODEL, "hi")
except RuntimeError:
    print("timeout on all attempts raised RuntimeError (no infinite loop)")
g.TIMEOUT_S = 60

# 3. Loop guard: if the fallback is also bad, we stop after one hop.
g.FALLBACK_MODEL = BAD + "-2"
try:
    g.call_with_stats(BAD, "hi")
    raise AssertionError("should have raised")
except RuntimeError as e:
    print("loop guard OK:", e)
