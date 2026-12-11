"""Plot retrieval quality per mode from results/eval_*.json.

    python scripts/make_plots.py
"""
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

SERIES = ["#257de0", "#f47230", "#00b894"]


def main():
    for path in sorted(Path("results").glob("eval_*.json")):
        rep = json.loads(path.read_text())
        modes = list(rep["retrieval"])
        metrics = ["hit@1", "hit@3", "mrr@10"]
        x = np.arange(len(metrics))
        w = 0.26
        fig, ax = plt.subplots(figsize=(7, 3.8))
        for i, (mode, color) in enumerate(zip(modes, SERIES)):
            vals = [100 * rep["retrieval"][mode][m] for m in metrics]
            bars = ax.bar(x + (i - 1) * w, vals, w - 0.03, color=color, label=mode)
            for b, v in zip(bars, vals):
                ax.text(b.get_x() + b.get_width() / 2, v + 1, f"{v:.0f}", ha="center", fontsize=8, color="#191919")
        ax.set_xticks(x, ["Hit@1", "Hit@3", "MRR@10"])
        ax.set_ylim(0, 110)
        ax.set_ylabel("score (%)", color="#666666")
        ax.set_title(f"Retrieval quality, {rep['retrieval']['bm25']['n_questions']} questions, "
                     f"embedder = {rep['embedder']}", fontsize=10)
        for s in ("top", "right"):
            ax.spines[s].set_visible(False)
        ax.grid(axis="y", color="#e6e6e6")
        ax.set_axisbelow(True)
        ax.legend(frameon=False, ncol=3, loc="upper center", bbox_to_anchor=(0.5, -0.1))
        fig.tight_layout()
        out = path.with_name(path.stem.replace("eval_", "retrieval_") + ".png")
        fig.savefig(out, dpi=160)
        plt.close(fig)
        print("wrote", out)


if __name__ == "__main__":
    main()
