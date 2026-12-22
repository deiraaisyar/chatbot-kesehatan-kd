# Student GGUF

Put the chat model GGUF here for local runs (`*.gguf` is git-ignored). `scripts/fetch_chat_model.ps1` downloads the interim 0.5B student and verifies its SHA-256. On the Pi the same file lives in `/opt/health/slm/models/` (see [`../../deploy/README.md`](../../deploy/README.md)). Each student notebook in [`../notebooks/`](../notebooks/) exports its own `*-q4_k_m.gguf`; download links for all five are in the [main README](../../README.md#models-and-results).
