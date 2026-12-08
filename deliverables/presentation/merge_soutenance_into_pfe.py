#!/usr/bin/env python3
"""Append soutenance slides into Presentation_PFE_Energie.pptx (images preserved)."""

from __future__ import annotations

import io
import shutil
from copy import deepcopy
from pathlib import Path

from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE
from pptx.util import Emu

DIR = Path(__file__).resolve().parent
TARGET = DIR / "Presentation_PFE_Energie.pptx"
SOURCE = DIR / "soutenance_smart_campus.pptx"
BACKUP = DIR / "Presentation_PFE_Energie_backup.pptx"


def _blank_layout(prs: Presentation):
    for idx in (6, 5, 0):
        if idx < len(prs.slide_layouts):
            return prs.slide_layouts[idx]
    return prs.slide_layouts[0]


def copy_shape(shape, dest_slide) -> None:
    if shape.shape_type == MSO_SHAPE_TYPE.PICTURE:
        img = shape.image
        dest_slide.shapes.add_picture(
            io.BytesIO(img.blob),
            shape.left,
            shape.top,
            width=shape.width,
            height=shape.height,
        )
        return
    if shape.shape_type == MSO_SHAPE_TYPE.TABLE:
        # fallback: copy XML for tables
        newel = deepcopy(shape.element)
        dest_slide.shapes._spTree.insert_element_before(newel, "p:extLst")
        return
    if shape.has_text_frame:
        tb = dest_slide.shapes.add_textbox(shape.left, shape.top, shape.width, shape.height)
        tf = tb.text_frame
        tf.clear()
        for i, para in enumerate(shape.text_frame.paragraphs):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            p.text = para.text
            if para.font.size:
                p.font.size = para.font.size
            p.font.bold = para.font.bold
        return
    newel = deepcopy(shape.element)
    dest_slide.shapes._spTree.insert_element_before(newel, "p:extLst")


def copy_slide(source_slide, dest_prs: Presentation) -> None:
    layout = _blank_layout(dest_prs)
    dest_slide = dest_prs.slides.add_slide(layout)
    for shape in source_slide.shapes:
        try:
            copy_shape(shape, dest_slide)
        except Exception:
            newel = deepcopy(shape.element)
            dest_slide.shapes._spTree.insert_element_before(newel, "p:extLst")


def add_divider(prs: Presentation) -> None:
    layout = _blank_layout(prs)
    slide = prs.slides.add_slide(layout)
    box = slide.shapes.add_textbox(Emu(914400), Emu(2743200), Emu(10058400), Emu(1280160))
    tf = box.text_frame
    tf.text = "Soutenance Smart Campus — Résultats & démonstrations"
    p = tf.paragraphs[0]
    p.font.size = Emu(457200)
    p.font.bold = True


def main() -> None:
    if not SOURCE.exists():
        raise FileNotFoundError(SOURCE)
    if not BACKUP.exists() and TARGET.exists():
        shutil.copy2(TARGET, BACKUP)
    if BACKUP.exists():
        shutil.copy2(BACKUP, TARGET)

    dest = Presentation(str(TARGET))
    src = Presentation(str(SOURCE))
    n_before = len(dest.slides)

    add_divider(dest)
    for slide in src.slides:
        copy_slide(slide, dest)

    dest.save(str(TARGET))
    print(f"Backup: {BACKUP}")
    print(f"Merged {len(src.slides)} slides from {SOURCE.name}")
    print(f"{TARGET.name}: {n_before} -> {len(dest.slides)} slides")


if __name__ == "__main__":
    main()
