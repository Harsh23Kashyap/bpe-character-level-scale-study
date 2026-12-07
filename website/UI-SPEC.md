# UI spec: merge lists and character-level prompts

Written before any site code, 2026-12-02.

## Audience and job
Readers who know language models but not this paper: a professor skimming between meetings, an NLP student, a reviewer checking our numbers. The page has one job: show what the paper set out to do and found, what we re-measured, what our one extra question returned, and let the reader open any of the 30 evaluation prompts, see its saved numbers at both model sizes, compare character level with the left to right control, and export that record.

## Direction (from the research object)
- Product: an independent re-measurement of one table from a BPE tokenization paper, plus one sealed question about model size.
- Character: exact, typeset, unhurried.
- World: a composing room. A BPE merge is what a ligature sort is in metal type: two characters cast as one piece. Standard BPE sets a prompt with many merged sorts; character level sets every byte as its own sort. Neutrals come from proof paper and press ink; the accent is the editor's blue pencil used on galley proofs.
- Moments: (1) the type-sort rows for the chosen prompt, one sort per token for each encoder; (2) the one measured chart, a paired dot plot of each prompt's character-level gap at both sizes.
- Signature: type-sort rows. They appear once, inside the prompt explorer, and nowhere else.

## Type pairing
- Headings: Marion (macOS), fallback Cochin, Georgia, serif. Weight 400, size carries the hierarchy.
- Text and controls: Seravek, fallback Gill Sans, system-ui, sans-serif. Weights 400 and 500.
- Figures, identifiers and the sort captions: PT Mono, fallback Menlo, monospace, with tabular figures.
- Scale (rem, 1.25 ratio from 1rem): 0.8125, 0.875, 1, 1.25, 1.5625, 1.953, 2.441. Body line height 1.55, headings 1.15.

## Palette with contrast
Measured with `python3 -m prt contrast website/palette.json` (WCAG ratio; text needs 4.5, large text and UI 3.0).

Light
- paper #f3f3f0 (page), galley #fbfbf9 (raised surface)
- ink #22211f (primary text), ink-2 #4a4844 (secondary), ink-3 #5f5c57 (muted)
- rule #8a877f (control borders and chart marks that carry meaning; decorative hairlines are ink at 12% opacity)
- blue pencil #224477 (accent: primary action, selected prompt, focus ring), text on it #ffffff

Dark
- paper #191a1c, galley #222326
- ink #ecebe7, ink-2 #c4c2bc, ink-3 #a8a59f
- rule #8c8982
- blue pencil #a9bde6, text on it #191a1c

## Spacing
4px grid: 4, 8, 12, 16, 24, 32, 48, 64. Space inside a group is smaller than space between groups: 8 to 12 inside a card, 24 between cards, 48 to 64 between sections. Page edges 24 (phone) to 32.

## Layout archetype
Galley proof split. First screen: on the left, the question, what the paper showed, what this study asked and one action (open the prompt explorer); on the right, one saved example set as a proof slip (prompt id, category, bytes, token counts per encoder). Below, in order: the paper; reproduction of Table 3 on our development prompts; the extension (0.5B to 1.5B) with its control and mechanism check; the prompt explorer (the one application view, holding the one measured chart); then disclosures for methods and limits, evidence, and sources and licenses. Every claim sits under a heading that names its own setting (paper at 7B, ours at 0.5B, ours at 0.5B and 1.5B).

## Signature visualisation
Type-sort rows: for the chosen prompt, one small sort per token, wrapped in a fixed galley width, one row block per encoder (standard, left to right, character level). Counts come from the validated per-prompt files. The drawing shows counts only, so every sort has the same width; it does not claim where any token boundary falls.

## Measured chart
Paired dot plot: one row per evaluation prompt (30), x is the gap g in nats per token (log per-token perplexity of the compared encoder minus standard), an open dot at 0.5B and a filled dot at 1.5B joined by a line. Rows sorted by delta. The chosen prompt is drawn in blue pencil, the rest in rule grey. The compare control switches the encoder between character level and left to right, so the control's near-zero change is visible on the same axes. Muted grid, mono labels, a text summary below for screen readers.

## Control states
- Select (prompt): idle with rule border, hover darkens the border, focus shows a 3px blue-pencil ring, disabled not used.
- Radio pair (compare encoder): selected state is a galley surface step plus a blue-pencil left rule; focus ring as above.
- Buttons: primary (export) filled blue pencil; secondary (play, pause, previous, next) outlined in rule. Pressed is a 1px downward shift, no scale.
- Loading: status line with aria-busy. Error: plain sentence and a Retry button. Empty states do not occur (30 fixed prompts).

## Motion
One user-started playback that steps through the 30 prompts in chart order, about 1.2 s per step, stops at the last prompt, pauses on a hidden tab, and is replaced by a static note under reduced motion (the Play button is hidden). Hover and focus use color and border transitions of 120 ms ease-out. No entrance animation, no looping motion.

## Copy tone
Plain declarative sentences, numbers with denominators, sentence case, no exclamation marks, no trailing periods on labels and buttons. The differing perplexity result sits in the study sections, framed as a difference in setup (model size, prompt set, perplexity definition), never as a headline. Because LOCAL_STATUS.json marks the finding as sensitive, the first screen carries the question, what the paper showed, what this study asked, one saved example and one action; the extension result and its control sit in the Extension section (plan 5.8), not on the first screen.

## References used and the decision each informed
1. unslop by Damir Sokolovsky (CC BY 4.0, commit 620163e), SKILL.md and references/signs.md: quiet chrome with one accent, richness only in the two moments, sentence-case labels, no glows or gradients, one main chart with muted grid and mono labels.
2. The /ui skill's design-lead method and type scale: a token plan written and critiqued before code, a characterful heading face used at 400 rather than a bold default, the 1.25 scale and the 4px spacing steps.
3. Table 3 and Algorithm 1 of arXiv 2508.06621v1: which encoders the explorer compares (standard, left to right, character level) and which numbers the paper half quotes.
4. The package site standard and the QA runner: skip link first, disclosures, Retry on failed loading, storage-safe preferences, finite playback, an export with provenance and a bundled checker.

Critique of the plan against defaults: the first draft used a cream page and a terracotta accent, which is a common default look, so the page moved to a cooler proof grey and the blue pencil. A centered stacked hero was replaced by the split with the proof slip. The /ui skill's floating toolbar and in-page editor are left out: this is a static research site under the package standard, and both would sit ahead of the skip link in the tab order.

## Change after the final verification (2026-12-02)
The saved-numbers table in the explorer uses the model sizes (0.5B, 1.5B) as sub-headers under Perplexity per token and Bits per byte, and its caption names both models, so its 6 columns fit beside the controls from 993px wide up. The explorer stacks at 992px and below. Each scroll region (the table, the type sorts, the chart) has a note above it, such as "Scroll sideways for the full table", shown only while the region is wider than its space.
