# 14 — What Qwen4-35B-A3B built: a Tetris-style game and a status board

*Two one-shot build tests run by hand in a normal agent chat against the local
`qwen4-pool` config from [13](13-qwen4-35b-a3b.md) (128k context, no output cap, thinking
left on). Both artifacts are published unedited except for scrubbing: the status board's
seed IPs were replaced with documentation addresses (`192.0.2.x`, RFC 5737) and its search
placeholder was changed to match. **[measured]** below means I ran it in a real browser
myself, separately from the model's own claims.*

| | Block-drop game | Homelab Status Board |
|---|---|---|
| Prompt | "complete, playable falling-block puzzle game... single self-contained index.html", 7 pieces, rotation, line clear, scoring, levels, next preview, pause/restart, game over, keyboard + touch | "single-file responsive Homelab Status Board": search, status filter, live count, sortable table of 8 services, add form that rejects duplicates, localStorage that survives bad data, labelled inputs, works at 375 and 1200 px |
| Result | 836 lines / 24 KB | 393 lines / 13 KB |
| Agent work | 6 tool calls: wrote the file, then tested it in a browser | 29 tool calls (14 browser, 11 shell), one file rewrite and one patch |
| Output tokens | ~11k | ~34k |
| Libraries / network | none | none |
| Files | [block-drop.html](../assets/qwen4-builds/block-drop.html) | [homelab-status-board.html](../assets/qwen4-builds/homelab-status-board.html) |

Open either file straight from disk; there is nothing to build or serve.

## The block-drop game

Every item in the prompt is present and works. My own checks, driving the game's
functions in a real browser:

| Check | Result |
|---|---|
| 7 pieces, 4 rotation states each, 4 cells each, 7 distinct colors | pass |
| Each rotation table equals a true 90° clockwise turn of the previous | pass |
| Line-clear scoring for 1/2/3/4 lines (100/300/500/800 × level, plus drop bonus) | exact match to the formula |
| Level up every 10 lines; speed floors at 80 ms per row from level 14 | pass |
| Game-over overlay on a blocked spawn; restart resets score, lines, level, board | pass |
| Wall kicks at both walls; piece cannot leave the field | pass |
| Gravity: 800 ms per row at level 1 (measured 3 rows in 2.6 s) | pass |
| Pause stops gravity, and keys are ignored while paused | pass |
| Touch buttons hold-to-repeat | pass |
| Render loop runs at the display rate (59 frames/s) | pass |

**What I found, in order of how much it matters:**

1. **Holding Space hard-drops every piece.** There is no check for key auto-repeat
   (`e.repeat`), so one held key drops piece after piece. Easy to trigger in play.
2. **Pure random pieces, not a 7-bag.** Over 20,000 draws one piece type once went 79
   pieces without appearing, and the same piece came up six times in a row. Legal, but
   it feels unfair; the usual fix is a shuffled bag.
3. **Pause then resume inside one frame doubles the loop** (120 frames/s instead of 59).
   Gravity stays correct because it uses elapsed time, so this wastes CPU rather than
   changing the game. Needs a held `P` key to hit.
4. **Lightweight wall kicks, not SRS.** The model said so itself. Fine for a casual game.

No crashes, no console errors, and no way to get a piece stuck outside the field.

## The status board

Every requirement in the prompt is met. **[measured]**:

| Check | Result |
|---|---|
| Search by name or host; filter by status; both together; live "Showing N of M" | pass |
| Sort asc/desc on all four columns (headers are real `<button>`s) | pass for name, status, CPU |
| Add form rejects empty names and duplicates, case- and whitespace-insensitive | pass |
| CPU input clamped to 0 to 100 (250 → 100, -40 → 0, blank → 0, 12.6 → 13) | pass |
| Script injection through the name and host fields | rendered as text, nothing executed |
| 300-character name | stored capped at 80 |
| `localStorage` unavailable or full | row still added, message says it was not saved |
| Every input and select has a label | pass |
| Page width at 375 px and 1200 px | no page-level horizontal scroll; the table scrolls inside its own wrapper on phones and the form stacks |

Bad stored data, seven payloads:

| Stored value | What the page shows |
|---|---|
| Invalid JSON, `null`, a plain object | the 8 seed services |
| A mixed array (some valid entries, some junk) | the valid entries, cleaned up |
| A CPU value of 99999 | shown as 100% |
| `[]` or an array of non-objects | **an empty board**, not the seeds |

**What I found:**

1. **The host column sorts as text.** Ascending order puts `192.0.2.100` before
   `192.0.2.20` before `192.0.2.9`, and blank hosts first. A status board for IP-addressed
   machines wants numeric order.
2. **Empty-but-valid storage hides the seed data.** An empty array is accepted as "the
   user deleted everything", which is defensible, but there is no delete button in the UI,
   so the board can only get there through bad data.
3. **A quirk in the storage key.** The key contains a literal `…` character. It works,
   and I did not edit it. It looks like an ellipsis from a truncated display leaking into
   the code. Unconfirmed.

## What this says about the model

- **Both builds ran first time**, and the model tested its own work in a browser before
  answering. Its claims matched mine on every point except the three issues above.
- **The misses are subtle, not structural.** Auto-repeat on a held key, the choice of
  random generator, and text-versus-numeric sorting are details a human reviewer catches.
  None breaks the spec as written, because the prompts did not ask for them.
- **The prompts decided the quality.** Where the prompt named a behavior (reject
  duplicates, survive bad storage, work at 375 px) the model got it right and handled
  edge cases beyond it. Where it didn't (key repeat, fair randomness, IP ordering), the
  model took the shortest path.
- **Cost:** 7.5 minutes of wall clock for the game and 20.6 for the board (from the chat
  timestamps), most of the board's time and 34k tokens going to its own testing.

## Limits

One run per prompt, thinking on, no retries, and one human reviewer. Two builds are an
anecdote, not a benchmark; compare against other models only if you give them these exact
prompts. Frame rates and timing came from one headless browser.
