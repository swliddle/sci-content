# JST ↔ KJV Diff View — Design Context

Reference for implementing the New Translation diff view in the app (web / iOS / Android
WebView). Everything below was worked out against real rows of *JST New Translation.xlsx*
and is embodied in the interactive mockup; keep this file in sync if the design moves.

- Live mockup: https://claude.ai/code/artifact/9846d1e1-d62b-49ce-acbe-6e83cad0e943
- Local copy: `scratch/diffview-mockup.html` (self-contained, open in any browser)
- Diff engine used to build it: `scratch/diff_engine.py` (Python; reads the sheet, emits JSON)
- Page/CSS/JS generator: `scratch/diff_mockup_build.py`

## 1. Source data

Tabs `OT Text (2)` and `NT Text (2)` in *JST New Translation.xlsx*. Columns:

| Col | Content |
|---|---|
| B/C/D | Book, chapter, verse (JST numbering on JST-origin rows) |
| E | JST text with markup (see below) |
| F | KJV text from sci2026 with markup: `<i class="cw">` supplied words, `<span class="small-caps">`, `<span class="uppercase">`, Psalm 119 `<span class="strophe">` headings; verse number + space prefixed |
| G | Pearl of Great Price parallel (Moses 1 – Genesis 8 only), plain text with verse numbers |
| K | `Origin` = `JST` (from the manuscripts, ~999 OT rows / ~1,020 incl. deleted headnotes; ~1,535 NT) or `KJV` (unchanged verse copied in) |

Markup inside JST text (col E) — the diff must treat these as structure, not words:

| Tag | Meaning |
|---|---|
| `<sX:Y>` / `<sX:Ya>` / `<sX:Yb>` | "KJV chapter X verse Y starts here"; `a`/`b` = only part of that verse |
| `<mX:Y>` | Moses chapter:verse starts here (PGP parallel) |
| `<gX:Y>` | Genesis chapter:verse (rare, PGP zone) |
| `<ot1:N>` `<ot2:N>` `</ot2:Na>` | manuscript page markers (OT1/OT2; `a` = pinned insert page); NT uses `<nt1:N>` `<nt2:N-I/II>` |
| `<span class="ins">…</span>` | **editorial** insertion by SL (correction to the manuscript reading) |
| `<span class="del">…</span>` | **editorial** deletion by SL |
| small-caps / uppercase spans | render as such; treat as part of the word |

Note: `cw` (supplied-word italics) exists only in KJV (col F), never in JST (col E).

## 2. Data shapes the view must handle (OT counts)

| Shape | Count | Example |
|---|---|---|
| 1 JST verse ↔ 1 KJV verse | 668 | Gen 19:12 ↔ KJV 19:26 |
| 1 JST verse ↔ 2–6 KJV verses (fan-in) | 179 | JST Gen 3:4 ↔ KJV 3:1–5 |
| JST verse with no KJV source | 152 | Gen 50:26 |
| KJV verse split across two JST verses (`a`/`b`) | 23 | KJV 4:5a / 4:5b |
| JST verse pulling from another KJV chapter | 58 | JST 5:3 ← KJV 4:1 |
| KJV verse order reversed inside a JST verse | 2 | Ps 53:4 then 53:3a |
| Cross-verse swaps (chapter mode) | few | Ps 49:8/9, 121:3/4 |
| Editorial `ins`/`del` present | 93 rows | `<span class="del">once</span><span class="ins">cause</span>` |

## 3. Diff model (platform-neutral)

1. **Scope**: for a JST verse, the KJV verse set = every `<sX:Y>` tag in that verse
   (`a`/`b` mark *split* verses). A `KJV`-origin row (unchanged verse, no tags) sources its
   own `C:D`. **Chapter mode includes every row of the chapter, both origins** — the reader
   must see the whole chapter, with unchanged verses reading plain. KJV set = union across it. **KJV is always
   listed in canonical order**, never JST order; non-adjacent verses get a gap marker,
   a chapter change gets a chapter-break label.
2. **Tokenise** both texts: tags ride along as zero-width tokens; words compare
   case-insensitively with curly/straight apostrophes normalised; punctuation is its own token.
3. **Align the whole JST verse** against the concatenated canonical KJV verses with an LCS
   diff (Python `difflib.SequenceMatcher`, `autojunk=False`). Do **not** diff block-by-block
   along the s-tags — that mislabels unchanged text sitting inside an `<m…>` block as
   inserted+deleted (Gen 3:4 was the failing case). s-tags are used only for scope and tie
   anchoring.
4. **Kinds** per token: `same` · `ins` (JST-only) · `del` (KJV-only) · `fwd` / `bwd`
   (moved later / earlier) · `pins` / `pdel` (punctuation-only change, hidden by default) ·
   `ctx` (KJV text belonging to a *different* JST verse in a split verse — dimmed, never pink).
5. **Move pairing**: after the LCS, pair an `ins` run with a `del` run when their longest
   common word sequence is ≥3 words and (≥4 words or ≥60 % of the shorter run). Direction:
   `fwd` if the JST position is later than the KJV run's aligned neighbourhood, else `bwd`.
   Moved text is shown in **both** columns in the move colour, never as del+ins.
6. **Chapter-level moves** (e.g. Psalm 49:8/9): compute the LIS over the order in which JST
   verses first use KJV verses; verses outside the LIS are moved, tie coloured accordingly.
7. **Split verses**: unmatched KJV tokens *outside* the matched span → `ctx`; inside → `del`.
8. Output per JST verse: ordered segments `{text, kind, src:"ch:v", pair}` for the JST side
   (plus zero-width `omit` segments `{k:'omit', text, n, src}`), per-KJV-verse segments with
   `insmark` segments for the KJV side, and a **merged** stream (see §5) with KJV-only
   tokens interleaved at their alignment point plus `kref` markers.

## 4. Two-column layout ("Side by side")

- **JST left, KJV right**, prose columns (verse numbers as small chips), SVG tie layer in a
  78 px gutter. One cubic-bezier tie per contiguous JST run sharing a source verse. Endpoints:
  a verse with a **single** source verse ties **centre to centre** (so an unchanged,
  equal-height pair is a horizontal rule, and an edited pair slopes only by the height
  difference); a **fan-in** verse ties from the first line of each JST block (where that KJV
  verse begins in the JST) to the first line of the KJV verse. Never mix first-line on one
  side with centre on the other.
- Tie colour = relationship: faint (unchanged), dark (edited), gold (`fwd`), violet (`bwd`).
  Because KJV stays sequential, **a moved fragment is the only thing that produces a
  crossing tie** — that crossing is the visual signature of a move.
- **Vertical alignment (ladder)**: anchor each JST verse to the top of the *first* KJV verse
  it uses; anchors restricted to a monotone (LIS) set so reorders don't fight canonical
  order; then walk anchors and pad **only the KJV side** downward to meet the JST verse.
  **Never insert space on the JST side** — JST reads as continuous text; where KJV has run
  ahead the ties simply tilt until the next anchor resyncs. Runs after layout, on resize,
  and after any toggle (measure `.kv` top inside a padded `.ku` wrapper; avoid margin
  collapse and any transition on the padded element).
- Gap markers (`4:6–4:20 not used`) and chapter-break labels ride inside the KJV verse's
  wrapper so padding never separates them from their verse.
- < 720 px: columns stack JST-over-KJV, ties hidden, tap scrolls to partner.
- Interaction: hover/tap lights partner + tie (rest 35 %); click pins; `[` `]` step through
  changes; "Manuscript reading" hides editorial `ins` and un-strikes `del`;
  "Punctuation changes" reveals `pins`/`pdel`. (A "Collapse unchanged" toggle was tried and
  removed: it folded long identical *runs*, which the dense JST edits almost never produce.
  If collapsing is wanted later, the right unit is the whole unchanged **verse** — e.g. 13 of
  20 in Psalm 49 — not a run inside one.)
- No-source verses: JST verse alone, no tie, no label — the absence of a tie says it. Split
  verses carry no chip marker either; the `ctx` dimming on the other half shows what happened.
- **Two-level emphasis (VS Code analogue)**: a verse containing any change gets a faint wash
  (ink @ 3.5 %); word-level marks sit on top. Unchanged verses stay pure paper, so chapter
  mode scans by eye. No change-count badge (tried, rejected).
- **Verse chips show the verse number only** when the verse is in the chapter being viewed;
  `ch:v` only for a verse from another chapter (JST Gen 6 ← KJV `4:25`, `5:1`…). Same rule for
  the `KJV n` chips in the merged view.
- **Omission / insertion markers**: a 4 px vertical bar, always 4 px regardless of length, the
  **same height and the same tint as the word highlights** (`--del-t` pink in the JST column
  for dropped KJV text, `--ins-t` green in the KJV column for JS's additions) — never a darker
  ink. Hover/tap shows the missing text in a popover (struck, in pink, for omissions). Markers are only emitted for *pure* deletions /
  insertions; substitutions (an LCS `replace` with words on both sides) show as paired marks
  instead. A deleted stretch that abuts moved text follows that text to its new JST
  position (Jer 26:6 "them, but" rides with the moved "ye have not hearkened"), unless its
  other side is plain matched text (Ps 53:4 "Have" stays at the verse head).
- **Substitution pairing**: `replace` opcodes carry a shared `pair` id on both sides; hovering
  either lights the other with a 1.5 px outline, so "subtil → subtle" reads as one edit.
- **Trim highlights**: leading/trailing whitespace in a segment is rendered *outside* the
  mark/del element; segment data still includes it so text round-trips.

## 5. One-column layout ("Merged")

- JST is the spine; KJV differences threaded in at the alignment point.
- `del` → pink shading **and strikethrough** in pink ink; `ins` → green shading; moved text
  appears twice: a **struck ghost** in the move colour (`⤳` prefix) at the original KJV
  position and the tinted live text where JS put it.
- `KJV 3:1`-style chips mark where each source verse begins in the flow (chip follows any
  ghost/deleted text belonging to that point).
- Removed punctuation is `display:none` unless the punctuation toggle is on (else `woman,:`).
- `ctx` (other JST verse's half) is omitted entirely.
- Best on phones; side-by-side on tablets/desktop. Same segment data drives both.

## 6. Visual tokens

| Token | Light | Dark |
|---|---|---|
| paper / ink | `#F6F5F1` / `#1D1B17` | `#17171A` / `#E6E2D8` |
| ins (green) | ink `#2E7D4A`, tint `#D9F0DF` | `#8FD1A6` / `#1F3A2A` |
| del (pink) | ink `#B0325A`, tint `#F9DCE6` | `#F0A0BC` / `#4A2433` |
| fwd (moved later, gold) | `#8F6100` / `#F4E7C6` | `#E0B75A` / `#3A3018` |
| bwd (moved earlier, violet) | `#65479A` / `#E6DFF3` | `#B79CE6` / `#2C2440` |
| editorial mark | `#5A6B4A` (dotted underline for `ins`, hairline strike for `del`) | `#9DB38A` |
| tie unchanged / edited | ink @ 12 % / 42 % | ink @ 14 % / 45 % |

- **Shading only, no underline** on diff highlights (per SL). Strikethrough is reserved for
  merged-view deletions/ghosts and for editorial `del`.
- Editorial `ins`/`del` must never look like diff results — quieter, no background.
- Small caps and uppercase render as such in both columns; `cw` keeps its italic and carries
  no diff colour of its own.
- Type: scripture in a serif with real small caps (intended **EB Garamond**, bundled; the
  mockup falls back to Palatino), ~17–18 px, ~62 ch measure; chrome in the system sans,
  letter-spaced uppercase for chips/labels. Both themes from the same tokens.

## 7. Decisions already taken (don't re-open)

- Name: **New Translation Diff** (not "Inspired Revision").
- KJV column strictly sequential with gaps; JST column never padded.
- Green = added, pink = dropped, background shading only.
- Punctuation-only differences hidden by default.
- Whole-verse alignment, s-tags for scope/anchors only.
- SL keeps British spellings ("Saviour", "favour") and most manuscript you/ye/thou mixes;
  don't "fix" them in the diff.

## 8. Test passages (all real; in the mockup)

Verse mode: Gen 3:4 (fan-in + edits), Ps 53:4 (reorder → crossing tie / ghost), Jer 26:6
(borrowed tail), Gen 5:6 (split KJV 4:5a), Gen 50:26 (no source), Moses 1:7 (editorial
ins/del), Gen 19:12 (simple edit).
Chapter mode: JST Genesis 6 (KJV 4:25–5:22, chapter break, long JST verses), Psalm 49
(8/9 swap), Isaiah 29 (real gaps at 29:1, 29:7).
