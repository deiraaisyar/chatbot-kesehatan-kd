"""Paper color palette. One color = one meaning, in charts and diagrams alike.

Same values as colors.tex. Always pair color with a label, marker or line
style, because print is often grayscale and some warm hues are pale on white.

    from palette import apply_style, DISEASE, MODEL, STATUS
    apply_style()
    ax.plot(x, y, **DISEASE["hypertension"])
"""

INK, INK_SOFT, GRID, BASELINE = "#1B1F24", "#5A626E", "#E3E6EA", "#8A8F98"

# Each entry carries color + a secondary encoding (marker, line style).
DISEASE = {
    "hypertension": dict(color="#257DE0", marker="o", linestyle="-", label="Hypertension"),
    "diabetes": dict(color="#F47230", marker="s", linestyle="--", label="Diabetes"),
    "cholesterol": dict(color="#00B894", marker="^", linestyle=":", label="High cholesterol"),
}
MODEL = {
    "student_0.5b": dict(color="#EE7FAC", marker="o", linestyle="-", label="Student 0.5B"),
    "student_1.5b": dict(color="#6A4CE2", marker="s", linestyle="--", label="Student 1.5B"),
    "teacher_14b": dict(color="#F2A600", marker="^", linestyle=":", label="Teacher 14B"),
    "baseline": dict(color=BASELINE, marker="x", linestyle="-.", label="Before fine-tuning"),
}
STATUS = {"low": "#0AAC23", "moderate": "#FBB315", "high": "#DC3C3D"}  # also pass / fail

SEQUENTIAL = ["#CCE3FD", "#84B9F3", "#338CED", "#1B64BE", "#0E3D7E"]  # magnitude, light to dark
DIVERGING = ["#EC4647", "#EFEFEF", "#257DE0"]                          # negative, zero, positive

# Diagram stage boxes (fill, stroke). Diagrams only, never data series.
STAGE = {
    "data": ("#FBD9F3", "#B0368F"), "model": ("#DAE8FC", "#1F3FA8"),
    "llm": ("#FFE7B3", "#C98A16"), "rule": ("#E2F0D9", "#4D7F26"),
    "output": ("#CDEDEA", "#2E8C86"), "chat": ("#EDEFF3", "#5A626E"),
    "reject": ("#FDECEC", "#C9302C"),
}


def apply_style():
    """Set matplotlib defaults: thin marks, light grid, ink text, white surface."""
    import matplotlib as mpl
    mpl.rcParams.update({
        "figure.facecolor": "white", "axes.facecolor": "white", "savefig.facecolor": "white",
        "text.color": INK, "axes.labelcolor": INK, "xtick.color": INK_SOFT, "ytick.color": INK_SOFT,
        "axes.edgecolor": GRID, "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8,
        "axes.axisbelow": True, "axes.spines.top": False, "axes.spines.right": False,
        "lines.linewidth": 2, "lines.markersize": 7, "legend.frameon": False,
        "font.size": 9, "figure.dpi": 150, "savefig.dpi": 300, "savefig.bbox": "tight",
    })
