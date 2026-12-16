# Week 10 Submission: Yousef Albayedoğlu

**Project repository:** https://github.com/Yousef-Albayed/week10-ai-gateway

This public repository contains my LiteLLM gateway that routes the easy sentiment task to a local Ollama model (llama3.1:8b) and the hard bug-explanation task to Gemini 3.1 Flash-Lite, with a one-shot, loop-guarded fallback to Gemini 3.5 Flash-Lite that handled a real timeout during measurement. I measured 10 phone/electronics reviews and 10 buggy Python snippets plus a baseline on the hard model; routing saves about 1.4% at a 50/50 traffic mix and 11.6% when 90% of traffic is easy, because my hard model is already cheap. `writeup.md` and `results/` hold the config, measurements, my routing policy and what I learned; the API key is read from an environment variable and is not committed.
