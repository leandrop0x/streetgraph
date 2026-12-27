#!/usr/bin/env python3
"""
Generates the publication-grade A4 Academic & Technical Methodology Monograph PDF:
  StreetGraph - Technical & Methodological Paper (v1.4, Build 59).pdf

Documents the independent clean-room continuous-angle street network analysis
formulation, Pareto route-bounded shortest-path solver, exact symmetric
fractional Brandes (2001) betweenness with optional origin/destination weighting,
optional Tobler (1993) 3D topographic slope impedance, dual-variant vehicular
and walkable OpenStreetMap graph construction, Before/After Delta Maps, CAD/GIS
Helmert alignment, on-site empirical R^2 / Spearman validation, and cross-platform
on-device Rust + Flutter systems architecture (MIT OR Apache-2.0).

Runs cleanly in standard Python 3.9+ with Pillow & ReportLab and leaves zero
temporary files on local SSD or /tmp.
"""

import io
import math
import os

from PIL import Image as PILImage
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    BaseDocTemplate,
    Flowable,
    Frame,
    Image,
    KeepTogether,
    NextPageTemplate,
    PageBreak,
    PageTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DOCK_ROOT = os.path.abspath(os.path.join(REPO_ROOT, ".."))
FONT_DIR = os.path.join(REPO_ROOT, "app", "assets", "fonts")
ICON_PATH = os.path.join(REPO_ROOT, "app", "assets", "icon.png")
OUT_PDF = os.path.join(
    DOCK_ROOT,
    "SpaceSyntaxApp Docs",
    "StreetGraph - Technical & Methodological Paper (v1.4, Build 59).pdf",
)

# Palette — Crisp Academic Print Aesthetics + StreetGraph Copper & Teal Identity
C_INK = colors.HexColor("#111827")
C_BODY = colors.HexColor("#1F2937")
C_MUTED = colors.HexColor("#4B5563")
C_SUBTLE = colors.HexColor("#6B7280")
C_RULE = colors.HexColor("#D1D5DB")
C_LIGHT_RULE = colors.HexColor("#E5E7EB")
C_TEAL = colors.HexColor("#0E7490")
C_TEAL_LIGHT = colors.HexColor("#ECFEFF")
C_COPPER = colors.HexColor("#C2410C")
C_COPPER_BG = colors.HexColor("#FFF7ED")
C_EMERALD = colors.HexColor("#059669")
C_BLUE = colors.HexColor("#2563EB")
C_RED = colors.HexColor("#DC2626")
C_GOLD = colors.HexColor("#D97706")
C_EQ_BG = colors.HexColor("#F3F4F6")
C_EQ_BORDER = colors.HexColor("#9CA3AF")
C_ABS_BG = colors.HexColor("#F8FAFC")
C_TBL_HEAD = colors.HexColor("#0F172A")
C_TBL_STRIPE = colors.HexColor("#F8FAFC")

# Characters missing from Times New Roman / IBMPlexSans that Arial Unicode covers
ARIAL_UNI_FALLBACK_CHARS = set("∈∋∉⊂⊆∪∩⊔⊓∀∃↦⇒⇔≈≠≤≥∑∏√∞∂∇⋅∙□■▸▾∝ℝℤℕ𝕀←→↔∨∧ℓ×±°⌊⌋⌈⌉‖≡")
GREEK_FALLBACK_CHARS = set("αβγδεζηθικλμνξοπρςστυφχψωΑΒΓΔΕΖΗΘΙΚΛΜΝΞΟΠΡΣΤΥΦΧΨΩ")


def register_fonts():
    """Registers IBMPlexSans, IBMPlexMono, Times New Roman, and Arial Unicode fallback."""
    pdfmetrics.registerFont(
        TTFont("PlexSans", os.path.join(FONT_DIR, "IBMPlexSans-Regular.ttf"))
    )
    pdfmetrics.registerFont(
        TTFont("PlexSans-Bold", os.path.join(FONT_DIR, "IBMPlexSans-Bold.ttf"))
    )
    pdfmetrics.registerFont(
        TTFont("PlexMono", os.path.join(FONT_DIR, "IBMPlexMono-Regular.ttf"))
    )
    pdfmetrics.registerFont(
        TTFont("PlexMono-Bold", os.path.join(FONT_DIR, "IBMPlexMono-Bold.ttf"))
    )

    tnr_dir = "/System/Library/Fonts/Supplemental"
    pdfmetrics.registerFont(TTFont("TNR", os.path.join(tnr_dir, "Times New Roman.ttf")))
    pdfmetrics.registerFont(
        TTFont("TNRI", os.path.join(tnr_dir, "Times New Roman Italic.ttf"))
    )
    pdfmetrics.registerFont(
        TTFont("TNRB", os.path.join(tnr_dir, "Times New Roman Bold.ttf"))
    )
    pdfmetrics.registerFont(
        TTFont("TNRBI", os.path.join(tnr_dir, "Times New Roman Bold Italic.ttf"))
    )
    pdfmetrics.registerFontFamily(
        "TNR",
        normal="TNR",
        bold="TNRB",
        italic="TNRI",
        boldItalic="TNRBI",
    )
    pdfmetrics.registerFont(
        TTFont("ArialUni", os.path.join(tnr_dir, "Arial Unicode.ttf"))
    )


def mxml(raw_xml, base_font="TNR"):
    """Wraps math/set symbols with ArialUni and Greek glyphs with TNR when needed."""
    need_greek_fb = base_font.startswith("Plex")
    greek_font = "TNRB" if "Bold" in base_font else "TNR"
    out = []
    in_tag = False
    for ch in raw_xml:
        if ch == "<":
            in_tag = True
            out.append(ch)
        elif ch == ">":
            in_tag = False
            out.append(ch)
        elif not in_tag and ch in ARIAL_UNI_FALLBACK_CHARS:
            out.append('<font name="ArialUni">%s</font>' % ch)
        elif not in_tag and need_greek_fb and ch in GREEK_FALLBACK_CHARS:
            out.append('<font name="%s">%s</font>' % (greek_font, ch))
        else:
            out.append(ch)
    return "".join(out)


def build_styles():
    s = {}
    s["journal_tag"] = ParagraphStyle(
        "journal_tag",
        fontName="PlexSans-Bold",
        fontSize=7.6,
        leading=10.5,
        textColor=C_COPPER,
    )
    s["paper_title"] = ParagraphStyle(
        "paper_title",
        fontName="TNRB",
        fontSize=16.2,
        leading=20.4,
        textColor=C_INK,
        spaceAfter=5,
    )
    s["author_line"] = ParagraphStyle(
        "author_line",
        fontName="PlexSans-Bold",
        fontSize=9.8,
        leading=13.0,
        textColor=C_INK,
    )
    s["affil_line"] = ParagraphStyle(
        "affil_line",
        fontName="TNRI",
        fontSize=9.0,
        leading=12.2,
        textColor=C_MUTED,
        spaceAfter=6,
    )
    s["abs_head"] = ParagraphStyle(
        "abs_head",
        fontName="PlexSans-Bold",
        fontSize=8.3,
        leading=11.0,
        textColor=C_INK,
        spaceAfter=3,
    )
    s["abs_body"] = ParagraphStyle(
        "abs_body",
        fontName="TNR",
        fontSize=8.75,
        leading=11.9,
        alignment=TA_JUSTIFY,
        textColor=C_BODY,
        spaceAfter=3.5,
    )
    s["keywords"] = ParagraphStyle(
        "keywords",
        fontName="TNR",
        fontSize=8.5,
        leading=11.6,
        textColor=C_MUTED,
    )
    s["h1"] = ParagraphStyle(
        "h1",
        fontName="PlexSans-Bold",
        fontSize=12.0,
        leading=15.6,
        textColor=C_INK,
        spaceBefore=12,
        spaceAfter=5,
        keepWithNext=True,
    )
    s["h2"] = ParagraphStyle(
        "h2",
        fontName="PlexSans-Bold",
        fontSize=10.1,
        leading=13.6,
        textColor=C_INK,
        spaceBefore=9,
        spaceAfter=3.5,
        keepWithNext=True,
    )
    s["h3"] = ParagraphStyle(
        "h3",
        fontName="PlexSans-Bold",
        fontSize=9.1,
        leading=12.2,
        textColor=C_TEAL,
        spaceBefore=6,
        spaceAfter=2.5,
        keepWithNext=True,
    )
    s["body"] = ParagraphStyle(
        "body",
        fontName="TNR",
        fontSize=9.7,
        leading=13.7,
        alignment=TA_JUSTIFY,
        textColor=C_BODY,
        spaceAfter=5.2,
    )
    s["bullet"] = ParagraphStyle(
        "bullet",
        fontName="TNR",
        fontSize=9.45,
        leading=13.2,
        alignment=TA_JUSTIFY,
        leftIndent=12,
        firstLineIndent=-8,
        textColor=C_BODY,
        spaceAfter=3.4,
    )
    s["callout_head"] = ParagraphStyle(
        "callout_head",
        fontName="PlexSans-Bold",
        fontSize=7.8,
        leading=10.5,
        textColor=C_COPPER,
        spaceAfter=2.5,
    )
    s["callout_body"] = ParagraphStyle(
        "callout_body",
        fontName="TNR",
        fontSize=9.2,
        leading=12.9,
        alignment=TA_JUSTIFY,
        textColor=C_BODY,
    )
    s["rq_head"] = ParagraphStyle(
        "rq_head",
        fontName="PlexSans-Bold",
        fontSize=7.8,
        leading=10.5,
        textColor=C_TEAL,
        spaceAfter=2.5,
    )
    s["rq_body"] = ParagraphStyle(
        "rq_body",
        fontName="TNRI",
        fontSize=9.5,
        leading=13.3,
        alignment=TA_JUSTIFY,
        textColor=C_INK,
    )
    s["eq_math"] = ParagraphStyle(
        "eq_math",
        fontName="TNR",
        fontSize=9.4,
        leading=13.4,
        alignment=TA_CENTER,
        textColor=C_INK,
    )
    s["eq_num"] = ParagraphStyle(
        "eq_num",
        fontName="PlexSans",
        fontSize=8.0,
        leading=11.0,
        alignment=TA_RIGHT,
        textColor=C_MUTED,
    )
    s["eq_where"] = ParagraphStyle(
        "eq_where",
        fontName="TNR",
        fontSize=8.3,
        leading=11.2,
        alignment=TA_JUSTIFY,
        textColor=C_MUTED,
    )
    s["tbl_head"] = ParagraphStyle(
        "tbl_head",
        fontName="PlexSans-Bold",
        fontSize=7.8,
        leading=10.2,
        textColor=colors.white,
    )
    s["tbl_cell"] = ParagraphStyle(
        "tbl_cell",
        fontName="TNR",
        fontSize=8.2,
        leading=10.8,
        textColor=C_BODY,
    )
    s["tbl_cell_b"] = ParagraphStyle(
        "tbl_cell_b",
        fontName="TNRB",
        fontSize=8.2,
        leading=10.8,
        textColor=C_INK,
    )
    s["tbl_mono"] = ParagraphStyle(
        "tbl_mono",
        fontName="PlexMono",
        fontSize=7.4,
        leading=10.0,
        textColor=C_INK,
    )
    s["tbl_cap"] = ParagraphStyle(
        "tbl_cap",
        fontName="TNR",
        fontSize=8.5,
        leading=11.4,
        textColor=C_MUTED,
        spaceBefore=5,
        spaceAfter=3.5,
        keepWithNext=True,
    )
    s["fig_cap"] = ParagraphStyle(
        "fig_cap",
        fontName="TNR",
        fontSize=8.4,
        leading=11.3,
        alignment=TA_JUSTIFY,
        textColor=C_MUTED,
        spaceBefore=3,
        spaceAfter=8,
    )
    s["ref"] = ParagraphStyle(
        "ref",
        fontName="TNR",
        fontSize=8.4,
        leading=11.5,
        alignment=TA_JUSTIFY,
        leftIndent=14,
        firstLineIndent=-14,
        textColor=C_BODY,
        spaceAfter=3.2,
    )
    return s


# ---------------------------------------------------------------------------
# Reusable Academic Flowables (Header Banner, Callout Boxes, Equation Blocks)
# ---------------------------------------------------------------------------


class TitleBanner(Flowable):
    """Top identity strip matching the StreetCast monograph aesthetic with StreetGraph icon."""

    def __init__(self, width):
        super().__init__()
        self.width = width
        self.height = 18 * mm

    def draw(self):
        c = self.canv
        w, h = self.width, self.height
        # Subtle top rule
        c.setStrokeColor(C_INK)
        c.setLineWidth(1.2)
        c.line(0, h - 1, w, h - 1)
        c.setStrokeColor(C_RULE)
        c.setLineWidth(0.6)
        c.line(0, 0, w, 0)

        # Draw StreetGraph icon if available
        x_txt = 0
        if os.path.exists(ICON_PATH):
            try:
                im = PILImage.open(ICON_PATH).convert("RGBA")
                im.thumbnail((160, 160), PILImage.LANCZOS)
                buf = io.BytesIO()
                im.save(buf, format="PNG")
                buf.seek(0)
                from reportlab.lib.utils import ImageReader

                c.drawImage(
                    ImageReader(buf),
                    0,
                    2.2 * mm,
                    width=12.5 * mm,
                    height=12.5 * mm,
                    mask="auto",
                )
                x_txt = 15.5 * mm
            except Exception:
                x_txt = 0

        c.setFillColor(C_INK)
        c.setFont("PlexSans-Bold", 12.5)
        c.drawString(x_txt, 9.0 * mm, "StreetGraph")
        c.setFillColor(C_TEAL)
        c.setFont("PlexSans-Bold", 7.6)
        c.drawString(x_txt, 4.4 * mm, "OPEN-SOURCE URBAN STREET NETWORK ANALYSIS")

        # Right-aligned clean-room engineering badge
        c.setFillColor(C_MUTED)
        c.setFont("PlexMono-Bold", 7.3)
        c.drawRightString(w, 10.2 * mm, "CLEAN-ROOM RUST ENGINE v1.4 (BUILD 59)")
        c.setFont("PlexMono", 7.1)
        c.setFillColor(C_SUBTLE)
        c.drawRightString(
            w, 5.4 * mm, "MIT OR APACHE-2.0  ·  github.com/leandrop0x/streetgraph"
        )


def make_abstract_box(styles, width, paragraphs, keywords_html):
    inner = [Paragraph("ABSTRACT", styles["abs_head"])]
    for p in paragraphs:
        inner.append(Paragraph(mxml(p), styles["abs_body"]))
    inner.append(Spacer(1, 2))
    inner.append(
        Paragraph(
            mxml("<b>Keywords:</b> " + keywords_html),
            styles["keywords"],
        )
    )
    tbl = Table([[inner]], colWidths=[width])
    tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), C_ABS_BG),
                ("BOX", (0, 0), (-1, -1), 0.7, C_RULE),
                ("LINEABOVE", (0, 0), (-1, 0), 2.0, C_TEAL),
                ("LEFTPADDING", (0, 0), (-1, -1), 9),
                ("RIGHTPADDING", (0, 0), (-1, -1), 9),
                ("TOPPADDING", (0, 0), (-1, -1), 7),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
            ]
        )
    )
    return tbl


def make_callout(styles, width, heading, body_html, accent="copper"):
    bg = C_COPPER_BG if accent == "copper" else C_TEAL_LIGHT
    border = C_COPPER if accent == "copper" else C_TEAL
    h_style = styles["callout_head"] if accent == "copper" else styles["rq_head"]
    b_style = styles["callout_body"] if accent == "copper" else styles["rq_body"]
    cell = [
        Paragraph(mxml(heading, "PlexSans-Bold"), h_style),
        Paragraph(mxml(body_html), b_style),
    ]
    tbl = Table([[cell]], colWidths=[width])
    tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), bg),
                ("LINEBEFORE", (0, 0), (0, -1), 2.6, border),
                ("BOX", (0, 0), (-1, -1), 0.4, C_LIGHT_RULE),
                ("LEFTPADDING", (0, 0), (-1, -1), 9),
                ("RIGHTPADDING", (0, 0), (-1, -1), 9),
                ("TOPPADDING", (0, 0), (-1, -1), 5.5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5.5),
            ]
        )
    )
    tbl.spaceBefore = 1
    tbl.spaceAfter = 5.5
    return tbl


def make_eq_box(styles, width, eq_lines, eq_label, where_html=None):
    eq_html = "<br/>".join(eq_lines)
    top_row = [
        Paragraph(mxml(eq_html), styles["eq_math"]),
        Paragraph(mxml(eq_label, "PlexSans"), styles["eq_num"]),
    ]
    rows = [top_row]
    col_w = [width - 21 * mm, 21 * mm]
    style_cmds = [
        ("BACKGROUND", (0, 0), (-1, -1), C_EQ_BG),
        ("BOX", (0, 0), (-1, -1), 0.6, C_EQ_BORDER),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 8),
        ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ("TOPPADDING", (0, 0), (-1, 0), 6),
        ("BOTTOMPADDING", (0, 0), (-1, 0), 5),
    ]
    if where_html:
        rows.append(
            [
                Paragraph(mxml("<b>Where:</b> " + where_html), styles["eq_where"]),
                "",
            ]
        )
        style_cmds.extend(
            [
                ("SPAN", (0, 1), (1, 1)),
                ("LINEABOVE", (0, 1), (1, 1), 0.4, C_RULE),
                ("TOPPADDING", (0, 1), (1, 1), 4),
                ("BOTTOMPADDING", (0, 1), (1, 1), 5),
            ]
        )
    tbl = Table(rows, colWidths=col_w)
    tbl.setStyle(TableStyle(style_cmds))
    return KeepTogether([Spacer(1, 3), tbl, Spacer(1, 5)])


def make_table(styles, headers, rows_data, col_widths, caption=None):
    data = [[Paragraph(mxml(h, "PlexSans-Bold"), styles["tbl_head"]) for h in headers]]
    for row in rows_data:
        cells = []
        for ci, val in enumerate(row):
            st = styles["tbl_cell_b"] if ci == 0 else styles["tbl_cell"]
            cells.append(Paragraph(mxml(val), st))
        data.append(cells)

    tbl = Table(data, colWidths=col_widths, repeatRows=1)
    cmds = [
        ("BACKGROUND", (0, 0), (-1, 0), C_TBL_HEAD),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.4, C_RULE),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 5.5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5.5),
        ("TOPPADDING", (0, 0), (-1, -1), 4.2),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4.2),
    ]
    for r in range(1, len(data)):
        if r % 2 == 0:
            cmds.append(("BACKGROUND", (0, r), (-1, r), C_TBL_STRIPE))
    tbl.setStyle(TableStyle(cmds))

    elems = []
    if caption:
        elems.append(Paragraph(mxml(caption), styles["tbl_cap"]))
    elems.append(tbl)
    elems.append(Spacer(1, 6))
    return elems


# ---------------------------------------------------------------------------
# Bespoke Vector Scientific Figures (Pure ReportLab Drawing — Zero Bloat)
# ---------------------------------------------------------------------------


class Figure1Pipeline(Flowable):
    """Figure 1: Eight-Stage Clean-Room StreetGraph Architecture (S1 -> S8)."""

    def __init__(self, width):
        super().__init__()
        self.width = width
        self.height = 52 * mm

    def draw(self):
        c = self.canv
        w, h = self.width, self.height
        c.setFillColor(colors.HexColor("#F8FAFC"))
        c.setStrokeColor(C_RULE)
        c.setLineWidth(0.7)
        c.roundRect(0, 0, w, h, 4, fill=1, stroke=1)

        # Title bar inside figure
        c.setFillColor(C_INK)
        c.setFont("PlexSans-Bold", 8.2)
        c.drawString(
            4 * mm,
            h - 6.2 * mm,
            "StreetGraph v1.4 Clean-Room Pipeline (Rust ss-core -> 9-Symbol C ABI ss-ffi -> 5-Platform Flutter Shell)",
        )

        # Two rows of 4 boxes
        stages_top = [
            ("S1 · Scope & UTM", "Pin/box, ≥2×R_max\nbuffer, EPSG:326/327", C_TEAL),
            ("S2 · Acquire OSM", "Pre-built regional cells\nor Overpass streaming", C_TEAL),
            ("S3 · Dual Topology", "Vehicular vs Walkable\n+ plazas + shadow filter", C_TEAL),
            ("S4 · Clean & Edits", "Conservative audit log +\nR-CLEAR/R-DRAW/DXF", C_COPPER),
        ]
        stages_bot = [
            ("S5 · Segment Graph", "Directed ends, 15m probe\n+ Tobler 3D DEM slope", C_COPPER),
            ("S6 · Pareto Solver", "Lexicographic Dijkstra +\nBrandes (w_o · w_d)", C_INK),
            ("S7 · Normalise", "NACH, NAIN (+tk/mt)\n+ SSC3 / SSRB sidecars", C_INK),
            ("S8 · Design & Field", "Delta Maps (Δ), R²/ρ\ngates, QGIS & PDF Atlas", C_EMERALD),
        ]

        pad_x = 4 * mm
        gap_x = 4.5 * mm
        bw = (w - 2 * pad_x - 3 * gap_x) / 4.0
        bh = 16.5 * mm

        def draw_row(items, y_bot, reverse_arrow=False):
            for idx, (title, sub, accent) in enumerate(items):
                x = pad_x + idx * (bw + gap_x)
                c.setFillColor(colors.white)
                c.setStrokeColor(C_RULE)
                c.setLineWidth(0.6)
                c.roundRect(x, y_bot, bw, bh, 3, fill=1, stroke=1)
                # Top accent bar
                c.setFillColor(accent)
                c.rect(x, y_bot + bh - 2.3 * mm, bw, 2.3 * mm, fill=1, stroke=0)
                c.setFillColor(C_INK)
                c.setFont("PlexSans-Bold", 7.3)
                c.drawString(x + 2.2 * mm, y_bot + bh - 6.3 * mm, title)
                c.setFillColor(C_MUTED)
                c.setFont("PlexSans", 6.5)
                for li, line in enumerate(sub.split("\n")):
                    c.drawString(x + 2.2 * mm, y_bot + bh - 10.2 * mm - li * 3.5 * mm, line)
                # Connector arrow to next box
                if idx < 3:
                    ax1 = x + bw + 0.6 * mm
                    ax2 = x + bw + gap_x - 0.8 * mm
                    ay = y_bot + bh / 2.0
                    c.setStrokeColor(C_SUBTLE)
                    c.setLineWidth(1.0)
                    c.line(ax1, ay, ax2, ay)
                    c.setFillColor(C_SUBTLE)
                    p = c.beginPath()
                    p.moveTo(ax2, ay)
                    p.lineTo(ax2 - 1.7 * mm, ay + 1.1 * mm)
                    p.lineTo(ax2 - 1.7 * mm, ay - 1.1 * mm)
                    p.close()
                    c.drawPath(p, fill=1, stroke=0)

        y_top = h - 26.5 * mm
        y_bot = 4.5 * mm
        draw_row(stages_top, y_top)
        draw_row(stages_bot, y_bot)

        # Downward connector from S4 to S5 (clean wrap arrow)
        x_s4 = pad_x + 3 * (bw + gap_x) + bw * 0.5
        x_s5 = pad_x + bw * 0.5
        y_mid = (y_top + y_bot + bh) / 2.0
        c.setStrokeColor(C_TEAL)
        c.setLineWidth(1.0)
        c.line(x_s4, y_top, x_s4, y_mid)
        c.line(x_s4, y_mid, x_s5, y_mid)
        c.line(x_s5, y_mid, x_s5, y_bot + bh + 0.5 * mm)
        c.setFillColor(C_TEAL)
        p = c.beginPath()
        p.moveTo(x_s5, y_bot + bh + 0.3 * mm)
        p.lineTo(x_s5 - 1.2 * mm, y_bot + bh + 2.0 * mm)
        p.lineTo(x_s5 + 1.2 * mm, y_bot + bh + 2.0 * mm)
        p.close()
        c.drawPath(p, fill=1, stroke=0)


class Figure2RouteBounded(Flowable):
    """Figure 2: Four-Segment Analytical Proof of Route-Bounded Horizon & Pareto Re-Opening."""

    def __init__(self, width):
        super().__init__()
        self.width = width
        self.height = 50 * mm

    def draw(self):
        c = self.canv
        w, h = self.width, self.height
        c.setFillColor(colors.HexColor("#F8FAFC"))
        c.setStrokeColor(C_RULE)
        c.setLineWidth(0.7)
        c.roundRect(0, 0, w, h, 4, fill=1, stroke=1)

        mid_x = w * 0.54
        # Left panel: geometric network schematic
        c.setFillColor(C_INK)
        c.setFont("PlexSans-Bold", 8.0)
        c.drawString(4 * mm, h - 6 * mm, "(A) Synthetic Detour Network (Origin O -> Target D)")

        # Coordinates inside left panel
        ox1, oy1 = 10 * mm, 19 * mm
        ox2, oy2 = 28 * mm, 19 * mm  # Origin O (100m)
        # Upper straight-ish long loop: O -> A1 (900m) -> A2 (900m) -> D
        ax1, ay1 = 56 * mm, 35 * mm
        dx1, dy1 = 78 * mm, 19 * mm
        dx2, dy2 = 90 * mm, 19 * mm  # Target D (100m)
        # Lower short dogleg: O -> B1 (100m down) -> B2 (150m right) -> D
        bx1, by1 = 28 * mm, 8.5 * mm
        bx2, by2 = 78 * mm, 8.5 * mm

        # Draw upper long loop (dashed grey/red pruned at R500)
        c.setStrokeColor(C_RED)
        c.setLineWidth(1.6)
        c.setDash(3, 2)
        c.line(ox2, oy2, ax1, ay1)
        c.line(ax1, ay1, dx1, dy1)
        c.setDash()

        # Draw lower short dogleg (solid emerald survived at R500)
        c.setStrokeColor(C_EMERALD)
        c.setLineWidth(2.2)
        c.line(ox2, oy2, bx1, by1)
        c.line(bx1, by1, bx2, by2)
        c.line(bx2, by2, dx1, dy1)

        # Draw origin O and target D
        c.setStrokeColor(C_TEAL)
        c.setLineWidth(3.0)
        c.line(ox1, oy1, ox2, oy2)
        c.setStrokeColor(C_INK)
        c.line(dx1, dy1, dx2, dy2)

        # Junction dots
        for px, py in [(ox2, oy2), (ax1, ay1), (dx1, dy1), (bx1, by1), (bx2, by2)]:
            c.setFillColor(colors.white)
            c.setStrokeColor(C_INK)
            c.setLineWidth(1.0)
            c.circle(px, py, 1.5 * mm, fill=1, stroke=1)

        # Labels
        c.setFillColor(C_TEAL)
        c.setFont("PlexSans-Bold", 7.6)
        c.drawString(13 * mm, 21.5 * mm, "Origin O")
        c.setFillColor(C_INK)
        c.drawString(79 * mm, 21.5 * mm, "Target D")
        c.setFillColor(C_RED)
        c.setFont("PlexSans-Bold", 7.0)
        c.drawCentredString(54 * mm, 37.5 * mm, "Long Loop: 1.0 turn, 1,900 m (Pruned at R500)")
        c.setFillColor(C_EMERALD)
        c.drawCentredString(53 * mm, 3.8 * mm, "Short Dogleg: 2.0 turns, 300 m (Valid at R500)")

        # Vertical divider
        c.setStrokeColor(C_RULE)
        c.setLineWidth(0.6)
        c.line(mid_x, 3 * mm, mid_x, h - 3 * mm)

        # Right panel: comparison readout
        rx = mid_x + 4 * mm
        c.setFillColor(C_INK)
        c.setFont("PlexSans-Bold", 8.0)
        c.drawString(rx, h - 6 * mm, "(B) Horizon Semantics & Pareto Re-Opening")

        boxes = [
            (
                "Destination-Filtered (Flawed)",
                "Finds 1-turn loop (1,900 m) first -> discards D at R500.\nUnder-counts reachable nodes & breaks local Choice.",
                colors.HexColor("#FEF2F2"),
                C_RED,
            ),
            (
                "StreetGraph Pareto Route-Bounded (Exact)",
                "Prunes loop when d_mid > 500 m; re-opens transit states\nwhenever a turnier path has strictly smaller metric d.",
                colors.HexColor("#ECFDF5"),
                C_EMERALD,
            ),
            (
                "Global Rn Agreement vs Finite R Divergence",
                "Both agree at Rn (D = 1.0 turn via loop), proving\nRn testing alone cannot verify finite-radius engines.",
                C_TEAL_LIGHT,
                C_TEAL,
            ),
        ]
        by = h - 20.5 * mm
        for title, body, bg, brd in boxes:
            c.setFillColor(bg)
            c.setStrokeColor(brd)
            c.setLineWidth(0.7)
            c.roundRect(rx, by, w - rx - 3.5 * mm, 11.8 * mm, 2.5, fill=1, stroke=1)
            c.setFillColor(C_INK)
            c.setFont("PlexSans-Bold", 7.0)
            c.drawString(rx + 2.2 * mm, by + 8.0 * mm, title)
            c.setFillColor(C_BODY)
            c.setFont("PlexSans", 6.2)
            for li, line in enumerate(body.split("\n")):
                c.drawString(rx + 2.2 * mm, by + 4.8 * mm - li * 3.1 * mm, line)
            by -= 13.4 * mm


class Figure3Curves(Flowable):
    """Figure 3: Two-panel analytical plot of (A) Tobler (1993) Asymmetric Slope Effort &
    Continuous Turn Cost, and (B) NACH/NAIN Sensitivity Surfaces."""

    def __init__(self, width):
        super().__init__()
        self.width = width
        self.height = 58 * mm

    def draw(self):
        c = self.canv
        w, h = self.width, self.height
        c.setFillColor(colors.white)
        c.setStrokeColor(C_RULE)
        c.setLineWidth(0.7)
        c.roundRect(0, 0, w, h, 4, fill=1, stroke=1)

        # Panel A: Left (Tobler 1993 speed & penalty vs grade -25%..+25%)
        ax0, ay0 = 13 * mm, 11 * mm
        aw, ah = (w * 0.48) - 16 * mm, h - 21 * mm
        c.setFillColor(C_INK)
        c.setFont("PlexSans-Bold", 7.8)
        c.drawString(4 * mm, h - 6 * mm, "(A) Tobler (1993) Asymmetric Walking Speed & Slope Penalty")

        # Grid & axes Panel A
        c.setStrokeColor(C_LIGHT_RULE)
        c.setLineWidth(0.4)
        for gy in range(1, 5):
            yy = ay0 + ah * gy / 4.0
            c.line(ax0, yy, ax0 + aw, yy)
        c.setStrokeColor(C_MUTED)
        c.setLineWidth(0.8)
        c.line(ax0, ay0, ax0 + aw, ay0)
        c.line(ax0, ay0, ax0, ay0 + ah)
        # Zero-grade vertical guide
        zx = ax0 + aw * 0.5
        c.setStrokeColor(C_RULE)
        c.setDash(2, 2)
        c.line(zx, ay0, zx, ay0 + ah)
        c.setDash()

        # X labels: -25%, -10%, 0%, +10%, +25%
        c.setFillColor(C_MUTED)
        c.setFont("PlexMono", 6.2)
        for g_pct in [-25, -10, 0, 10, 25]:
            px = ax0 + (g_pct + 25.0) / 50.0 * aw
            c.drawCentredString(px, ay0 - 3.6 * mm, f"{g_pct:+d}%" if g_pct != 0 else "0%")
        c.drawCentredString(ax0 + aw / 2, ay0 - 7.5 * mm, "Signed Street Grade s = dz / L (%)")

        # Y labels (0..6 km/h)
        for v_lbl in [0, 2, 4, 6]:
            py = ay0 + (v_lbl / 6.5) * ah
            c.drawRightString(ax0 - 1.5 * mm, py - 1.2 * mm, f"{v_lbl}")
        c.saveState()
        c.translate(4.5 * mm, ay0 + ah / 2)
        c.rotate(90)
        c.drawCentredString(0, 0, "Speed (km/h) / Penalty (turns)")
        c.restoreState()

        # Curve 1: Tobler speed v(s) = 6 * exp(-3.5 |s + 0.05|) in Teal
        c.setStrokeColor(C_TEAL)
        c.setLineWidth(1.8)
        p = c.beginPath()
        for i in range(101):
            g = -0.25 + 0.50 * i / 100.0
            v = 6.0 * math.exp(-3.5 * abs(g + 0.05))
            px = ax0 + (i / 100.0) * aw
            py = ay0 + (v / 6.5) * ah
            if i == 0:
                p.moveTo(px, py)
            else:
                p.lineTo(px, py)
        c.drawPath(p, stroke=1, fill=0)

        # Curve 2: Tobler angular turn penalty for 100 m segment (strength=1.0) in Copper
        v_flat = 6.0 * math.exp(-3.5 * 0.05)
        c.setStrokeColor(C_COPPER)
        c.setLineWidth(1.6)
        p2 = c.beginPath()
        for i in range(101):
            g = -0.25 + 0.50 * i / 100.0
            v = 6.0 * math.exp(-3.5 * abs(g + 0.05))
            eff = max(0.75, min(5.0, v_flat / v))
            pen = max(0.0, eff - 1.0)
            px = ax0 + (i / 100.0) * aw
            py = ay0 + (min(pen, 2.2) / 2.4) * ah * 0.72
            if i == 0:
                p2.moveTo(px, py)
            else:
                p2.lineTo(px, py)
        c.drawPath(p2, stroke=1, fill=0)

        # Peak annotation at -5% (placed cleanly to the left of peak)
        pk_x = ax0 + (-5 + 25.0) / 50.0 * aw
        pk_y = ay0 + (6.0 / 6.5) * ah
        c.setFillColor(C_TEAL)
        c.circle(pk_x, pk_y, 1.2 * mm, fill=1, stroke=0)
        c.setFont("PlexSans-Bold", 5.9)
        c.drawRightString(pk_x - 2 * mm, pk_y - 0.8 * mm, "Peak 6.0 km/h (-5%)")

        # Legend Panel A — placed cleanly in upper-right empty space
        lx = ax0 + aw - 29.5 * mm
        c.setFillColor(C_ABS_BG)
        c.setStrokeColor(C_RULE)
        c.setLineWidth(0.4)
        c.roundRect(lx, ay0 + ah - 10.8 * mm, 28.5 * mm, 9.5 * mm, 2, fill=1, stroke=1)
        c.setFillColor(C_TEAL)
        c.rect(lx + 1.8 * mm, ay0 + ah - 4.7 * mm, 4 * mm, 1.2 * mm, fill=1, stroke=0)
        c.setFillColor(C_BODY)
        c.setFont("PlexSans", 5.7)
        c.drawString(lx + 6.8 * mm, ay0 + ah - 5.0 * mm, "v(s) speed (km/h)")
        c.setFillColor(C_COPPER)
        c.rect(lx + 1.8 * mm, ay0 + ah - 8.5 * mm, 4 * mm, 1.2 * mm, fill=1, stroke=0)
        c.setFillColor(C_BODY)
        c.drawString(lx + 6.8 * mm, ay0 + ah - 8.8 * mm, "Penalty (100 m)")

        # Panel B: Right (Continuous Turn Cost vs Discrete Staircase)
        bx0 = w * 0.54 + 6 * mm
        bw = w - bx0 - 5 * mm
        c.setFillColor(C_INK)
        c.setFont("PlexSans-Bold", 7.8)
        c.drawString(w * 0.52, h - 6 * mm, "(B) Continuous Angular Cost c_ang = theta / 90 deg")

        c.setStrokeColor(C_LIGHT_RULE)
        c.setLineWidth(0.4)
        for gy in range(1, 5):
            yy = ay0 + ah * gy / 4.0
            c.line(bx0, yy, bx0 + bw, yy)
        c.setStrokeColor(C_MUTED)
        c.setLineWidth(0.8)
        c.line(bx0, ay0, bx0 + bw, ay0)
        c.line(bx0, ay0, bx0, ay0 + ah)

        c.setFillColor(C_MUTED)
        c.setFont("PlexMono", 6.2)
        for deg in [0, 45, 90, 135, 180]:
            px = bx0 + (deg / 180.0) * bw
            c.drawCentredString(px, ay0 - 3.6 * mm, f"{deg}°")
        c.drawCentredString(bx0 + bw / 2, ay0 - 7.5 * mm, "Junction Deflection Angle theta (deg)")

        for tv in [0.0, 0.5, 1.0, 1.5, 2.0]:
            py = ay0 + (tv / 2.15) * ah
            c.drawRightString(bx0 - 1.5 * mm, py - 1.2 * mm, f"{tv:.1f}")

        # Exact continuous straight line (0,0) -> (180, 2.0)
        c.setStrokeColor(C_BLUE)
        c.setLineWidth(2.0)
        c.line(bx0, ay0, bx0 + bw, ay0 + (2.0 / 2.15) * ah)

        # Highlight key points: 0 deg, 90 deg, 180 deg (cleanly offset from line)
        for deg, lbl in [(0, "0.0 (straight)"), (90, "1.0 (right angle)"), (180, "2.0 (reversal)")]:
            px = bx0 + (deg / 180.0) * bw
            py = ay0 + ((deg / 90.0) / 2.15) * ah
            c.setFillColor(C_BLUE)
            c.circle(px, py, 1.3 * mm, fill=1, stroke=0)
            c.setFillColor(C_INK)
            c.setFont("PlexSans", 6.1)
            if deg == 0:
                c.drawString(px + 4.5 * mm, py + 1.2 * mm, lbl)
            elif deg == 90:
                c.drawString(px + 2.8 * mm, py - 3.8 * mm, lbl)
            else:
                c.drawRightString(px - 3.2 * mm, py + 0.5 * mm, lbl)

        # Note box inside panel B
        c.setFillColor(C_ABS_BG)
        c.setStrokeColor(C_RULE)
        c.setLineWidth(0.5)
        c.roundRect(bx0 + 3 * mm, ay0 + ah - 12 * mm, bw * 0.62, 10 * mm, 2, fill=1, stroke=1)
        c.setFillColor(C_MUTED)
        c.setFont("PlexSans", 6.1)
        c.drawString(bx0 + 5 * mm, ay0 + ah - 5.5 * mm, "IEEE-754 f64 continuous precision")
        c.drawString(bx0 + 5 * mm, ay0 + ah - 9.2 * mm, "15 m inward departure bearing probe")


class Figure4DesignValidation(Flowable):
    """Figure 4: Interactive Proposal-to-Delta & On-Site Field Validation Loop (v1.3a-v1.4a)."""

    def __init__(self, width):
        super().__init__()
        self.width = width
        self.height = 44 * mm

    def draw(self):
        c = self.canv
        w, h = self.width, self.height
        c.setFillColor(colors.HexColor("#F8FAFC"))
        c.setStrokeColor(C_RULE)
        c.setLineWidth(0.7)
        c.roundRect(0, 0, w, h, 4, fill=1, stroke=1)

        half = w * 0.50
        c.setStrokeColor(C_RULE)
        c.setLineWidth(0.6)
        c.line(half, 3 * mm, half, h - 3 * mm)

        # Left half: Scenario Delta Loop
        c.setFillColor(C_INK)
        c.setFont("PlexSans-Bold", 7.8)
        c.drawString(4 * mm, h - 6 * mm, "(A) Counterfactual Design & Delta Loop (v1.3a / v1.4a)")

        steps_l = [
            ("1. Baseline + Edits", "Cached OSM + R-CLEAR parcel +\nR-DRAW / DXF-Helmert streets", C_TEAL),
            ("2. Spatial-Hash Matcher", "25m cells, <=5m mid, <=15 deg\nbearing + <=2.5m split fallback", C_COPPER),
            ("3. Diverging Delta Map", "Blue Relief | Slate +-5% |\nRed Gain | Gold New | Crimson Cut", C_BLUE),
        ]
        ly = h - 18.5 * mm
        for title, sub, col in steps_l:
            c.setFillColor(colors.white)
            c.setStrokeColor(col)
            c.setLineWidth(0.8)
            c.roundRect(4 * mm, ly, half - 8 * mm, 10.2 * mm, 2.5, fill=1, stroke=1)
            c.setFillColor(col)
            c.rect(4 * mm, ly, 2.2 * mm, 10.2 * mm, fill=1, stroke=0)
            c.setFillColor(C_INK)
            c.setFont("PlexSans-Bold", 6.9)
            c.drawString(8 * mm, ly + 6.5 * mm, title)
            c.setFillColor(C_MUTED)
            c.setFont("PlexSans", 6.0)
            c.drawString(8 * mm, ly + 2.5 * mm, sub.replace("\n", " · "))
            ly -= 11.8 * mm

        # Right half: Empirical Field Gate Validation Loop
        rx = half + 4 * mm
        c.setFillColor(C_INK)
        c.setFont("PlexSans-Bold", 7.8)
        c.drawString(rx, h - 6 * mm, "(B) Empirical Field Gate Validation (v1.3b)")

        steps_r = [
            ("1. Timed Sidewalk Clicker", "2/5/10 min timer · +1 Ped/Bike/Veh\nStored locally in gate_counts.json", C_EMERALD),
            ("2. Log-Rate & Midrank Stats", "R_hr = 3600 C/T · Pearson r, R^2\non log10(R_hr+1) + Spearman rho", C_TEAL),
            ("3. Best-Radius & QGIS Export", "Ranks all radii automatically +\nexports gate_counts.csv / .geojson", C_GOLD),
        ]
        ry = h - 18.5 * mm
        for title, sub, col in steps_r:
            c.setFillColor(colors.white)
            c.setStrokeColor(col)
            c.setLineWidth(0.8)
            c.roundRect(rx, ry, w - rx - 4 * mm, 10.2 * mm, 2.5, fill=1, stroke=1)
            c.setFillColor(col)
            c.rect(rx, ry, 2.2 * mm, 10.2 * mm, fill=1, stroke=0)
            c.setFillColor(C_INK)
            c.setFont("PlexSans-Bold", 6.9)
            c.drawString(rx + 4 * mm, ry + 6.5 * mm, title)
            c.setFillColor(C_MUTED)
            c.setFont("PlexSans", 6.0)
            c.drawString(rx + 4 * mm, ry + 2.5 * mm, sub.replace("\n", " · "))
            ry -= 11.8 * mm


# ---------------------------------------------------------------------------
# Running Headers, Footers & Page Counter
# ---------------------------------------------------------------------------


class NumberedDocTemplate(BaseDocTemplate):
    """Two-pass-free page counter using canvas callback via a tiny final pass."""

    pass


def make_page_callbacks(total_pages_box):
    def on_first_page(canvas, doc):
        canvas.saveState()
        w, _ = A4
        canvas.setStrokeColor(C_RULE)
        canvas.setLineWidth(0.5)
        canvas.line(18 * mm, 14.5 * mm, w - 18 * mm, 14.5 * mm)
        canvas.setFillColor(C_SUBTLE)
        canvas.setFont("PlexSans", 7.2)
        canvas.drawString(
            18 * mm,
            10.5 * mm,
            "Consilio Operazioni Inc. (www.consilio.ltd)  ·  StreetGraph Open-Source Technical Monograph",
        )
        canvas.setFillColor(C_INK)
        canvas.setFont("PlexSans-Bold", 7.2)
        canvas.drawRightString(
            w - 18 * mm,
            10.5 * mm,
            f"Page {doc.page} of {total_pages_box[0]}",
        )
        canvas.restoreState()

    def on_later_pages(canvas, doc):
        canvas.saveState()
        w, h = A4
        # Running header
        canvas.setStrokeColor(C_RULE)
        canvas.setLineWidth(0.5)
        canvas.line(18 * mm, h - 14.5 * mm, w - 18 * mm, h - 14.5 * mm)
        canvas.setFillColor(C_SUBTLE)
        canvas.setFont("PlexSans", 7.2)
        canvas.drawString(
            18 * mm,
            h - 12.2 * mm,
            "Poco, L. N. R. (2026)  ·  Continuous-Angle Street Network Analysis on Mobile & Desktop Devices",
        )
        canvas.setFillColor(C_COPPER)
        canvas.setFont("PlexMono-Bold", 7.2)
        canvas.drawRightString(w - 18 * mm, h - 12.2 * mm, "StreetGraph Engine v1.4")

        # Running footer
        canvas.setStrokeColor(C_RULE)
        canvas.setLineWidth(0.5)
        canvas.line(18 * mm, 14.5 * mm, w - 18 * mm, 14.5 * mm)
        canvas.setFillColor(C_SUBTLE)
        canvas.setFont("PlexSans", 7.2)
        canvas.drawString(
            18 * mm,
            10.5 * mm,
            "StreetGraph v1.4.0 (Build 59)  ·  MIT OR Apache-2.0  ·  github.com/leandrop0x/streetgraph",
        )
        canvas.setFillColor(C_INK)
        canvas.setFont("PlexSans-Bold", 7.2)
        canvas.drawRightString(
            w - 18 * mm,
            10.5 * mm,
            f"Page {doc.page} of {total_pages_box[0]}",
        )
        canvas.restoreState()

    return on_first_page, on_later_pages


# ---------------------------------------------------------------------------
# Full Academic & Technical Content Builder
# ---------------------------------------------------------------------------


def build_story(styles, content_w):
    story = []

    # ---- PAGE 1: BANNER, TITLE, AUTHOR, ABSTRACT ----
    story.append(TitleBanner(content_w))
    story.append(Spacer(1, 5.5 * mm))
    story.append(
        Paragraph(
            "OPEN-SOURCE METHODOLOGY &amp; SYSTEMS MONOGRAPH · DECEMBER 2026",
            styles["journal_tag"],
        )
    )
    story.append(Spacer(1, 1.5 * mm))
    story.append(
        Paragraph(
            mxml(
                "Continuous-Angle Street Network Analysis on Mobile and Desktop Devices: "
                "Pareto Route-Bounded Centrality, Asymmetric Topographic Impedance, "
                "Weighted Brandes Betweenness, and Empirical Field Validation in <i>StreetGraph</i>"
            ),
            styles["paper_title"],
        )
    )
    story.append(Paragraph("Leandro Nicholas R. Poco", styles["author_line"]))
    story.append(
        Paragraph(
            mxml(
                "Consilio Operazioni Inc. (www.consilio.ltd) — Spatial Consulting, Architecture &amp; Urban Analytics, "
                "Alabang, Muntinlupa, Metro Manila, Philippines · MSc Space Syntax: Architecture and Cities · "
                "Reference Implementation: StreetGraph Engine v1.4.0 (Build 59, Clean-Room Rust Core, MIT OR Apache-2.0)"
            ),
            styles["affil_line"],
        )
    )

    story.append(
        make_abstract_box(
            styles,
            content_w,
            [
                "Urban designers, transport planners, and architectural researchers routinely need to evaluate how street "
                "geometry shapes pedestrian and vehicular movement—yet rigorous angular segment network analysis has "
                "historically remained locked inside desktop geographic information systems, opaque manual shapefile "
                "cleaning pipelines, and monolithic non-portable binaries. In rapidly urbanising cities characterised by "
                "gated enclaves, severed pedestrian corridors, and hilly topography, practitioners need a transparent, "
                "reproducible, and self-contained analytical instrument that runs directly on phones, tablets, and "
                "workstations while supporting live design-scenario testing and on-site empirical validation.",
                "This paper formally specifies the independent clean-room mathematical model and cross-platform software "
                "architecture implemented in <i>StreetGraph</i> (v1.4.0, Build 59; MIT OR Apache-2.0). Operating directly "
                "on OpenStreetMap (OSM) road and pedestrian centrelines projected into local WGS 84 UTM metric zones "
                "inside a ≥2×<i>R</i><sub>max</sub> edge buffer, the Rust core constructs dual-variant vehicular and "
                "walkable street graphs with audited topological cleaning (including untagged shadow-sidewalk pruning, "
                "orphan reconnection, and walkable plaza triangulation/spoke opening). Crucially, rather than discretising "
                "junction turns into coarse angular buckets, <i>StreetGraph</i> evaluates exact continuous IEEE-754 "
                "angular deflection costs <i>c</i><sub>ang</sub> = <i>θ</i>/90° ∈ [0, 2] via lexicographically ordered "
                "Dijkstra search with <b>Pareto metric transit re-opening</b> to enforce exact <b>route-bounded</b> "
                "metric horizons, paired with symmetric fractional Brandes (2001) reverse-DAG betweenness accumulation "
                "and dyadic 2<sup>20</sup> quantization for bitwise thread-count associativity. Normalised Angular "
                "Choice (NACH) and Normalised Angular Integration (NAIN) follow Hillier, Yang, and Turner (2012), "
                "reported transparently alongside companion normalisation variants.",
                "Building on this core, v1.3–v1.4 introduce four public-standard urban design and research extensions "
                "whose default-off configuration preserves bit-for-bit baseline reproducibility: (1) a deterministic "
                "<b>Proposal Sanitiser</b> (parcel polygon clearing and multi-point street sketching with automatic "
                "planar crossing splits) coupled to a spatial-hash <b>Before/After Delta Map</b> engine; (2) a clean-room "
                "RFC 7946 GeoJSON and ASCII DXF importer with 4-parameter <b>2D Helmert similarity alignment</b>; "
                "(3) an on-site timed <b>Field Gate Counter</b> computing live log-linear Pearson <i>R</i><sup>2</sup> "
                "and midrank Spearman <i>ρ</i> across all radii; and (4) optional <b>Brandes (2001) origin–destination "
                "pair weighting</b> <i>w</i>(<i>o</i>)·<i>w</i>(<i>d</i>) and asymmetric <b>Tobler (1993) 3D topographic "
                "slope impedance</b> sampled from public AWS Open Data Mapzen Terrarium elevation tiles. Across 565 "
                "automated tests (103 Rust core, 14 FFI, 448 Flutter) and continuous-integration cross-OS checks "
                "(macOS, Linux, Windows), the engine achieves ≤10<sup>−9</sup> cross-platform numerical parity while "
                "running 200,000+ segment metropolitan networks within mobile memory budgets via resumable fingerprinted "
                "checkpoints (SSC3) and columnar binary sidecars (SSRB).",
            ],
            "continuous-angle street network analysis; route-bounded metric radius; Pareto shortest-path search; "
            "Brandes weighted betweenness; Tobler 3D slope impedance; NACH; NAIN; OpenStreetMap topological cleaning; "
            "counterfactual delta maps; empirical gate-count validation; cross-platform Rust FFI.",
        )
    )

    # ---- SECTION 1: INTRODUCTION ----
    story.append(Paragraph("1. Introduction and Research Motivation", styles["h1"]))
    story.append(Paragraph("1.1 The Practical Gap in Everyday Spatial Analysis", styles["h2"]))
    story.append(
        Paragraph(
            mxml(
                "Whenever an architect, urban planner, or municipal engineer evaluates a neighbourhood masterplan, a "
                "proposed pedestrian bridge, or a redevelopment parcel, one structural question precedes every aesthetic "
                "decision: <i>how does the connected geometry of the surrounding street grid channel human movement "
                "through and past this site, and how will a physical intervention reshape those flows?</i> Configurational "
                "street network analysis answers this question mathematically by computing least-angle closeness "
                "(<i>Integration</i>, measuring to-movement accessibility) and least-angle betweenness (<i>Choice</i>, "
                "measuring through-movement route preference) across nested walking and driving scales."
            ),
            styles["body"],
        )
    )
    story.append(
        Paragraph(
            mxml(
                "Despite four decades of empirical evidence linking angular street centrality to pedestrian volumes, "
                "retail vitality, and wayfinding cognition, everyday design practice still faces four structural barriers: "
                "(1) <b>Desktop GIS friction</b>—assembling clean street graphs from raw crowdsourced maps typically "
                "requires hours of manual topology repair across disconnected desktop utilities before a single metric "
                "can be computed; (2) <b>Opaque radius and geometry semantics</b>—critical algorithmic choices such as "
                "whether a metric radius constrains the <i>route</i> or merely the <i>destination</i>, how curved streets "
                "are represented, and how pedestrian plazas or duplicated sidewalks are handled are rarely audited in a "
                "reproducible manifest; (3) <b>Disconnected field and design workflows</b>—testing a sketched street "
                "proposal against a baseline requires re-exporting CAD layers and manually diffing tables, while field "
                "gate counts remain trapped in paper clipboards and separate spreadsheets; and (4) <b>Flat, unweighted "
                "assumptions</b>—classical topological analysis omits topographic slope and uneven trip-generating anchors "
                "even in steeply sloped or transit-dominated cities."
            ),
            styles["body"],
        )
    )

    story.append(Paragraph("1.2 Formal Research Questions", styles["h2"]))
    story.append(
        make_callout(
            styles,
            content_w,
            "CENTRAL RESEARCH &amp; SYSTEMS QUESTION",
            "How can an independent, clean-room continuous-angle street network engine—built solely from published "
            "academic algorithms and open geospatial standards—deliver reproducible multi-scale centrality, counterfactual "
            "design-scenario comparison, optional topographic and attraction weighting, and empirical field validation "
            "within the memory and battery envelope of everyday mobile and desktop devices?",
            accent="teal",
        )
    )
    for rq in [
        "<b>RQ1 (Continuous-Angle &amp; Route-Bounded Formulation):</b> How do continuous IEEE-754 angular turn costs "
        "and lexicographic Dijkstra search with Pareto metric transit re-opening enforce exact route-bounded metric "
        "horizons without discrete turn-bin quantisation or bitmask state explosion?",
        "<b>RQ2 (Deterministic Dual-Variant Graph Construction):</b> What explicit, audit-logged cleaning rules transform "
        "raw OpenStreetMap centrelines into topologically honest vehicular and walkable networks—resolving duplicated "
        "sidewalks, orphaned paths, and walkable public squares without distorting real-world connectivity?",
        "<b>RQ3 (Non-Proprietary Weighting &amp; 3D Topography):</b> How can Brandes (2001) weighted origin–destination "
        "betweenness and Tobler's (1993) asymmetric hiking function be integrated onto directed segment half-edges so "
        "that disabled defaults remain bit-for-bit identical to flat unweighted runs?",
        "<b>RQ4 (Counterfactual Proposal Testing &amp; Empirical Ground-Truthing):</b> How can live multi-point street "
        "sketching, parcel clearing, CAD/GIS Helmert alignment, spatial-hash Delta comparison, and timed field gate "
        "counting unify design iteration and statistical verification inside one reproducible study folder?",
        "<b>RQ5 (Portable Systems Determinism):</b> How can a single Rust core with a minimal 9-symbol C ABI sustain "
        "200,000+ segment analyses across five operating systems with resumable checkpoints and ≤10<sup>−9</sup> "
        "cross-platform numerical parity?",
    ]:
        story.append(Paragraph(mxml("• " + rq), styles["bullet"]))

    # ---- SECTION 2: THEORETICAL FOUNDATION ----
    story.append(Paragraph("2. Theoretical and Literature Foundation", styles["h1"]))
    story.append(
        Paragraph(
            mxml(
                "Every mathematical equation, spatial transformation, and data format inside <i>StreetGraph</i> is "
                "derived exclusively from peer-reviewed public literature and open international specifications, "
                "implemented from scratch under permissive dual licensing (<code>MIT OR Apache-2.0</code>). "
                "<b>Table 1</b> synthesises the eight independent research traditions unified by the engine."
            ),
            styles["body"],
        )
    )

    story.extend(
        make_table(
            styles,
            ["Research Stream", "Foundational Literature", "Principle Adopted in StreetGraph", "Engineering Realisation"],
            [
                [
                    "1. Angular Street Centrality",
                    "Hillier &amp; Hanson (1984); Hillier et al. (1993); Hillier &amp; Iida (2005); Turner (2007)",
                    "Human wayfinding minimises cumulative angular deflection along road centrelines rather than pure Euclidean steps.",
                    "Continuous <i>θ</i>/90° turn cost in <code>f64</code> with 15 m inward departure-bearing probe.",
                ],
                [
                    "2. Shortest-Path &amp; Pareto Horizons",
                    "Dijkstra (1959); Cooper (2015); Gil (2017); Shatu et al. (2019)",
                    "Finite metric radii must constrain entire routes inside a ≥2×<i>R</i><sub>max</sub> edge buffer to prevent boundary bias.",
                    "Lexicographic <code>(ang, metric)</code> binary-heap Dijkstra with Pareto transit re-opening.",
                ],
                [
                    "3. Fractional &amp; Weighted Betweenness",
                    "Brandes (2001); Hansen (1959)",
                    "Exact O(<i>nm</i>) reverse-DAG dependency accumulation over all tied shortest paths, extensible to pair weights <i>w</i>(<i>o</i>)·<i>w</i>(<i>d</i>).",
                    "Directed segment-end DAG with 2<sup>20</sup> dyadic quantization for associative parallelism.",
                ],
                [
                    "4. Normalised Scale Indices",
                    "Hillier, Yang &amp; Turner (2012), JOSS 3(2)",
                    "Logarithmic choice (NACH) and power-law integration (NAIN) allow cross-city comparison independent of network size.",
                    "Primary Appendix-2 NAIN exported alongside <code>NAIN_tk</code> and <code>NAIN_mt</code>.",
                ],
                [
                    "5. Topological Cleaning &amp; Simplification",
                    "Ramer (1972); Douglas &amp; Peucker (1973); Kolovou et al. (2017)",
                    "OSM networks require planar node sharing, shadow-sidewalk deduplication, plaza traversal, and optional bend splitting.",
                    "Audited conservative cleaner + opt-in RDP bend splitter (3.0 m vehicular / 1.5 m walkable).",
                ],
                [
                    "6. Topographic Slope Impedance",
                    "Tobler (1993), UCSB NCGIA TR 93-1; AWS Open Data Terrarium DEM",
                    "Walking velocity peaks at −5% downhill and drops exponentially on steep uphill grades.",
                    "Directed asymmetric effort penalty on half-edges from offline-cached RGB elevation tiles.",
                ],
                [
                    "7. Counterfactual CAD &amp; Spatial Diff",
                    "Helmert 4-parameter similarity; RFC 7946 GeoJSON; ASCII DXF spec",
                    "Design alternates require snapping unbuilt proposals into live networks and measuring per-segment change.",
                    "Proposal Sanitiser (<code>R-CLEAR</code>/<code>R-DRAW</code>), 2-pt Helmert aligner, 25 m spatial-hash Δ matcher.",
                ],
                [
                    "8. Empirical Movement Validation",
                    "Pearson (1895); Spearman (1904); Hillier &amp; Iida (2005)",
                    "Observed pedestrian/vehicle rates correlate log-linearly and monotonically with multi-scale angular centrality.",
                    "On-site timed gate clicker computing live <i>R</i><sup>2</sup> on log<sub>10</sub>(rate+1) and midrank <i>ρ</i>.",
                ],
            ],
            [27 * mm, 39 * mm, 55 * mm, 53 * mm],
            caption="<b>Table 1.</b> Synthesis of the eight independent published mathematical and geospatial traditions implemented cleanly in <i>StreetGraph</i> v1.4.",
        )
    )

    # ---- SECTION 3: GRAPH CONSTRUCTION ----
    story.append(Paragraph("3. Deterministic Street and Walkable Graph Construction (Stages S1–S5)", styles["h1"]))
    story.append(
        Paragraph(
            mxml(
                "A street network metric is only as trustworthy as the graph fed into it. <b>Figure 1</b> illustrates "
                "<i>StreetGraph</i>'s deterministic eight-stage pipeline from raw OpenStreetMap acquisition to final "
                "spatial exports. Every topological modification emits a timestamped, georeferenced row in "
                "<code>cleaning_log.csv</code> and <code>cleaning_marks.json</code> so analysts can inspect every "
                "automatic repair directly on the map."
            ),
            styles["body"],
        )
    )
    story.append(
        KeepTogether(
            [
                Figure1Pipeline(content_w),
                Paragraph(
                    mxml(
                        "<b>Figure 1.</b> End-to-end clean-room architecture of <i>StreetGraph</i> v1.4. Stages S1–S7 execute "
                        "entirely inside the portable Rust core (<code>ss-core</code>), invoked from the Flutter shell through "
                        "a frozen 9-symbol JSON/C ABI (<code>ss-ffi</code>) with zero platform-specific engine divergence."
                    ),
                    styles["fig_cap"],
                ),
            ]
        )
    )

    story.append(Paragraph("3.1 Scope, Edge Buffering, and Local Metric Projection (S1–S2)", styles["h2"]))
    story.append(
        make_callout(
            styles,
            content_w,
            "IN PLAIN ENGLISH — WHY WE ALWAYS DOWNLOAD TWICE THE MAP WE REPORT",
            "If you measure 1,200-metre walking accessibility right up to the border of a 1,200-metre map, every "
            "street near the edge looks artificially isolated because the streets just outside the box were cut off. "
            "StreetGraph automatically fetches a surrounding hinterland rim at least twice the largest finite radius, "
            "analyses the entire buffered network, and flags only the distortion-free interior as the valid study area.",
        )
    )
    story.append(
        Paragraph(
            mxml(
                "For any pin study centred at WGS 84 latitude/longitude (<i>φ</i><sub>0</sub>, <i>λ</i><sub>0</sub>) "
                "with valid study radius <i>R</i><sub>study</sub> and finite analysis radii "
                "<i>R</i> = {<i>r</i><sub>1</sub>, …, <i>r<sub>k</sub></i>}, <i>StreetGraph</i> enforces the "
                "edge-buffer rule (Gil, 2017):"
            ),
            styles["body"],
        )
    )
    story.append(
        make_eq_box(
            styles,
            content_w,
            [
                "<i>R</i><sub>fetch</sub> = max(2 · <i>R</i><sub>max</sub>, <i>R</i><sub>study</sub> + <i>R</i><sub>max</sub>),     "
                "<i>R</i><sub>max</sub> = max<sub><i>r</i> ∈ <i>R</i></sub> <i>r</i>,     "
                "Zone(<i>λ</i><sub>0</sub>) = ⌊(<i>λ</i><sub>0</sub> + 180)/6⌋ + 1"
            ],
            "(Eq. 1)",
            "all metric lengths, angles, intersections, and radii are computed in the local transverse Mercator "
            "projection (WGS 84 / UTM, EPSG:32600+Zone north or EPSG:32700+Zone south), while display rendering "
            "uses Web Mercator independently so projection distortion never enters analytical outputs. For "
            "downloaded regional studies, the valid interior is the bounding box inset by <i>R</i><sub>max</sub>.",
        )
    )

    story.append(Paragraph("3.2 Dual-Variant Vehicular and Walkable Topology (S3)", styles["h2"]))
    story.append(
        make_callout(
            styles,
            content_w,
            "IN PLAIN ENGLISH — WHY DRIVING MAPS AND WALKING MAPS MUST BE DIFFERENT",
            "A four-lane expressway is the backbone of a driving network, yet a pedestrian cannot legally cross "
            "it—while a narrow stair alley or civic plaza is invisible to cars yet vital on foot. Conversely, "
            "volunteers on OpenStreetMap often draw two separate sidewalks alongside a single road centreline, "
            "which would triple-count one ordinary street if analysed naively. StreetGraph therefore builds two "
            "purpose-built networks: a clean vehicular grid for drivers and a walkable network that removes "
            "duplicated sidewalks, reconnects broken spurs, keeps island districts intact, and opens up public "
            "squares so walkers can cut diagonally across them just as people do in real life.",
        )
    )
    story.append(
        Paragraph(
            mxml(
                "Cities behave differently for drivers and pedestrians. <i>StreetGraph</i> constructs two distinct "
                "network variants from the same raw OSM extract, identified explicitly in every study manifest and "
                "file name:"
            ),
            styles["body"],
        )
    )
    for item in [
        "<b>Vehicular Variant (<code>vehicular</code>):</b> Retains motorable road classes (<code>motorway</code> "
        "through <code>residential</code>, <code>living_street</code>, and <code>unclassified</code>), with an "
        "optional per-study switch to exclude limited-access motorways, expressways, and tollways while keeping "
        "surface trunk arterials. Private roads are excluded by default unless explicitly enabled by the analyst. "
        "Final topology keeps the single largest connected component (<code>R5.4</code>).",
        "<b>Walkable Variant (<code>pedestrian</code>):</b> Excludes motorways and <code>motorroad=yes</code> "
        "corridors, includes footways, pedestrian streets, paths, steps, and foot-permitted cycleways, and "
        "retains both sides of divided dual carriageways as distinct walkable frontages. Five specialised rules "
        "prevent OSM mapping artefacts from inflating pedestrian centrality: (a) explicitly tagged duplicated "
        "sidewalks and crossings (<code>footway=sidewalk|crossing|traffic_island|access_aisle|link</code>) are "
        "pruned when they mirror an already-included street centreline; (b) untagged <i>shadow footways</i> "
        "running within 15 m of a kept motor street for ≥70% of their length are detected geometrically and "
        "pruned (<code>F1g</code>, toggleable per study), with orphaned spur ends welded back to the host street "
        "within 15 m (<code>6b</code>); (c) indoor mall/station corridors (<code>indoor=yes</code>) are excluded "
        "to maintain exterior-network consistency; (d) multi-island urban geographies (such as Venice or "
        "archipelagic districts) retain every connected component ≥500 m touching the study area rather than "
        "deleting secondary islands (<code>V1</code>); and (e) pedestrian plazas and multipolygon squares "
        "(≥200 m<sup>2</sup>) are assembled from OSM relations and opened with interior spokes (star for compact "
        "plazas, spine for elongated promenades, <code>S1–S4</code>) whenever no interior path already traverses "
        "them.",
    ]:
        story.append(Paragraph(mxml("• " + item), styles["bullet"]))

    story.append(Paragraph("3.3 Conservative Topological Cleaning and Optional Curve Splitting (S4)", styles["h2"]))
    story.append(
        make_callout(
            styles,
            content_w,
            "IN PLAIN ENGLISH — FIXING BROKEN MAP LINES WITHOUT INVENTING STREETS",
            "Raw crowdsourced maps are full of tiny drafting slips: a side street that stops 4 metres short of "
            "a main road without sharing a dot, or a straight avenue drawn with five slight zigzags. Left "
            "unrepaired, a computer thinks the side street is a dead end. StreetGraph repairs only genuine "
            "connection errors—healing tiny gaps on the same level while respecting bridges, tunnels, and "
            "gated-subdivision walls—and records every single repair on a clickable audit map. Curved roads "
            "stay smooth single pieces by default, with an optional Curve-Splitting switch when you want "
            "sweeping bends to accumulate turning effort along their arc.",
        )
    )
    story.append(
        Paragraph(
            mxml(
                "Default cleaning operates in <b>Conservative Mode</b>—prioritising topological honesty over aggressive "
                "geometric simplification. Ways are split at all shared nodes, exact parallel duplicates are removed "
                "(<code>R6.0</code>), dead-end digitisation gaps within <i>r</i><sub>heal</sub> (5 m vehicular, 2 m "
                "walkable) are welded (<code>R6.4c</code>), and same-level side streets terminating within "
                "<i>r</i><sub>induce</sub> (12 m vehicular, 3 m walkable) aimed within ≤30° of an uninterrupted main "
                "road induce a T-junction (<code>R5.2</code>). Crucially, vertical level tags (bridges, tunnels, "
                "<code>layer</code>) block false cross-level welds, and the bearing guard prevents gated-community "
                "dead-ends from piercing perimeter walls."
            ),
            styles["body"],
        )
    )
    story.append(
        Paragraph(
            mxml(
                "By default, curved streets remain continuous polylines between junctions so departure bearings capture "
                "junction geometry without fragmenting long organic boulevards. When analysts require turning depth to "
                "accumulate along curved road alignments, an explicit per-study <b>Curve-Splitting</b> toggle applies "
                "iterative Ramer–Douglas–Peucker simplification (Ramer, 1972; Douglas &amp; Peucker, 1973; Kolovou et "
                "al., 2017) at tolerance <i>ε</i> = 3.0 m (vehicular) or 1.5 m (walkable) to strip GPS jitter while "
                "splitting remaining geometric bends into straight chord segments. Closed loops are split at their "
                "farthest vertex first so circular plazas never collapse."
            ),
            styles["body"],
        )
    )

    # ---- SECTION 4: CONTINUOUS-ANGLE FORMULATION ----
    story.append(
        Paragraph(
            "4. Clean-Room Continuous-Angle Formulation, Pareto Solver, Weighting, and 3D Slope (Stages S5–S7)",
            styles["h1"],
        )
    )
    story.append(Paragraph("4.1 Directed Segment-End Graph and Continuous Angular Turn Cost", styles["h2"]))
    story.append(
        make_callout(
            styles,
            content_w,
            "IN PLAIN ENGLISH — WHY CONTINUOUS ANGLES BEAT COARSE BUCKETS",
            "Every street segment between two intersections has two ends (End 0 and End 1). When you exit a street "
            "at an intersection and enter the next street, how hard is that turn? Going straight ahead costs 0.0 "
            "turns; a crisp 45° diagonal turn costs 0.50 turns; a 90° square corner costs 1.00 turn; and a full 180° "
            "hairpin reversal costs 2.00 turns. StreetGraph measures this exact angle directly in 64-bit floating-point "
            "math—never rounding angles into arbitrary discrete bins—and samples each street's direction up to 15 metres "
            "inward from the corner so tiny drafting wiggles at an intersection never distort the turn cost.",
        )
    )
    story.append(
        Paragraph(
            mxml(
                "Let the cleaned network comprise <i>n</i> undirected segments <i>S</i> = {0, 1, …, <i>n</i> − 1}, "
                "where each segment <i>s</i> has polyline <i>P<sub>s</sub></i> = (<b>p</b><sub>0</sub>, …, "
                "<b>p</b><sub><i>m</i></sub>) in UTM metres and metric length <i>L<sub>s</sub></i> = "
                "∑<sub><i>k</i></sub> ‖<b>p</b><sub><i>k</i>+1</sub> − <b>p</b><sub><i>k</i></sub>‖<sub>2</sub>. "
                "To preserve travel direction through junctions without permitting zero-cost U-turns back onto the "
                "same segment, the traversal operates over the <b>2<i>n</i> directed entry-end states</b> "
                "<i>u</i> = (<i>s</i>, <i>e</i>) ∈ <i>S</i> × {0, 1}, where entering segment <i>s</i> at end "
                "<i>e</i> ∈ {0, 1} implies exiting through the opposite end 1 − <i>e</i>. The departure bearing "
                "<i>β</i>(<i>s</i>, <i>e</i>) ∈ [0°, 360°) is measured from endpoint <i>e</i> to the point at metric "
                "probe distance <i>d</i><sub>probe</sub> = clamp(<i>L<sub>s</sub></i>/2, 0.5 m, 15.0 m) inward along "
                "<i>P<sub>s</sub></i>. For any two distinct segments <i>s<sub>i</sub></i> ≠ <i>s<sub>j</sub></i> "
                "incident at a shared junction via ends <i>e<sub>i</sub></i> and <i>e<sub>j</sub></i>, the "
                "continuous angular deflection cost is:"
            ),
            styles["body"],
        )
    )
    story.append(
        make_eq_box(
            styles,
            content_w,
            [
                "<i>θ</i>(<i>i</i> → <i>j</i>) = min(|(<i>β</i>(<i>s<sub>i</sub></i>, <i>e<sub>i</sub></i>) + 180°) mod 360° − <i>β</i>(<i>s<sub>j</sub></i>, <i>e<sub>j</sub></i>)|, 360° − |…|) ∈ [0°, 180°]",
                "<i>c</i><sub>ang</sub>(<i>i</i> → <i>j</i>) = clamp(<i>θ</i>(<i>i</i> → <i>j</i>) / 90°, 0.0, 2.0)    (right-angle turn units)",
            ],
            "(Eq. 2–3)",
            "every transition carries a non-negative continuous cost in IEEE-754 double precision: 0.0 for straight "
            "collinear continuation, 1.0 for a perpendicular corner, and 2.0 for an exact 180° reversal. Outgoing "
            "adjacency lists <code>conns[s][e]</code> are sorted deterministically by <code>(target_seg, target_end)</code>.",
        )
    )

    story.append(Paragraph("4.2 Route-Bounded Metric Horizons and Lexicographic Pareto Re-Opening", styles["h2"]))
    story.append(
        make_callout(
            styles,
            content_w,
            "IN PLAIN ENGLISH — A 500-METRE WALK MEANS STAYING WITHIN 500 METRES THE WHOLE WAY",
            "Suppose a corner café sits 300 metres away through two quick turns down side lanes, or 1,900 metres "
            "away via a sweeping straight avenue. If a naive engine asks only for the straightest path in the "
            "whole city and then throws away anything longer than 500 metres, it picks the 1,900-metre avenue, "
            "throws it away, and falsely claims the café cannot be reached in a 500-metre walk! StreetGraph "
            "instead enforces a strict route-bounded horizon: every step of the trip must stay inside your "
            "chosen distance, and if a slightly turnier shortcut arrives at an intersection with fewer metres "
            "spent, the solver re-opens that junction so local shortcuts inside the neighbourhood are never missed.",
        )
    )
    story.append(
        Paragraph(
            mxml(
                "At a finite metric radius <i>r</i> (e.g., 400 m or 800 m for walking, 1,200–5,000 m for driving), "
                "two subtly different mathematical interpretations exist: a <i>destination-filtered</i> reading "
                "computes the globally straightest route to every segment and discards destinations beyond <i>r</i>, "
                "whereas a <b>route-bounded</b> reading restricts the search strictly to paths whose cumulative metric "
                "distance from the origin midpoint to every visited segment midpoint never exceeds <i>r</i>. As "
                "illustrated in <b>Figure 2</b>, whenever a straighter outer loop exceeds <i>r</i> while a turnier "
                "local dogleg stays within <i>r</i>, destination-filtering falsely declares the target unreachable and "
                "systematically under-counts local accessibility."
            ),
            styles["body"],
        )
    )
    story.append(
        KeepTogether(
            [
                Figure2RouteBounded(content_w),
                Paragraph(
                    mxml(
                        "<b>Figure 2.</b> Analytical four-segment network illustrating why finite metric radii must bound "
                        "routes rather than destinations, and how <i>StreetGraph</i>'s Pareto transit re-opening recovers "
                        "short doglegs inside <i>r</i> without distorting optimal arrival costs at intermediate transit segments."
                    ),
                    styles["fig_cap"],
                ),
            ]
        )
    )
    story.append(
        Paragraph(
            mxml(
                "Because <i>StreetGraph</i> evaluates continuous <code>f64</code> angular costs rather than bucketed "
                "integers, it solves the exact route-bounded problem cleanly using a single-origin binary-heap Dijkstra "
                "search ordered lexicographically by <code>(angular_cost, metric_distance, state)</code>—exploiting the "
                "fact that IEEE-754 non-negative <code>f64</code> bit patterns preserve numeric order in a single "
                "64-bit integer comparison. Starting from both ends of origin segment <i>o</i> with initial cost "
                "(0, <i>L<sub>o</sub></i>/2), expanding from state <i>u</i> with cumulative cost (<i>A<sub>u</sub></i>, "
                "<i>M<sub>u</sub></i>) along transition <i>u</i> → <i>v</i> into segment <i>s<sub>v</sub></i> "
                "requires:"
            ),
            styles["body"],
        )
    )
    story.append(
        make_eq_box(
            styles,
            content_w,
            [
                "<i>M<sub>u</sub></i> + ½ <i>L<sub>s<sub>v</sub></sub></i> ≤ <i>r</i>   (midpoint route-bound admission),     "
                "<i>A'</i> = <i>A<sub>u</sub></i> + <i>c</i><sub>tot</sub>(<i>u</i> → <i>v</i>),     "
                "<i>M'</i> = <i>M<sub>u</sub></i> + <i>L<sub>s<sub>v</sub></sub></i>",
                "Pareto transit re-open if <i>v</i> settled ∧ <i>M'</i> + <i>ε<sub>m</sub></i> &lt; <i>M</i><sub>min</sub>(<i>v</i>) ∧ reopens(<i>v</i>) &lt; 6",
            ],
            "(Eq. 4–5)",
            "<i>ε<sub>a</sub></i> = 10<sup>−9</sup> turns and <i>ε<sub>m</sub></i> = 10<sup>−6</sup> m govern ties "
            "and strict dominance. When a state <i>v</i> is already settled at an optimal angular cost via a longer "
            "route, a subsequent turnier arrival with strictly smaller metric distance <i>M'</i> spawns an auxiliary "
            "<code>ParetoNode</code> without overwriting <i>v</i>'s optimal arrival cost—allowing downstream segments "
            "inside <i>r</i> to remain reachable while preserving exact predecessor back-pointers for Brandes "
            "betweenness. For global radius <i>R<sub>n</sub></i> (<i>r</i> = ∞), Pareto re-opening is bypassed "
            "completely for maximum throughput.",
        )
    )

    story.append(
        Paragraph(
            "4.3 Symmetric Fractional Brandes (2001) Betweenness and Optional Pair Weighting (v1.4b)",
            styles["h2"],
        )
    )
    story.append(
        make_callout(
            styles,
            content_w,
            "IN PLAIN ENGLISH — COUNTING PASS-THROUGH TRAFFIC AND OPTIONAL MAGNETS",
            "Imagine one person starting on every street and walking the simplest, least-turning route to every "
            "other street within range. Every time a route passes through a middle street, that street earns a "
            "tally—its Choice (betweenness). When two routes tie equally, Brandes's algorithm splits the tally "
            "fairly (50/50) instead of picking one arbitrarily. By default, every street starts with an equal "
            "weight of 1.0 so you measure pure street-grid geometry. When you turn on optional Weighting, major "
            "magnets—longer high-frontage blocks, rail stations, or custom anchor pins like a university or "
            "hospital—send and attract proportionally more trips, lighting up the exact corridors connecting them.",
        )
    )
    story.append(
        Paragraph(
            mxml(
                "For each origin <i>o</i> and radius <i>r</i>, let <i>R<sub>r</sub></i>(<i>o</i>) denote the set of "
                "settled reachable segments, <i>d<sub>r</sub></i>(<i>o</i>, <i>s</i>) = min(<i>A</i><sub>(<i>s</i>,0)</sub>, "
                "<i>A</i><sub>(<i>s</i>,1)</sub>) the optimal least-angle depth to segment <i>s</i>, and "
                "<i>σ</i>(<i>u</i>) the count of tied lexicographically optimal paths arriving at directed state "
                "<i>u</i>. Each segment <i>s</i> carries an optional non-negative origin/destination attraction weight "
                "<i>w<sub>s</sub></i> (default <i>w<sub>s</sub></i> ≡ 1.0 when weighting is OFF). Reachable mass "
                "(Node Count) and Angular Total Depth for origin <i>o</i> are:"
            ),
            styles["body"],
        )
    )
    story.append(
        make_eq_box(
            styles,
            content_w,
            [
                "NC<sub><i>r</i></sub>(<i>o</i>) = ∑<sub><i>s</i> ∈ <i>R<sub>r</sub></i>(<i>o</i>)</sub> <i>w<sub>s</sub></i>,          "
                "TD<sub><i>r</i></sub>(<i>o</i>) = ∑<sub><i>s</i> ∈ <i>R<sub>r</sub></i>(<i>o</i>) \ {<i>o</i>}</sub> <i>w<sub>s</sub></i> · <i>d<sub>r</sub></i>(<i>o</i>, <i>s</i>)",
                "<i>δ<sub>o</sub></i>(<i>u</i>) = ∑<sub><i>v</i> : <i>u</i> ∈ Pred(<i>v</i>)</sub> "
                "[<i>σ</i>(<i>u</i>) / <i>σ</i>(<i>v</i>)] · (<i>e<sub>v</sub></i> + <i>δ<sub>o</sub></i>(<i>v</i>)),          "
                "CH<sub><i>r</i></sub>(<i>k</i>) = ∑<sub><i>o</i> ∈ <i>S</i></sub> <i>w<sub>o</sub></i> · "
                "<i>Q</i><sub>20</sub>(<i>δ<sub>o</sub></i>(<i>k</i>, 0) + <i>δ<sub>o</sub></i>(<i>k</i>, 1))",
            ],
            "(Eq. 6–8)",
            "<i>e<sub>v</sub></i> assigns destination mass <i>w<sub>s<sub>v</sub></sub></i> to the winning entry "
            "end of each destination <i>s<sub>v</sub></i> ≠ <i>o</i> (split fractionally by <i>σ</i><sub>0</sub> / "
            "(<i>σ</i><sub>0</sub> + <i>σ</i><sub>1</sub>) when both entry ends tie within <i>ε<sub>a</sub></i> and "
            "<i>ε<sub>m</sub></i>). Strictly intermediate segments accumulate choice (endpoints <i>o</i> and "
            "<i>s<sub>v</sub></i> excluded), unhalved over ordered origin–destination pairs. Because floating-point "
            "addition across parallel Rayon threads is non-associative, every per-origin choice addend is rounded onto "
            "a <b>dyadic fixed-point lattice</b> <i>Q</i><sub>20</sub>(<i>x</i>) = round(2<sup>20</sup> <i>x</i>) · "
            "2<sup>−20</sup> before accumulation, guaranteeing bit-for-bit identical Choice across arbitrary thread "
            "counts, radius batches, and checkpoint resumes up to CH ≈ 8.5 × 10<sup>9</sup>.",
        )
    )
    story.append(
        Paragraph(
            mxml(
                "Four non-proprietary weighting presets are exposed under <b>Research Options</b> (default "
                "<code>None</code>): (1) <b>None</b> (<i>w<sub>s</sub></i> ≡ 1.0, bypassing weight multiplication "
                "completely for zero overhead and byte-identical baseline numbers); (2) <b>Segment Length</b> "
                "(<i>w<sub>s</sub></i> = clamp(<i>L<sub>s</sub></i> / <i>L</i><sub>mean</sub>, 0.05, 25.0), preserving mean weight "
                "1.0 while weighting longer blocks proportionally to frontage capacity); (3) <b>Transit Hubs</b> "
                "(base 1.0 plus +3.0 on named rail/bus/ferry station segments and explicit transit pins); and "
                "(4) <b>Custom Anchor Pins</b> (base 1.0 plus user-specified pin weights <i>W<sub>p</sub></i> ∈ "
                "(0, 100] snapped to the nearest segment within 75 m). Every origin–destination pair therefore scales "
                "exact Brandes betweenness by <i>w<sub>o</sub></i> · <i>w<sub>d</sub></i>."
            ),
            styles["body"],
        )
    )

    story.append(
        Paragraph("4.4 Optional 3D Topographic Slope Impedance via Tobler (1993) and Terrarium DEM (v1.4b)", styles["h2"])
    )
    story.append(
        make_callout(
            styles,
            content_w,
            "IN PLAIN ENGLISH — WHY WALKING UPHILL COSTS MORE THAN WALKING DOWNHILL",
            "On a flat map, a straight street climbing a 15% hill looks just as inviting as a flat street around the "
            "base of the hill. In reality, pedestrians slow down dramatically climbing steep slopes while moving "
            "fastest on a gentle −5% downhill. StreetGraph uses Waldo Tobler's classic 1993 hiking formula on free "
            "open-data elevation tiles to add a direction-aware slope effort penalty onto each street transition—so "
            "climbing +15% carries a strong uphill penalty, descending −15% carries a much lighter braking penalty, "
            "and flat bypass corridors naturally attract pedestrian flow.",
        )
    )
    story.append(
        Paragraph(
            mxml(
                "When <b>3D Slope</b> is enabled (OFF by default), the Flutter shell fetches and locally caches "
                "public <b>AWS Open Data / Mapzen Terrarium</b> RGB PNG elevation tiles (zoom 13, ~19 m ground sample "
                "distance, stored under <code>$docs/dem/{z}/{x}/{y}.png</code> for offline re-runs) and decodes "
                "terrain elevation <i>z</i> in metres above sea level from each pixel's 8-bit channels:"
            ),
            styles["body"],
        )
    )
    story.append(
        make_eq_box(
            styles,
            content_w,
            [
                "<i>z</i>(<i>R</i>, <i>G</i>, <i>B</i>) = 256 · <i>R</i> + <i>G</i> + <i>B</i>/256 − 32768.0  (metres)",
                "<i>v</i>(<i>s</i>) = 6 · exp(−3.5 · |<i>s</i> + 0.05|)  km/h,       "
                "<i>e</i>(<i>s</i>) = clamp(<i>v</i>(0) / <i>v</i>(<i>s</i>), 0.75, 5.0)",
                "<i>c</i><sub>tot</sub>(<i>i</i> → <i>j</i>) = <i>c</i><sub>ang</sub>(<i>i</i> → <i>j</i>) + "
                "<i>κ</i> · max(0, <i>e</i>(<i>s<sub>j</sub></i><sup>dir</sup>) − 1) · clamp(<i>L<sub>j</sub></i> / 100 m, 0.2, 3.0)",
            ],
            "(Eq. 9–11)",
            "elevation samples are interpolated at every segment endpoint via inverse-distance-squared weighting "
            "inside a 100 m spatial grid (exact match &lt;0.5 m, search radius 150 m). Entering segment <i>j</i> at "
            "end 0 traverses <b>p</b><sub>0</sub> → <b>p</b><sub><i>m</i></sub> with signed fractional grade "
            "<i>s<sub>j</sub></i><sup>dir</sup> = (<i>z</i><sub>1</sub> − <i>z</i><sub>0</sub>)/<i>L<sub>j</sub></i>, "
            "whereas entering at end 1 negates the grade—making the transition graph strictly <i>directed and "
            "asymmetric</i>. Parameter <i>κ</i> ∈ [0, 5] (default 1.0) controls slope-to-turn blend strength: a 100 m "
            "+15% climb adds ≈0.69 right-angle turns (~62° equivalent turn), whereas descending −15% adds only "
            "≈0.19 turns. Unsigned average grade <code>slope_pct</code> = min(100|Δ<i>z</i>|/<i>L<sub>j</sub></i>, 60)% "
            "is exported as a dedicated GIS attribute whenever 3D slope is active (<b>Figure 3</b>)."
        )
    )
    story.append(
        KeepTogether(
            [
                Figure3Curves(content_w),
                Paragraph(
                    mxml(
                        "<b>Figure 3.</b> Core impedance functions in <i>StreetGraph</i> v1.4. <b>(A)</b> Waldo Tobler's "
                        "(1993) asymmetric hiking velocity <i>v</i>(<i>s</i>) peaking at 6.0 km/h on a −5% grade and the "
                        "resulting directed slope penalty (in right-angle turn units per 100 m segment). <b>(B)</b> Exact "
                        "continuous IEEE-754 angular deflection cost <i>c</i><sub>ang</sub> = <i>θ</i>/90° across "
                        "[0°, 180°] without discrete angular quantisation."
                    ),
                    styles["fig_cap"],
                ),
            ]
        )
    )

    story.append(Paragraph("4.5 Normalised Indices and Horvitz–Thompson Buffer Sampling (S7)", styles["h2"]))
    story.append(
        make_callout(
            styles,
            content_w,
            "IN PLAIN ENGLISH — WHAT NACH AND NAIN ACTUALLY TELL YOU ON THE MAP",
            "Raw street tallies depend heavily on how big a city is: a quiet street in Tokyo has higher raw "
            "counts than the main avenue of a small town. Normalisation solves this so a 1.35 NACH street means "
            "the same thing everywhere on Earth. Think of NAIN (Integration) as 'to-movement': how easy a street "
            "is to reach from everywhere else (the natural civic heart). Think of NACH (Choice) as 'through-"
            "movement': how likely people are to pass along that street on their way somewhere else (natural "
            "retail and transit spines). Streets coloured red in both NAIN and NACH form the city's living "
            "foreground network.",
        )
    )
    story.append(
        Paragraph(
            mxml(
                "Raw angular Choice and Total Depth grow rapidly with network size <i>n</i> and radius <i>r</i>. "
                "To enable cross-scale and cross-city interpretation, Stage S7 computes Normalised Angular Choice "
                "(NACH) and Normalised Angular Integration (NAIN) following Hillier, Yang, and Turner (2012, "
                "Appendix 2, Equations 2–3), while transparently exporting two companion NAIN conventions found across "
                "the published literature:"
            ),
            styles["body"],
        )
    )
    story.append(
        make_eq_box(
            styles,
            content_w,
            [
                "NACH<sub><i>r</i></sub>(<i>s</i>) = ln(CH<sub><i>r</i></sub>(<i>s</i>) + 1) / ln(TD<sub><i>r</i></sub>(<i>s</i>) + 3)",
                "NAIN<sub><i>r</i></sub>(<i>s</i>) = (NC<sub><i>r</i></sub>(<i>s</i>) + 2)<sup>1.2</sup> / TD<sub><i>r</i></sub>(<i>s</i>)   "
                "(undefined where TD<sub><i>r</i></sub> ≤ 0)",
                "Companion columns:   NAIN_tk<sub><i>r</i></sub> = NC<sub><i>r</i></sub><sup>1.2</sup> / (TD<sub><i>r</i></sub> + 2),     "
                "NAIN_mt<sub><i>r</i></sub> = NC<sub><i>r</i></sub><sup>1.2</sup> / TD<sub><i>r</i></sub>",
            ],
            "(Eq. 12–14)",
            "segments reaching zero external nodes (TD<sub><i>r</i></sub> ≤ 0) are explicitly rendered as a neutral "
            "grey <i>no-value</i> class and written as empty/null cells rather than artificial zeros. Every map and "
            "QGIS style classifies in-study segments into 7 quantile bands (violet to signal red) so the buffer rim "
            "inherits the exact interior breaks without distorting the foreground scale."
        )
    )
    story.append(
        Paragraph(
            mxml(
                "On metropolitan networks exceeding 150,000 segments where exhaustive global <i>R<sub>n</sub></i> "
                "traversal takes hours on a handheld device, <i>StreetGraph</i> offers opt-in <b>Horvitz–Thompson "
                "buffer-origin sampling</b>. Every in-study segment runs with unit weight (so NC and TD remain 100% "
                "exact for every reported study street), while a seeded SplitMix64 fraction <i>p</i> ∈ (0, 1) of "
                "outer buffer origins is traversed and weighted by the realised reciprocal <i>N</i><sub>buf</sub> / "
                "<i>n</i><sub>taken</sub>—yielding an unbiased estimator of Choice whose sampling fraction and seed "
                "are stamped prominently on every screen, manifest, and PDF Atlas page."
            ),
            styles["body"],
        )
    )

    # ---- SECTION 5: INTERACTIVE DESIGN & VALIDATION EXTENSIONS ----
    story.append(
        Paragraph("5. Interactive Proposal Testing, CAD Ingestion, and Empirical Field Validation (v1.3a–v1.4a)", styles["h1"])
    )
    story.append(
        Paragraph(
            mxml(
                "Analysis produces its greatest architectural value when practitioners can test <i>what-if</i> "
                "interventions rapidly and calibrate model predictions against real pedestrian and vehicular counts "
                "on site. <b>Figure 4</b> summarises the coupled scenario-testing and empirical-validation loops "
                "introduced in v1.3a–v1.4a."
            ),
            styles["body"],
        )
    )
    story.append(
        KeepTogether(
            [
                Figure4DesignValidation(content_w),
                Paragraph(
                    mxml(
                        "<b>Figure 4.</b> <b>(A)</b> Counterfactual scenario workflow combining parcel clearing, multi-point "
                        "sketching or CAD/GIS import, and spatial-hash Before/After Delta mapping. <b>(B)</b> On-site timed "
                        "field gate counter computing live log-linear Pearson <i>R</i><sup>2</sup> and Spearman <i>ρ</i> "
                        "across all computed radii."
                    ),
                    styles["fig_cap"],
                ),
            ]
        )
    )

    story.append(Paragraph("5.1 Proposal Sanitiser (R-CLEAR / R-DRAW) and CAD/GIS Helmert Alignment", styles["h2"]))
    story.append(
        make_callout(
            styles,
            content_w,
            "IN PLAIN ENGLISH — SKETCHING OR DROPPING IN A MASTERPLAN WITHOUT GIS PREP",
            "In a studio charrette, nobody wants to spend three hours snapping lines in a desktop GIS just to "
            "test whether a new pedestrian bridge or cul-de-sac breakthrough helps a district. StreetGraph lets "
            "you erase old streets inside a redevelopment parcel with a quick polygon tap, sketch new streets "
            "directly on the map—or import a GeoJSON or AutoCAD DXF plan—and automatically cleans up tiny "
            "overshoots, splits every crossing into a live four-way intersection, and stitches your proposal "
            "seamlessly into the surrounding city.",
        )
    )
    story.append(
        Paragraph(
            mxml(
                "Every manual intervention is persisted as a declarative JSON edit in <code>edits.json</code> and "
                "replayed deterministically during Stage S4 before component finalisation, guaranteeing full "
                "reproducibility. Within the structural edit phase, <code>clear_polygon</code> (<code>R-CLEAR</code>) "
                "executes first—using ray-casting point-in-polygon tests to retire existing interior edges inside a "
                "redevelopment parcel while preserving surrounding boundary roads—followed by <code>draw_street</code> "
                "(<code>R-DRAW</code>). Each sketched or imported polyline passes through a deterministic "
                "<b>Proposal Sanitiser</b>: consecutive vertices closer than 0.5 m are deduplicated, stubs shorter "
                "than 1.0 m are dropped, every planar crossing against live level-0 network edges splits both the "
                "existing street and the proposal polyline into properly connected four-way intersections, and open "
                "endpoints snap to existing vertices or split host edges within a user-configurable tolerance "
                "(default 12 m, range 2–25 m)."
            ),
            styles["body"],
        )
    )
    story.append(
        Paragraph(
            mxml(
                "For masterplans authored in external GIS or CAD suites, <i>StreetGraph</i> provides a zero-dependency "
                "parser supporting <b>RFC 7946 GeoJSON</b> (<code>LineString</code>, <code>MultiLineString</code>, "
                "<code>Polygon</code>) and <b>ASCII DXF</b> (<code>LINE</code>, <code>LWPOLYLINE</code>, and "
                "<code>POLYLINE/VERTEX/SEQEND</code> entities grouped by DXF layer code <code>8</code>). Because "
                "architectural CAD drawings frequently reside in arbitrary local (0, 0) millimetres or feet rather "
                "than WGS 84, <i>StreetGraph</i> supports both unit-scaled pin placement with rotation and exact "
                "4-parameter <b>2D Helmert similarity alignment</b> from two control point pairs "
                "(<b>p</b><sub><i>A</i></sub>, <b>p</b><sub><i>B</i></sub>) ↦ (<b>q</b><sub><i>A</i></sub>, "
                "<b>q</b><sub><i>B</i></sub>):"
            ),
            styles["body"],
        )
    )
    story.append(
        make_eq_box(
            styles,
            content_w,
            [
                "<i>a</i> = (Δ<i>q<sub>x</sub></i> Δ<i>p<sub>x</sub></i> + Δ<i>q<sub>y</sub></i> Δ<i>p<sub>y</sub></i>) / (Δ<i>p<sub>x</sub></i><sup>2</sup> + Δ<i>p<sub>y</sub></i><sup>2</sup>),     "
                "<i>b</i> = (Δ<i>q<sub>y</sub></i> Δ<i>p<sub>x</sub></i> − Δ<i>q<sub>x</sub></i> Δ<i>p<sub>y</sub></i>) / (Δ<i>p<sub>x</sub></i><sup>2</sup> + Δ<i>p<sub>y</sub></i><sup>2</sup>)",
                "<i>x'</i> = <i>a</i>·<i>x</i> − <i>b</i>·<i>y</i> + <i>t<sub>x</sub></i>,       "
                "<i>y'</i> = <i>b</i>·<i>x</i> + <i>a</i>·<i>y</i> + <i>t<sub>y</sub></i>",
            ],
            "(Eq. 15–16)",
            "Δ<b>p</b> = <b>p</b><sub><i>B</i></sub> − <b>p</b><sub><i>A</i></sub>, Δ<b>q</b> = "
            "<b>q</b><sub><i>B</i></sub> − <b>q</b><sub><i>A</i></sub>, and translation (<i>t<sub>x</sub></i>, "
            "<i>t<sub>y</sub></i>) locks <b>p</b><sub><i>A</i></sub> ↦ <b>q</b><sub><i>A</i></sub> exactly while "
            "preserving true angles and uniform scale across the entire imported masterplan.",
        )
    )

    story.append(Paragraph("5.2 Before / After Spatial Delta Map Engine", styles["h2"]))
    story.append(
        make_callout(
            styles,
            content_w,
            "IN PLAIN ENGLISH — SEEING INSTANTLY WHO GAINS AND WHO GETS RELIEF",
            "Looking at a 'Before' rainbow map next to an 'After' rainbow map makes subtle spillover effects "
            "almost impossible to judge by eye. StreetGraph's Delta Map subtracts Before from After on every "
            "single street segment and repaints the city in plain visual language: quiet unchanged streets fade "
            "to neutral slate grey (±5%), streets gaining new footfall or traffic glow warm coral to red, "
            "congested streets receiving traffic relief cool into sky-to-royal blue, brand-new proposed streets "
            "shine gold, and cleared streets show crimson.",
        )
    )
    story.append(
        Paragraph(
            mxml(
                "Running a proposal as a <b>Test Alternate</b> clones the baseline study's cached OSM extract "
                "(requiring zero network re-download), appends the proposal edits into a linked sibling study folder "
                "(recording <code>baseline_study_id</code>), and executes the full engine. Because new intersections "
                "split existing baseline edges and change segment identifiers, <i>StreetGraph</i> compares Before "
                "versus After results through a <b>25 m spatial-hash geometric matcher</b>: baseline polylines are "
                "indexed at 20 m intervals; each Alternate segment matches the nearest Baseline candidate whose "
                "undirected chord bearing agrees within ≤15° and whose midpoint lies either within ≤5.0 m of the "
                "baseline midpoint or within ≤2.5 m perpendicular distance of a split parent polyline. Matched "
                "segments compute Δ = <i>v</i><sub>after</sub> − <i>v</i><sub>before</sub> and percentage change "
                "%Δ = 100·Δ / |<i>v</i><sub>before</sub>|, mapped onto a five-class diverging visual grammar: "
                "<b>Relief</b> (&lt;−5%, sky-to-royal blue), <b>Neutral</b> (±5%, slate grey), <b>Gain</b> "
                "(&gt;+5%, coral-to-signal red), <b>New Street</b> (unmatched Alternate, gold), and <b>Cleared/Closed</b> "
                "(unmatched Baseline, crimson), accompanied by Top-5 Gainers, Top-5 Relief, and full CSV/GeoJSON "
                "QGIS exports."
            ),
            styles["body"],
        )
    )

    story.append(Paragraph("5.3 On-Site Field Gate Counter and Empirical Correlation Statistics", styles["h2"]))
    story.append(
        make_callout(
            styles,
            content_w,
            "IN PLAIN ENGLISH — PROVING THE MODEL ON THE SIDEWALK IN 30 MINUTES",
            "A map is a hypothesis until you check it against real shoes on the pavement. Stand on six to ten "
            "streets across your site (a mix of busy avenues and quiet side lanes), tap the built-in Field Gate "
            "Counter for two or five minutes per street, and StreetGraph automatically converts your counts into "
            "hourly rates and tests them against every radius it computed. If R800 NACH shows R² = 0.68 while "
            "R5000 shows R² = 0.21, you now have hard empirical proof that your district is driven by local "
            "10-minute walking movement rather than long-distance pass-through traffic.",
        )
    )
    story.append(
        Paragraph(
            mxml(
                "To close the loop between theoretical centrality and observed urban life, <i>StreetGraph</i> embeds "
                "a timed sidewalk gate counter directly on the Results map. Analysts tap any street segment, record "
                "pedestrian, cyclist, and vehicle tallies over a 2-, 5-, or 10-minute period tagged by time of day, "
                "and persist records locally in <code>gate_counts.json</code>. Each observation normalises to an "
                "hourly movement rate <i>R</i><sub>hr,<i>i</i></sub> = 3600 · <i>C<sub>i</sub></i> / "
                "<i>T<sub>i</sub></i> and correlates against every computed measure <i>x<sub>i</sub></i> across all "
                "radii using two complementary public statistical tests:"
            ),
            styles["body"],
        )
    )
    story.append(
        make_eq_box(
            styles,
            content_w,
            [
                "<i>y<sub>i</sub></i> = log<sub>10</sub>(<i>R</i><sub>hr,<i>i</i></sub> + 1),       "
                "<i>r</i> = ∑(<i>x<sub>i</sub></i> − <i>μ<sub>x</sub></i>)(<i>y<sub>i</sub></i> − <i>μ<sub>y</sub></i>) / "
                "√[∑(<i>x<sub>i</sub></i> − <i>μ<sub>x</sub></i>)<sup>2</sup> ∑(<i>y<sub>i</sub></i> − <i>μ<sub>y</sub></i>)<sup>2</sup>],       "
                "<i>R</i><sup>2</sup> = <i>r</i><sup>2</sup>",
                "<i>ρ</i> = Pearson(midrank(<i>x</i>), midrank(<i>y</i>))   (Spearman 1904 with exact average-rank tie handling)",
            ],
            "(Eq. 17–18)",
            "logarithmic transformation reflects the well-established power-law relationship between angular "
            "centrality and observed pedestrian volumes (Hillier &amp; Iida, 2005), while Spearman <i>ρ</i> "
            "evaluates non-parametric rank monotonicity robust to outliers. The interface plots an OLS regression "
            "scatter chart and automatically ranks every measure and radius to reveal which spatial scale best "
            "explains local movement on the ground.",
        )
    )

    # ---- SECTION 6: SYSTEMS ARCHITECTURE & VERIFICATION ----
    story.append(
        Paragraph("6. Cross-Platform Systems Architecture, Numerical Verification, and Reproducibility", styles["h1"])
    )
    story.append(Paragraph("6.1 Single Clean-Room Rust Core and Frozen 9-Symbol C ABI", styles["h2"]))
    story.append(
        Paragraph(
            mxml(
                "All topological cleaning, spatial projection, shortest-path search, Brandes accumulation, and "
                "streaming tabular export reside in a single pure-Rust workspace (<code>core/ss-core</code> and "
                "<code>core/ss-ffi</code>) compiled natively for five operating systems: Apple Silicon + Intel "
                "universal macOS (<code>.dylib</code>, Developer ID signed and notarized), iOS/iPadOS "
                "(<code>.a</code> static library linked via explicit linker export list), Android "
                "(<code>arm64-v8a</code>, <code>armeabi-v7a</code>, <code>x86_64</code> <code>.so</code> via "
                "<code>cargo-ndk</code>), Linux x64 (Ubuntu 22.04 glibc baseline supporting Ubuntu and Arch/Omarchy), "
                "and Windows x64 (<code>.dll</code>). Across all five targets, the Flutter UI calls the exact same "
                "<b>nine C ABI entry points</b> (<code>ss_run_study</code>, <code>ss_stage_load</code>, "
                "<code>ss_stage_clean</code>, <code>ss_stage_analyze</code>, <code>ss_stage_analyze_chunk</code>, "
                "<code>ss_stage_normalize</code>, <code>ss_stage_free</code>, <code>ss_route</code>, and "
                "<code>ss_free_string</code>), with Rust <code>catch_unwind</code> trapping any unexpected panic into "
                "structured JSON error payloads. Passing v1.3–v1.4 parameters inside the versioned JSON configuration "
                "contract keeps the 9-symbol ABI ship gate permanently intact."
            ),
            styles["body"],
        )
    )

    story.append(Paragraph("6.2 Memory-Bounded Mobile Execution, SSC3 Checkpoints, and SSRB Sidecars", styles["h2"]))
    story.append(
        make_callout(
            styles,
            content_w,
            "IN PLAIN ENGLISH — HOW A PHONE RUNS A 200,000-STREET METROPOLIS WITHOUT CRASHING",
            "Desktop software expects 32 GB of RAM and assumes you never close the lid. Phones and tablets "
            "aggressively terminate apps that spike memory or sit in the background. StreetGraph therefore "
            "streams city maps straight from disk instead of holding two copies in memory, budgets its worker "
            "threads to your device's free RAM, saves cryptographically fingerprinted checkpoints every few "
            "seconds so an interrupted run resumes exactly where it stopped, and writes compact binary sidecars "
            "so reopening a massive metropolitan study takes about one second.",
        )
    )
    story.append(
        Paragraph(
            mxml(
                "Metropolitan street networks routinely exceed 200,000 segments. To run reliably within iOS Jetsam "
                "and Android memory limits without server offloading, <i>StreetGraph</i> incorporates five systems "
                "safeguards: (1) <b>Streaming OSM ingestion</b>—ways are parsed directly from disk in two lightweight "
                "passes so the raw JSON never coexists in RAM beside the constructed graph; (2) <b>Leased worker "
                "pools &amp; radius batching</b>—analysis memory scales strictly as O(<i>T</i> · |<i>R</i><sub>pass</sub>| "
                "· <i>n</i>) rather than with Rayon work-stealing depth, automatically tuned to free device RAM; "
                "(3) <b>Fingerprinted SSC3 checkpoints</b>—chunked traversal flushes an atomic binary accumulator "
                "stamped with radii, origin weights, and a 64-bit SplitMix64 <code>graph_fp</code> hashing geometry, "
                "directed turn/slope costs, and segment weights, preventing stale checkpoints from ever contaminating "
                "modified networks; (4) <b>Columnar SSRB binary sidecars</b>—finished results store measures in flat "
                "little-endian <code>Float64List</code> arrays that reopen 200,000+ segment studies in ~1 second "
                "without JSON decoding spikes; and (5) <b>1 MiB BufWriter streaming exports</b>—generating full "
                "CSV, WGS 84 GeoJSON, local-UTM QGIS 3.x <code>.qgs</code> projects with 7-class <code>.qml</code> "
                "styles, A4 landscape PDF Atlases, and self-contained <code>REPRODUCE.txt</code> audit scripts."
            ),
            styles["body"],
        )
    )

    story.append(Paragraph("6.3 Automated Verification Matrix and Cross-OS Numerical Parity", styles["h2"]))
    story.append(
        Paragraph(
            mxml(
                "Rather than relying on visual map inspection, every mathematical invariant and engineering safeguard "
                "in <i>StreetGraph</i> v1.4 is guarded by an automated test suite comprising <b>565 tests</b> "
                "(103 in <code>ss-core</code>, 14 in <code>ss-ffi</code>, and 448 in Flutter/Dart; 0 failures, "
                "0 static analyzer warnings) alongside continuous-integration cross-OS parity verification on GitHub "
                "Actions (<b>Table 2</b>)."
            ),
            styles["body"],
        )
    )

    story.extend(
        make_table(
            styles,
            ["Verification Layer", "Scope &amp; Test Count", "Mathematical / Engineering Property Proven", "Build 59 Status"],
            [
                [
                    "Rust Core Geometry &amp; Cleaning (<code>ss-core</code>)",
                    "72 unit &amp; integration tests",
                    "UTM projection round-trip worldwide, antimeridian continuity, RDP simplification, conservative cleaning, F1g shadow-footway pruning, orphan reconnection, plaza S1–S4 opening, motorway switch.",
                    "<b>PASS (72/72)</b>",
                ],
                [
                    "Continuous-Angle, Pareto &amp; Brandes (<code>ss-core</code>)",
                    "25 analytical &amp; solver tests",
                    "Continuous <i>θ</i>/90° costs (exact 180° = 2.0), line/square/grid symmetry, Pareto 4-segment detour at R500, >32-radius auto-batching, Horvitz–Thompson unbiasedness, weighted Brandes (200.0 vs 2.0), Tobler asymmetric bypass.",
                    "<b>PASS (25/25)</b>",
                ],
                [
                    "Proposal Sanitiser &amp; DXF Aligner (<code>ss-core</code>)",
                    "6 parser &amp; edit tests",
                    "<code>R-CLEAR</code> parcel isolation, <code>R-DRAW</code> planar 4-way crossing split, ASCII DXF <code>LINE</code>/<code>LWPOLYLINE</code> layer parsing, exact 2-point Helmert similarity alignment.",
                    "<b>PASS (6/6)</b>",
                ],
                [
                    "FFI C ABI, Checkpoints &amp; Streaming (<code>ss-ffi</code>)",
                    "14 FFI &amp; durability tests",
                    "Exact 9/9 exported symbols (arm64/x86_64/iOS/Android), panic trapping, SSC3 checkpoint mismatch refusal, arbitrary resume regrouping bit-exactness, add-radii union parity, streamed extract parity.",
                    "<b>PASS (14/14)</b>",
                ],
                [
                    "Flutter Engine, Delta, Gates, DEM &amp; UI",
                    "448 Dart unit &amp; widget tests",
                    "Spatial-hash Delta matching (including split-polyline fallback), Pearson <i>R</i><sup>2</sup> &amp; midrank Spearman <i>ρ</i>, GeoJSON/DXF import, Terrarium RGB decode, SSRB/QGIS/Atlas exports, responsive phone/tablet/desktop UI.",
                    "<b>PASS (448/448)</b>",
                ],
                [
                    "Cross-OS CI Numerical Parity",
                    "macOS, Ubuntu 22.04, Windows x64",
                    "Automated <code>ss-cli</code> runs over vehicular &amp; walkable fixtures comparing every CSV column across operating systems to ≤10<sup>−9</sup> tolerance.",
                    "<b>PASS (CI Green)</b>",
                ],
            ],
            [35 * mm, 29 * mm, 82 * mm, 28 * mm],
            caption="<b>Table 2.</b> Automated verification matrix for <i>StreetGraph</i> v1.4.0 (Build 59) spanning Rust core mathematics, FFI durability, Flutter client workflows, and cross-operating-system CI parity.",
        )
    )

    # ---- SECTION 7: PLAIN-ENGLISH PRACTITIONER DISCUSSION & BOUNDARIES ----
    story.append(
        Paragraph("7. Plain-English Practitioner Discussion, Boundaries, and Future Work", styles["h1"])
    )
    story.append(
        Paragraph("7.1 Plain-English Guide: Reading StreetGraph Outputs in Real Projects", styles["h2"])
    )
    story.append(
        Paragraph(
            mxml(
                "For architects, urban designers, real-estate strategists, and municipal planners who want to use "
                "<i>StreetGraph</i> rigorously without getting lost in graph-theory jargon, four practical habits "
                "unlock almost all of the engine's analytical power:"
            ),
            styles["body"],
        )
    )
    for tip in [
        "<b>Start Flat and Unweighted Before Turning on Research Options:</b> Run your first study with default "
        "settings (Weighting = <i>None</i>, 3D Slope = <i>OFF</i>, Curve Splitting = <i>OFF</i>). This reveals the "
        "pure underlying skeleton of the street grid—what the city's geometry naturally wants to do before land "
        "uses or hills intervene. Only after reading that baseline should you test a second run with 3D Slope or "
        "Transit/Anchor Weighting to see <i>how much</i> topography or major hubs bend that natural flow.",
        "<b>Match Your Radius to the Human Behaviour You Care About:</b> Do not read one single radius as 'the' "
        "truth of a city. Small radii (<code>R400</code>–<code>R800</code>, roughly a 5- to 10-minute walk) "
        "expose hidden neighbourhood high streets, local cafés, and micro-plazas; mid radii "
        "(<code>R1200</code>–<code>R2000</code>, 15- to 25-minute walk or short bike/jeepney ride) highlight "
        "district centres and school/market spines; large radii (<code>R5000</code>–<code>Rn</code>) reveal "
        "metropolitan vehicular arterials and cross-city corridors.",
        "<b>Read NAIN and NACH Together, Never in Isolation:</b> A street with high <code>NACH</code> (red) "
        "but modest <code>NAIN</code> (green/yellow) is a classic <i>pass-through connector</i>—great for "
        "convenience retail, transit stops, or signage, but less likely to feel like a lingering civic centre. "
        "A street scoring in the top band of <i>both</i> <code>NAIN</code> and <code>NACH</code> across multiple "
        "radii is a true multi-scale civic anchor where local neighbourhood life and city-wide movement overlap.",
        "<b>Test Interventions as Linked Alternates and Verify on the Street:</b> Whenever a client asks whether "
        "a new footbridge, gated-wall opening, or masterplan street grid is worth the capital cost, run it as a "
        "linked <b>Test Alternate</b> and inspect the <b>Delta Map</b>—checking both the Top-5 Gainers (where "
        "retail value and footfall surge) and the Top-5 Relief streets (where congestion eases or existing "
        "merchants may lose passers-by). Then spend 30 minutes on site with the <b>Field Gate Counter</b> across "
        "6–10 streets to confirm which radius achieves the highest empirical <i>R</i><sup>2</sup> and Spearman "
        "<i>ρ</i> before presenting recommendations to stakeholders.",
    ]:
        story.append(Paragraph(mxml("• " + tip), styles["bullet"]))

    story.extend(
        make_table(
            styles,
            ["StreetGraph Tool / Metric", "Plain-English Meaning", "When to Use It in Practice", "Healthy Reading / Watch-Out"],
            [
                [
                    "<b>NAIN</b> (Integration)",
                    "How easy a street is to <i>reach as a destination</i> with minimal turning.",
                    "Locating civic plazas, public facilities, anchors, and accessible residential hubs.",
                    "Top red bands = natural neighbourhood/city heart; grey = isolated/no reachable peers.",
                ],
                [
                    "<b>NACH</b> (Choice)",
                    "How likely people are to <i>pass through</i> a street on their way elsewhere.",
                    "Evaluating retail storefront exposure, high streets, transit corridors, and through-traffic.",
                    "Values &gt;1.3–1.4 signal strong continuous spines; compare R400/R800 vs R5000/Rn.",
                ],
                [
                    "<b>Foreground Filter</b> (Persistent)",
                    "Highlights streets that stay high-scoring at <i>every</i> scale simultaneously.",
                    "Separating timeless multi-scale city spines from single-radius quirks.",
                    "Persistent red web = structural backbone of the urban district.",
                ],
                [
                    "<b>Delta Map (Δ)</b> &amp; Proposal Studio",
                    "Exact street-by-street subtraction (After − Before) for sketched or CAD proposals.",
                    "Testing new bridges, parcel redevelopments, street closures, or opening gated walls.",
                    "Red &gt;+5% gain, Blue &lt;−5% relief, Slate ±5% unchanged, Gold = new street.",
                ],
                [
                    "<b>Field Gate Counter</b> (<i>R</i><sup>2</sup> &amp; <i>ρ</i>)",
                    "Checks how closely real pedestrian/car counts match the model's ranking.",
                    "Calibrating research papers, client feasibility reports, and selecting the best radius.",
                    "Record ≥6–10 diverse streets (busy + quiet); <i>R</i><sup>2</sup> &gt; 0.50 indicates strong local fit.",
                ],
                [
                    "<b>Brandes Weighting</b> (v1.4b)",
                    "Gives extra trip-making power to long blocks, transit stations, or custom hubs.",
                    "Modelling MRT-dominated districts, university campuses, or anchored masterplans.",
                    "Keep OFF for pure grid baselines; compare Weighted vs Unweighted to isolate hub pull.",
                ],
                [
                    "<b>Tobler 3D Slope</b> (v1.4b)",
                    "Penalises steep uphill climbs much more strongly than flat roads or gentle descents.",
                    "Hilly cities, hillside campuses, coastal escarpments, and pedestrian accessibility audits.",
                    "Inspect bridges/viaducts crossing deep valleys where bare-earth DEM dips underneath.",
                ],
            ],
            [33 * mm, 45 * mm, 48 * mm, 48 * mm],
            caption="<b>Table 3.</b> Plain-English practitioner's quick-reference guide linking <i>StreetGraph</i>'s formal metrics and v1.3–v1.4 tools to everyday urban design decisions.",
        )
    )

    story.append(Paragraph("7.2 Methodological Boundaries, Limitations, and Future Work", styles["h2"]))
    story.append(
        Paragraph(
            mxml(
                "A credible scientific instrument states clearly where its assumptions hold and where human judgement "
                "remains indispensable. Four boundaries govern <i>StreetGraph</i> v1.4:"
            ),
            styles["body"],
        )
    )
    for lim in [
        "<b>OpenStreetMap Completeness and Local Ground Truth:</b> Crowdsourced road and footway graphs vary in "
        "tagging completeness across neighbourhoods—particularly regarding private subdivision gates, informal "
        "footpaths, and unmarked pedestrian stairways. <i>StreetGraph</i> addresses this transparently via its "
        "cleaning audit log, manual Link/Unlink/Gate/Extend/Straighten replayable edits, and on-site Field Gate "
        "Counter rather than hiding data gaps.",
        "<b>DEM Resolution on Elevated Structures:</b> Public Mapzen Terrarium elevation tiles (~10–19 m horizontal "
        "spacing) represent bare-earth terrain rather than elevated viaduct decks or subterranean concourses. "
        "Bridge and tunnel segments crossing steep valleys should therefore be inspected when 3D Slope mode is "
        "active, and analysts can tune slope strength <i>κ</i> or keep 3D Slope off for flat-delta structural "
        "baselines.",
        "<b>2D Topological Planarity vs. Multi-Level Grade Separation:</b> While OSM <code>bridge</code>, "
        "<code>tunnel</code>, and <code>layer</code> tags prevent cross-level false welds during cleaning, "
        "complex multi-level indoor transit interchanges and subterranean mall concourses remain outside "
        "standard exterior street-centreline representation.",
        "<b>Future Directions:</b> Planned open-source extensions include optional direct OGC GeoPackage "
        "(<code>.gpkg</code>) spatial database export, GTFS-derived transit-frequency weighting presets for "
        "<code>WeightMode::Transit</code>, automated multi-scenario batch comparison tables, and coupling "
        "<i>StreetGraph</i>'s clean-room centrality outputs directly with building-level catchment and footfall "
        "models for integrated urban masterplanning.",
    ]:
        story.append(Paragraph(mxml("• " + lim), styles["bullet"]))

    story.append(Paragraph("8. Conclusion", styles["h1"]))
    story.append(
        Paragraph(
            mxml(
                "<i>StreetGraph</i> demonstrates that rigorous, reproducible continuous-angle street network analysis "
                "need not remain tied to fragile desktop GIS chains or opaque single-platform implementations. By "
                "grounding every algorithm cleanly in published mathematical foundations—continuous IEEE-754 angular "
                "deflection, lexicographic Pareto route-bounded search, dyadic-associative Brandes (2001) fractional "
                "and weighted betweenness, Hillier, Yang, and Turner (2012) normalisations, Tobler (1993) asymmetric "
                "3D slope impedance, Helmert CAD alignment, and Pearson/Spearman empirical gate validation—and "
                "delivering them from a single permissively licensed Rust core across five operating systems, "
                "<i>StreetGraph</i> establishes a transparent, verifiable technical foundation for everyday urban "
                "design, teaching, and empirical spatial research."
            ),
            styles["body"],
        )
    )

    # ---- REFERENCES ----
    story.append(Paragraph("References", styles["h1"]))
    refs = [
        "Brandes, U. (2001). A faster algorithm for betweenness centrality. <i>Journal of Mathematical Sociology</i>, 25(2), 163–177.",
        "Cooper, C. H. V. (2015). Spatial localization of closeness and betweenness measures: a self-contradictory but useful form of network analysis. <i>International Journal of Geographical Information Science</i>, 29(8), 1293–1309.",
        "Dijkstra, E. W. (1959). A note on two problems in connexion with graphs. <i>Numerische Mathematik</i>, 1(1), 269–271.",
        "Douglas, D. H., &amp; Peucker, T. K. (1973). Algorithms for the reduction of the number of points required to represent a digitized line or its caricature. <i>Cartographica</i>, 10(2), 112–122.",
        "Gil, J. (2017). Street network analysis edge effects: examining the sensitivity of centrality measures to boundary conditions. <i>Environment and Planning B: Urban Analytics and City Science</i>, 44(5), 819–836.",
        "Hansen, W. G. (1959). How accessibility shapes land use. <i>Journal of the American Institute of Planners</i>, 25(2), 73–76.",
        "Hillier, B., &amp; Hanson, J. (1984). <i>The Social Logic of Space</i>. Cambridge University Press.",
        "Hillier, B., Penn, A., Hanson, J., Grajewski, T., &amp; Xu, J. (1993). Natural movement: or, configuration and attraction in urban pedestrian movement. <i>Environment and Planning B: Planning and Design</i>, 20(1), 29–66.",
        "Hillier, B., &amp; Iida, S. (2005). Network and psychological effects in urban movement. In <i>Spatial Information Theory (COSIT 2005)</i>, LNCS 3693, pp. 475–490. Springer.",
        "Hillier, B., Yang, T., &amp; Turner, A. (2012). Normalising least angle choice in Depthmap and how it opens up new perspectives on the global and local analysis of city space. <i>Journal of Space Syntax</i>, 3(2), 155–193.",
        "IETF RFC 7946 (2016). <i>The GeoJSON Format</i>. Butler, H., Daly, M., Doyle, A., Gillies, S., Hagen, S., &amp; Schaub, T. Internet Engineering Task Force.",
        "Kolovou, I., Gil, J., Karimi, K., Law, S., &amp; Versluis, L. (2017). Road centre line simplification principles for angular segment analysis. In <i>Proceedings of the 11th International Space Syntax Symposium (SSS11)</i>, Lisbon.",
        "Mapzen / AWS Registry of Open Data (2017–2026). <i>Terrain Tiles — Terrarium RGB Elevation Specification</i>. Amazon Web Services Open Data.",
        "Pearson, K. (1895). Notes on regression and inheritance in the case of two parents. <i>Proceedings of the Royal Society of London</i>, 58, 240–242.",
        "Ramer, U. (1972). An iterative procedure for the polygonal approximation of plane curves. <i>Computer Graphics and Image Processing</i>, 1(3), 244–256.",
        "Shatu, F., Yigitcanlar, T., &amp; Bunker, J. (2019). Shortest path distance vs. least directional change: empirical testing of space syntax and geographic theories concerning pedestrian route choice behaviour. <i>Journal of Transport Geography</i>, 74, 37–45.",
        "Spearman, C. (1904). The proof and measurement of association between two things. <i>American Journal of Psychology</i>, 15(1), 72–101.",
        "Tobler, W. (1993). <i>Three Presentations on Geographical Analysis and Modeling: Non-Isotropic Geographic Modeling; Speculations on the Geometry of Geography; and Global Spatial Analysis</i>. Technical Report 93-1, National Center for Geographic Information and Analysis, UC Santa Barbara.",
        "Turner, A. (2007). From axial to road-centre lines: a new representation for space syntax and a new model of route choice for transport network analysis. <i>Environment and Planning B: Planning and Design</i>, 34(3), 539–555.",
    ]
    for r in refs:
        story.append(Paragraph(mxml(r), styles["ref"]))

    return story


def render_pdf(out_path):
    register_fonts()
    styles = build_styles()
    w, h = A4
    margin_x = 18 * mm
    content_w = w - 2 * margin_x

    # Pass 1 (in-memory) to determine exact page count for "Page X of Y"
    total_pages = [1]
    buf = io.BytesIO()
    on_first, on_later = make_page_callbacks(total_pages)

    def build_doc(target):
        doc = BaseDocTemplate(
            target,
            pagesize=A4,
            leftMargin=margin_x,
            rightMargin=margin_x,
            topMargin=18 * mm,
            bottomMargin=18 * mm,
            title="StreetGraph Technical & Methodological Paper (v1.4, Build 59)",
            author="Leandro Nicholas R. Poco",
        )
        frame_first = Frame(
            margin_x, 17.5 * mm, content_w, h - 31 * mm, id="first", topPadding=0, bottomPadding=0, leftPadding=0, rightPadding=0
        )
        frame_later = Frame(
            margin_x, 17.5 * mm, content_w, h - 35.5 * mm, id="later", topPadding=0, bottomPadding=0, leftPadding=0, rightPadding=0
        )
        doc.addPageTemplates(
            [
                PageTemplate(id="First", frames=[frame_first], onPage=on_first),
                PageTemplate(id="Later", frames=[frame_later], onPage=on_later),
            ]
        )
        story = [NextPageTemplate("Later")] + build_story(styles, content_w)
        doc.build(story)
        return doc.page

    total_pages[0] = build_doc(buf)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    on_first, on_later = make_page_callbacks(total_pages)
    build_doc(out_path)
    print(f"Wrote {out_path} ({total_pages[0]} pages, {os.path.getsize(out_path):,} bytes)")


if __name__ == "__main__":
    render_pdf(OUT_PDF)
