# 09 — Mistakes (and the rule each one produced)

A cleaned-up log from the real build. Each repeated at least once.

| # | What happened | Rule |
|---|---|---|
| 1 | Evaluated a Dell T7500 as the "chassis answer" three times. It takes registered ECC RAM; the RAM I planned to reuse was unbuffered non-ECC. | **"DDR3" is not a spec.** When reusing parts, check the *specific* part type (UDIMM/RDIMM, ECC/non-ECC, PSU connector) against each candidate. |
| 2 | Quoted an eBay multi-variant "from $139.99" listing as a complete box; twice. It was the CPU-less/RAM-less floor config. | **Never price from a search page.** Open each listing; check the variant dropdown and Item Specifics. |
| 3 | Revised a decision rubric with patches; it ended up recommending a machine and disqualifying it in the same document. | After changing a constraint, **rewrite the whole doc**, don't patch. |
| 4 | Planned to power a Dell T3610 from a stock ATX supply. Its 24-pin isn't ATX-wired. | A "VERIFY" note is an **open item** until a source is cited. It can't be promoted to "resolved" by a later summary. |
| 5 | A contradiction sat in a session note for eight days while the main hunt page said otherwise. | Promote findings from scratch notes onto the canonical page in the same pass. |
| 6 | Wrote a day-one procedure for a different machine, which told me to connect a monitor to a card that a later step removed. | One procedure per platform. Mark superseded docs loudly. |
| 7 | Described the Z420's fan header as 6-pin. It's 4-pin PWM. | Check connector counts against the board manual. |
| 8 | Assumed non-ECC DIMMs would boot. They didn't. | Read the vendor's memory table first. |
| 9 | Trusted a model's tokens/sec as capability. A fast model finished 0 tasks. | Benchmark **completion**, not speed. |
| 10 | Routed a "multi-file test-suite" job to the local model after a router correctly flagged it as contract-critical. 0 files, twice. | Respect the router. Route by measured capability. |
| 11 | Ran an 8B reasoning model as an agent. It answered a file-read test with a made-up hostname. | **Test tool-calling explicitly** for every model before routing a job to it. |
| 12 | Upgraded Ollama and Pascal cards silently fell back to CPU. | Pin runtime versions. After any upgrade, check `nvidia-smi` shows load on every card. |
| 13 | Used a generic VRAM calculator that was 4× off for the architecture. | Compute KV from the model's real config (layers with KV × KV heads × head dim). |

## The meta-lesson

Almost every costly mistake was a **compatibility assumption** that one more minute with a manual, a multimeter, or a listing page would have caught. This repo's checklists exist so the minute gets spent *before* you buy.
