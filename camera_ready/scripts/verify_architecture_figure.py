"""Mechanical acceptance checks for the C029 architecture figure."""
from pathlib import Path

from PIL import Image, ImageOps, ImageStat
from pypdf import PdfReader


ROOT = Path(__file__).resolve().parents[2]
PDF = ROOT / "llncs_submit" / "figures" / "image1.pdf"
PNG = ROOT / "llncs_submit" / "figures" / "image1.png"
SVG = ROOT / "camera_ready" / "figure_design" / "C029" / "figure1_ai_paper_style.svg"
TEX = ROOT / "llncs_submit" / "main.tex"
GENERATOR = ROOT / "camera_ready" / "scripts" / "generate_architecture_figure.py"


def embedded_font(font_ref) -> bool:
    font = font_ref.get_object()
    descendants = font.get("/DescendantFonts") or []
    descriptors = []
    direct = font.get("/FontDescriptor")
    if direct:
        descriptors.append(direct.get_object())
    descriptors.extend(
        desc.get_object().get("/FontDescriptor").get_object()
        for desc in descendants
        if desc.get_object().get("/FontDescriptor")
    )
    return any(
        any(key in descriptor for key in ("/FontFile", "/FontFile2", "/FontFile3"))
        for descriptor in descriptors
    )


def main() -> None:
    for artifact in (PDF, PNG, SVG, TEX, GENERATOR):
        assert artifact.is_file() and artifact.stat().st_size > 0, f"missing artifact: {artifact}"

    reader = PdfReader(str(PDF))
    assert len(reader.pages) == 1, "figure PDF must have one page"
    page = reader.pages[0]
    assert abs(float(page.mediabox.width) - 345.6) < 0.05, "figure width is not 4.8 in"
    assert abs(float(page.mediabox.height) - 168.48) < 0.05, "unexpected figure height"
    assert len(page.images) == 0, "authoritative PDF must remain vector-only"

    fonts = page["/Resources"].get("/Font") or {}
    assert fonts and all(embedded_font(ref) for ref in fonts.values()), "all figure fonts must be embedded"

    extracted = page.extract_text() or ""
    for phrase in (
        "PRIMARY PATH-RANKING EXPERIMENT",
        "Intent & policy",
        "Text-to-SPL",
        "Candidate graph",
        "Path ranking",
        "AUXILIARY",
        "FIXED INPUT",
        "EVALUATED",
        "Preconstructed",
        "dependency graph",
        "Frozen-score",
        "top-1 path",
    ):
        assert phrase in extracted, f"missing PDF label: {phrase}"

    with Image.open(PNG) as image:
        assert image.size == (1440, 702), f"unexpected PNG size: {image.size}"
        dpi = image.info.get("dpi", (0, 0))
        assert min(dpi) >= 299.0, f"PNG DPI too low: {dpi}"
        grayscale = ImageOps.grayscale(image)
        extrema = ImageStat.Stat(grayscale).extrema[0]
        assert extrema[1] - extrema[0] >= 170, f"insufficient grayscale contrast: {extrema}"

    tex = TEX.read_text(encoding="utf-8")
    assert r"\includegraphics[width=\textwidth]{figures/image1.pdf}" in tex

    source = GENERATOR.read_text(encoding="utf-8")
    for phrase in (
        "FRONT-END",
        "CONTEXT",
        "AUXILIARY",
        "FIXED INPUT",
        "EVALUATED",
        "svg.hashsalt",
    ):
        assert phrase in source, f"generator contract missing: {phrase}"

    print("FIGURE_ACCEPTANCE=PASS")
    print("PDF_VECTOR_ONLY=PASS")
    print("FONTS_EMBEDDED=PASS")
    print("PNG_300_DPI=PASS")
    print("GRAYSCALE_CONTRAST=PASS")
    print("LATEX_BINDING=PASS")


if __name__ == "__main__":
    main()
