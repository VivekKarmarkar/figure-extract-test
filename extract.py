import fitz, re, os, json

PAPERS = {
    1: "Autonomous_Robotic_Tissue_Palpation_and_Abnormalities_Characterisation_via_Ergodic_Exploration.pdf",
    2: "Chen-tactile tomography-1.pdf",
}
OUT = "extracted_figures"
os.makedirs(OUT, exist_ok=True)
CAP_RE = re.compile(r"^(?:Fig\.?|Figure)\s*(\d+)", re.IGNORECASE)
PAD = 4  # points of padding around final bbox

def collect_captions(doc):
    """Return dict: fig_num -> list of (pno, bbox) for blocks starting with 'Fig N'."""
    caps = {}
    for pno, page in enumerate(doc):
        for b in page.get_text("blocks"):
            txt = b[4].lstrip()
            m = CAP_RE.match(txt)
            if m:
                n = int(m.group(1))
                rect = fitz.Rect(b[0], b[1], b[2], b[3])
                caps.setdefault(n, []).append((pno, rect))
    return caps

def figure_content_bbox(page, caption_rect, other_caption_rects_on_page):
    """Union bboxes of images + drawings that lie above the caption and below any
    caption that sits higher on the same page. Returns None if nothing found."""
    y_caption_top = caption_rect.y0
    # upper bound: bottom of the nearest caption above this one, else page top
    higher = [r for r in other_caption_rects_on_page if r.y1 <= y_caption_top]
    y_upper = max((r.y1 for r in higher), default=0)

    candidates = []
    # raster images
    for info in page.get_image_info(xrefs=False):
        r = fitz.Rect(info["bbox"])
        if r.y1 <= y_caption_top + 1 and r.y0 >= y_upper - 1:
            candidates.append(r)
    # vector drawings
    for d in page.get_drawings():
        r = fitz.Rect(d["rect"])
        if r.width < 2 or r.height < 2:
            continue
        if r.y1 <= y_caption_top + 1 and r.y0 >= y_upper - 1:
            candidates.append(r)

    if not candidates:
        return None
    bbox = candidates[0]
    for r in candidates[1:]:
        bbox |= r
    return bbox

report = {}
for pid, path in PAPERS.items():
    doc = fitz.open(path)
    caps = collect_captions(doc)
    ground_truth = set(caps.keys())
    # for each page, precompute all caption rects on that page
    per_page_caps = {}
    for n, occs in caps.items():
        for pno, r in occs:
            per_page_caps.setdefault(pno, []).append(r)

    extracted = {}
    for n in sorted(ground_truth):
        pno, cap_rect = caps[n][0]  # first occurrence
        page = doc[pno]
        others = [r for r in per_page_caps[pno] if r != cap_rect]
        fig_bbox = figure_content_bbox(page, cap_rect, others)

        if fig_bbox is None:
            # fallback: from upper bound on page to caption bottom
            y_upper = max(
                (r.y1 for r in others if r.y1 <= cap_rect.y0), default=0
            )
            final = fitz.Rect(0, y_upper, page.rect.width, cap_rect.y1)
        else:
            final = fig_bbox | cap_rect  # union: figure content + caption
            final.x0 = max(0, final.x0 - PAD)
            final.y0 = max(0, final.y0 - PAD)
            final.x1 = min(page.rect.width, final.x1 + PAD)
            final.y1 = min(page.rect.height, final.y1 + PAD)

        pix = page.get_pixmap(dpi=200, clip=final)
        fname = f"{OUT}/paper{pid}_fig{n}.png"
        pix.save(fname)
        extracted[n] = fname

    report[pid] = {
        "ground_truth": sorted(ground_truth),
        "extracted": sorted(extracted.keys()),
        "missing": sorted(ground_truth - set(extracted.keys())),
    }
    doc.close()

print(json.dumps(report, indent=2))
