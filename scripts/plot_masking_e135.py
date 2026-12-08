"""Regenerate the E135 figure from saved source counts; no audio or model I/O."""
import csv
import io
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
os.environ.setdefault("MPLCONFIGDIR", str(ROOT / ".runtime/matplotlib"))
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

DATA = ROOT / "research/data/masking-e135"


def main():
    with (DATA / "group-crossings.csv").open(newline="") as f:
        groups = list(csv.DictReader(f))
    plt.rcParams.update({"svg.hashsalt":"SemanticSirenLab-E135", "svg.fonttype":"none",
                         "font.family":"DejaVu Sans", "font.size":10})
    fig, axes = plt.subplots(2, 2, figsize=(9.2, 6.9), sharex=True, sharey=True)
    fig.subplots_adjust(left=.10,right=.96,top=.82,bottom=.22,hspace=.30,wspace=.16)
    for row, (model, title) in enumerate((("yamnet","YAMNet"),("mn04","EfficientAT MN04"))):
        for col,(target, label) in enumerate((("car_horn","Car horn"),("siren","Siren"))):
            ax = axes[row,col]
            selected = [r for r in groups if r["model"] == model and r["target"] == target]
            ax.axhline(int(selected[0]["clean"]),color="#666666",lw=1.4,ls="--",label="Source alone")
            for background, desc, color, marker in (("city","Street","#096C94","o"),("crowd","Crowd","#9D4C0D","s")):
                part = sorted((r for r in selected if r["background"] == background),key=lambda r:int(r["ratio_db"]))
                ax.plot([int(r["ratio_db"]) for r in part],[int(r["mixed"]) for r in part],
                        color=color, marker=marker, ms=6, label=desc, lw=1.8,
                        markerfacecolor="white" if background == "crowd" else color)
            ax.set(title=title+"  /  "+label, xlim=(-7,17), ylim=(-.45,8.45),
                   xticks=[-5,5,15],yticks=[0,2,4,6,8])
            ax.grid(axis="y",color="#dddddd",lw=.6)
            ax.spines[["right","top"]].set_visible(False)
            if row == 1:
                ax.set_xlabel("Clip / background RMS ratio (dB)")
            if col == 0:
                ax.set_ylabel("Sources crossing (of 8)")
    handles,labels = axes[0,0].get_legend_handles_labels()
    fig.legend(handles,labels,loc="upper center",ncol=3,frameon=False,bbox_to_anchor=(.5,.928))
    fig.suptitle("Warning-score crossings in two recorded backgrounds",fontsize=17,x=.5,y=.98)
    fig.text(.1,.10,"Each panel uses the same eight source IDs at every ratio. Threshold 0.20; 975 ms window, 480 ms hop.",fontsize=9)
    fig.text(.1,.065,"Published clip labels; event onsets and background target absence were not independently annotated.",fontsize=9)
    output = io.BytesIO()
    fig.savefig(output,format="svg",metadata={"Date":None})
    plt.close(fig)
    path = DATA / "clip-background-crossings.svg"
    data = output.getvalue()
    if path.exists() and path.read_bytes() != data:
        raise ValueError("Existing figure differs; retain historical output")
    if not path.exists():
        with path.open("xb") as f:
            f.write(data)


if __name__ == "__main__":
    main()
