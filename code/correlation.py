"""Correlate local tracking J with per-frame scene and motion measurements."""

import csv
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np


ROOT = Path(__file__).resolve().parents[1]
METHODS = ("copy", "flow", "flow_grabcut", "sam2")
METHOD_LABELS = {
    "copy": "Copy",
    "flow": "Flow Only",
    "flow_grabcut": "Flow + GrabCut",
    "sam2": "SAM 2",
}
METHOD_COLORS = {
    "copy": "#9e9e9e",
    "flow": "#257de0",
    "flow_grabcut": "#f47230",
    "sam2": "#00b894",
}
VIDEOS = ("C", "V1", "V2", "V3")
VIDEO_COLORS = {
    "C": "#4c78a8",
    "V1": "#f58518",
    "V2": "#e45756",
    "V3": "#72b7b2",
}
MEASUREMENTS = (
    ("brightness", "Brightness"),
    ("color_dist", "Person-background colour distance"),
    ("speed", "Person speed (px/frame)"),
    ("flow_mag_person", "Flow magnitude on person (px/frame)"),
)


def _read_csv(path: Path) -> list[dict[str, str]]:
    if not path.is_file():
        raise FileNotFoundError(f"Required input CSV is missing: {path}")
    with path.open(newline="", encoding="utf-8-sig") as file:
        return list(csv.DictReader(file))


def _average_ranks(values: np.ndarray) -> np.ndarray:
    order = np.argsort(values, kind="mergesort")
    ranks = np.empty(values.size, dtype=np.float64)
    start = 0
    while start < values.size:
        end = start + 1
        while end < values.size and values[order[end]] == values[order[start]]:
            end += 1
        average_rank = ((start + 1) + end) / 2.0
        ranks[order[start:end]] = average_rank
        start = end
    return ranks


def _spearman(x_values: list[float], y_values: list[float]) -> float | None:
    if len(x_values) != len(y_values) or not x_values:
        return None
    x_ranks = _average_ranks(np.asarray(x_values, dtype=np.float64))
    y_ranks = _average_ranks(np.asarray(y_values, dtype=np.float64))
    if np.ptp(x_ranks) == 0 or np.ptp(y_ranks) == 0:
        return None
    return float(np.corrcoef(x_ranks, y_ranks)[0, 1])


def _load_joined_rows() -> dict[str, list[dict[str, float | int | str]]]:
    measurements = {
        (row["video"], int(row["frame"])): row
        for row in _read_csv(ROOT / "results" / "measurements.csv")
    }
    flow_magnitudes = {
        (row["video"], int(row["frame"])): row
        for row in _read_csv(ROOT / "results" / "flow_magnitude.csv")
    }
    joined: dict[str, list[dict[str, float | int | str]]] = {}

    for method in METHODS:
        score_rows = _read_csv(ROOT / "results" / method / "scores.csv")
        local_rows = [
            row for row in score_rows
            if row["mode"] == "reinit"
        ]
        entries: list[dict[str, float | int | str]] = []
        seen: set[tuple[str, int]] = set()
        for row in local_rows:
            video = row["video"]
            frame = int(row["frame"])
            key = (video, frame)
            if video not in VIDEOS:
                raise ValueError(f"Unexpected video in {method} scores: {video}")
            if key in seen:
                raise ValueError(f"Duplicate local-J score for {method} at {key}")
            seen.add(key)
            if key not in measurements or key not in flow_magnitudes:
                raise ValueError(f"Missing per-frame measurement for {video} frame {frame}")

            measured = measurements[key]
            magnitude = flow_magnitudes[key]
            entry: dict[str, float | int | str] = {
                "video": video,
                "frame": frame,
                "J": float(row["J"]),
                "brightness": float(measured["brightness"]),
                "color_dist": float(measured["color_dist"]),
                "speed": float(measured["speed"]),
                "flow_mag_person": float(magnitude["flow_mag_person"]),
            }
            entries.append(entry)

        if not entries:
            raise ValueError(f"No re-initialisation scores found for {method}")
        joined[method] = sorted(entries, key=lambda item: (VIDEOS.index(str(item["video"])), int(item["frame"])))

    return joined


def _correlation_rows(
    joined: dict[str, list[dict[str, float | int | str]]],
) -> list[dict[str, str | int | float]]:
    rows: list[dict[str, str | int | float]] = []
    scopes: list[tuple[str, str | None]] = [("all", None)]
    scopes.extend((video, video) for video in VIDEOS)

    for method in METHODS:
        entries = joined[method]
        for scope, video_filter in scopes:
            scoped = [
                row for row in entries
                if video_filter is None or row["video"] == video_filter
            ]
            for variable, label in MEASUREMENTS:
                rho = _spearman(
                    [float(row[variable]) for row in scoped],
                    [float(row["J"]) for row in scoped],
                )
                strength = "undefined" if rho is None else ("weak" if abs(rho) < 0.3 else "not weak")
                output_row: dict[str, str | int | float] = {
                    "method": method,
                    "scope": scope,
                    "measurement": variable,
                    "label": label,
                    "n": len(scoped),
                    "spearman_rho": "" if rho is None else round(rho, 4),
                    "interpretation": strength,
                }
                rows.append(output_row)

    return rows


def _write_tables(rows: list[dict[str, str | int | float]]) -> None:
    output_dir = ROOT / "results" / "tables"
    output_dir.mkdir(parents=True, exist_ok=True)
    csv_path = output_dir / "correlation.csv"
    fields = ("method", "scope", "measurement", "label", "n", "spearman_rho", "interpretation")
    with csv_path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)

    md_path = output_dir / "correlation.md"
    with md_path.open("w", encoding="utf-8", newline="\n") as file:
        file.write(
            "Spearman rank correlations use local re-initialisation J. "
            "Weak means |ρ| < 0.3; global rows pool videos, so compare them "
            "with the per-video rows before interpreting a relationship.\n\n"
        )
        file.write("| Method | Scope | Measurement | Spearman ρ | n | Note |\n")
        file.write("|---|---|---|---:|---:|---|\n")
        for row in rows:
            rho = row["spearman_rho"]
            rho_text = "undefined" if rho == "" else f"{float(rho):.4f}"
            note = str(row["interpretation"])
            file.write(
                f"| {METHOD_LABELS[str(row['method'])]} | {row['scope']} | "
                f"{row['label']} | {rho_text} | {row['n']} | {note} |\n"
            )
    print(f"Wrote {len(rows)} correlations to {csv_path} and {md_path}")


def _plot_scatter(
    joined: dict[str, list[dict[str, float | int | str]]],
) -> None:
    figure, axes = plt.subplots(
        nrows=len(MEASUREMENTS),
        ncols=len(METHODS),
        figsize=(16, 12),
        sharey=True,
        constrained_layout=True,
    )
    for row_index, (variable, label) in enumerate(MEASUREMENTS):
        for column_index, method in enumerate(METHODS):
            axis = axes[row_index, column_index]
            for video in VIDEOS:
                selected = [entry for entry in joined[method] if entry["video"] == video]
                axis.scatter(
                    [float(entry[variable]) for entry in selected],
                    [float(entry["J"]) for entry in selected],
                    s=24,
                    alpha=0.8,
                    color=VIDEO_COLORS[video],
                    label=video if row_index == 0 and column_index == 0 else None,
                    edgecolors="none",
                )
            axis.set_ylim(-0.03, 1.03)
            axis.grid(True, alpha=0.25)
            if row_index == 0:
                axis.set_title(METHOD_LABELS[method], color=METHOD_COLORS[method])
            if column_index == 0:
                axis.set_ylabel("Local J")
            axis.set_xlabel(label)

    handles, labels = axes[0, 0].get_legend_handles_labels()
    figure.legend(
        handles,
        labels,
        title="Video",
        loc="upper center",
        bbox_to_anchor=(0.5, 1.1),
        ncol=4,
    )
    figure.suptitle("H8: local J versus per-frame measurements", fontsize=15, y=1.02)
    output_dir = ROOT / "figures"
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / "h8_scatter.png"
    figure.savefig(output_path, dpi=200, bbox_inches="tight")
    plt.close(figure)
    print(f"Wrote {output_path}")


def main() -> None:
    joined = _load_joined_rows()
    rows = _correlation_rows(joined)
    _write_tables(rows)
    _plot_scatter(joined)


if __name__ == "__main__":
    main()
