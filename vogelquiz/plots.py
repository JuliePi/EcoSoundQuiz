"""Matplotlib-Grafiken. Sie werden als PNG-Bytes zurückgegeben und direkt in
ft.Image(src=bytes) angezeigt – keine Zwischendateien im Projektordner mehr."""
import io

import matplotlib

matplotlib.use("Agg")  # kein eigenes Fenster, nur Bilder erzeugen

import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import seaborn as sns  # noqa: E402


def _to_png(fig, transparent=True) -> bytes:
    buf = io.BytesIO()
    fig.savefig(buf, format="png", transparent=transparent, dpi=200)
    plt.close(fig)  # wichtig, sonst sammeln sich Figuren im Speicher
    return buf.getvalue()


def confusion_matrix_png(matrix: pd.DataFrame, xlabel="Deine Antwort", ylabel="Richtige Art") -> bytes | None:
    """Diagonale (richtig) grün, Verwechslungen orange."""
    if matrix.empty:
        return None
    n = matrix.shape[0]
    diag_mask = np.eye(n, dtype=bool)
    norm = plt.Normalize(vmin=0, vmax=max(matrix.values.max(), 1))

    from . import ui   # Farben passend zu hell/dunkel
    bg, fg = ui.PLOT_BG, ("white" if ui.THEME == "dark" else "#1E2A23")
    fig, ax = plt.subplots(figsize=(10, 8))
    fig.patch.set_facecolor(bg)
    ax.set_facecolor(bg)
    ax.xaxis.tick_top()
    ax.xaxis.set_label_position("top")

    sns.heatmap(matrix, mask=~diag_mask, cmap=sns.light_palette("#5cb85c", as_cmap=True),
                annot=True, cbar=False, linewidths=0, ax=ax, norm=norm, square=True)
    sns.heatmap(matrix, mask=diag_mask, cmap=sns.light_palette("#f0ad4e", as_cmap=True),
                annot=True, cbar=False, linewidths=0, ax=ax, norm=norm, square=True)

    ax.set_xlabel(xlabel, fontsize=18, labelpad=10, color=fg)
    ax.set_ylabel(ylabel, fontsize=18, labelpad=10, color=fg)
    ax.tick_params(colors=fg)
    plt.setp(ax.get_xticklabels(), rotation=45, ha="left", fontsize=11, color=fg)
    plt.setp(ax.get_yticklabels(), rotation=0, fontsize=11, color=fg)
    fig.tight_layout(pad=2)
    return _to_png(fig)


def cumulative_accuracy_png(df: pd.DataFrame, title="", xlabel="Session", ylabel="%") -> bytes | None:
    if df.empty:
        return None
    fig, ax = plt.subplots(figsize=(10, 6))
    ax.plot(df["session_id"], df["accuracy"], marker="o", linestyle="-", color="green")
    ax.set_xlabel(xlabel)
    ax.set_ylabel(ylabel)
    ax.set_title(title)
    ax.set_ylim(0, 100)
    ax.grid(True)
    return _to_png(fig, transparent=False)
