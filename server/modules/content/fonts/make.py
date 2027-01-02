"""Makes the fonts of this folder, out of which every figure gets the signs that it shows (../lettering.ts).

    python make.py InstrumentSans.ttf LIBERATION_FOLDER DEJAVU_FOLDER      # needs fonttools

Instrument Sans is the variable font from https://github.com/google/fonts (ofl/instrumentsans). What is kept is what a figure needs
and what makes them easy to cut: plain outlines without hints, one table for the letters, one for the pairs that stand closer.
"""

import sys
from pathlib import Path

from fontTools import subset
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont, newTable
from fontTools.ttLib.tables._c_m_a_p import CmapSubtable
from fontTools.ttLib.tables._k_e_r_n import KernTable_format_0
from fontTools.varLib import instancer

HERE = Path(__file__).parent
LETTERS = [*range(0x20, 0x7F), *range(0xA0, 0x180), *range(0x2B0, 0x316), *range(0x384, 0x3D7)]
LETTERS += [*range(0x400, 0x460), *range(0x1D2C, 0x1D6B), *range(0x2000, 0x20C0)]
SIGNS = [*range(0x2100, 0x2400), 0x2423, *range(0x2460, 0x2800), *range(0x2900, 0x2980), *range(0x2A00, 0x2B00)]
SIGNS += [*range(0x1D538, 0x1D56C), 0xFFFD]


def kerning(font, glyphs):
    """What GPOS, or else the older table, says about pairs of letters."""
    if "GPOS" in font:
        gpos = font["GPOS"].table
        wanted = {i for f in gpos.FeatureList.FeatureRecord if f.FeatureTag == "kern" for i in f.Feature.LookupListIndex}
        pairs = {}
        for i in sorted(wanted):
            seen = set()  # within one lookup the first subtable that knows the pair decides
            for t in gpos.LookupList.Lookup[i].SubTable:
                t = getattr(t, "ExtSubTable", t)
                if t.LookupType != 2:
                    continue
                for a in glyphs & set(t.Coverage.glyphs):
                    if t.Format == 1:
                        found = {r.SecondGlyph: r.Value1 for r in t.PairSet[t.Coverage.glyphs.index(a)].PairValueRecord}
                    else:
                        row = t.Class1Record[t.ClassDef1.classDefs.get(a, 0)].Class2Record
                        found = {b: row[t.ClassDef2.classDefs.get(b, 0)].Value1 for b in glyphs}
                    for b, v in found.items():
                        if b in glyphs and (a, b) not in seen:
                            seen.add((a, b))
                            pairs[a, b] = pairs.get((a, b), 0) + (getattr(v, "XAdvance", 0) or 0 if v else 0)
        if any(pairs.values()):
            return pairs
    return {k: v for t in font["kern"].kernTables for k, v in t.kernTable.items()} if "kern" in font else {}


def make(name, font, signs, pairs=True):
    cmap = font.getBestCmap()
    kern = kerning(font, {cmap[c] for c in range(0x21, 0x7F)}) if pairs else {}
    o = subset.Options(hinting=False, layout_features=[], notdef_outline=True, name_IDs=[0, 13, 14], glyph_names=False)
    o.drop_tables += ["GPOS", "GSUB", "GDEF", "FFTM", "MATH", "STAT", "kern", "gasp", "prep", "DSIG"]
    s = subset.Subsetter(o)
    s.populate(unicodes=[c for c in signs if c in cmap])
    s.subset(font)
    glyphs, glyf = font.getGlyphSet(), font["glyf"]
    plain = {}
    for g in font.getGlyphOrder():
        if glyf[g].isComposite():
            whole, pen = DecomposingRecordingPen(glyphs), TTGlyphPen(None)
            glyphs[g].draw(whole)
            whole.replay(pen)
            plain[g] = pen.glyph()
    for g, drawn in plain.items():
        glyf[g] = drawn
    kern = {k: v for k, v in kern.items() if v and k[0] in glyf.glyphs and k[1] in glyf.glyphs}
    if kern:
        t = KernTable_format_0()
        t.coverage, t.apple, t.tupleIndex, t.kernTable = 1, False, None, kern
        font["kern"] = newTable("kern")
        font["kern"].version, font["kern"].kernTables = 0, [t]
    # One table of letters, in the form that has room for all of them.
    table = CmapSubtable.newSubtable(12)
    table.platformID, table.platEncID, table.format, table.reserved, table.length, table.language = 3, 10, 12, 0, 0, 0
    table.cmap = dict(font.getBestCmap())
    font["cmap"].tables = [table]
    # A changed font may not go by its old name.
    for i, n in ((1, f"ocsr {name}"), (2, "Regular"), (4, f"ocsr {name}"), (6, f"ocsr-{name}")):
        font["name"].setName(n, i, 3, 1, 0x409)
    font.save(HERE / f"{name}.ttf")
    print(f"{name}: {len(font.getGlyphOrder())} signs, {len(kern)} pairs, {(HERE / f'{name}.ttf').stat().st_size} bytes")
    return set(font.getBestCmap())


instrument, liberation, dejavu = map(Path, sys.argv[1:])
for name, weight in (("instrument", 400), ("instrument-bold", 700)):
    make(name, instancer.instantiateVariableFont(TTFont(instrument), {"wght": weight, "wdth": 100}), LETTERS + SIGNS)
for name, style in (("sans", "Regular"), ("sans-bold", "Bold"), ("sans-italic", "Italic"), ("sans-bold-italic", "BoldItalic")):
    have = make(name, TTFont(liberation / f"LiberationSans-{style}.ttf"), LETTERS + SIGNS)
for name, style in (("mono", "SansMono"), ("mono-bold", "SansMono-Bold")):
    make(name, TTFont(dejavu / f"DejaVu{style}.ttf"), [*LETTERS, *range(0x2190, 0x2300), *range(0x2500, 0x2600)], False)
# What the letters do not have. Where it has to be bold, the browser makes it so.
make("signs", TTFont(dejavu / "DejaVuSans.ttf"), [c for c in LETTERS + SIGNS if c not in have], False)
