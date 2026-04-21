# figure-extract-test

Extract every figure from a research-paper PDF — with its caption, without the surrounding prose — using PyMuPDF.

## What this does

Given a PDF, finds every block that starts with `Fig. N` or `Figure N`, then crops the figure by unioning the bboxes of raster images and vector drawings that sit above the caption on the same page. The caption block is unioned in so it's always included. Final PNGs get 40 px of white padding for visual breathing room.

Tested on two tactile-sensing papers in this repo:

| Paper | Figures found |
|---|---|
| Autonomous Robotic Tissue Palpation (Beber et al.) | 5 / 5 |
| Chen — Tactile Tomography | 16 / 16 |

Total: **21 / 21 figures extracted** with zero misses.

## Method

The problem was formally decomposed before coding — see the conversation that produced this repo. The core insight: **don't crop by "everything above the caption"** (fails on title pages, multi-column layouts, inline figures). Instead, compute the tight geometric extent of actual figure content:

1. Scan text blocks for `Fig. N` / `Figure N` → ground-truth caption set + caption bbox per figure.
2. For each caption, collect `page.get_image_info()` (raster placements) and `page.get_drawings()` (vector paths) whose bboxes lie above this caption and below the nearest caption above it on the same page.
3. Union those bboxes, union with the caption bbox, pad by 4 pt, rasterize at 200 DPI.
4. Post-pass: add 40 px of white padding on all sides via PIL `ImageOps.expand`.

Verification: `extracted == ground_truth` for both papers; every PNG opens and is non-empty; numbering in filenames matches caption numbers.

## Usage

```bash
pip install pymupdf pillow
python3 extract.py
```

Outputs land in `extracted_figures/` as `paper{1,2}_fig{N}.png`.

## Files

- `extract.py` — the extractor
- `extracted_figures/` — 21 PNGs, one per figure, with captions and padding
- `*.pdf` — source papers
