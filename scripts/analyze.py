"""Measure the two Apollo 16 flag salutes from the source MPEG in display order."""
import csv
import hashlib
import json
from itertools import product
from pathlib import Path
import subprocess

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image

from fetch_videos import ROOT, YOUNG_SHA

SOURCE = ROOT / "video/young-flag-salutes.mpg"
DATA = ROOT / "data"
FRAMES = ROOT / "frames"
FIGURES = ROOT / "diagrams"
# Interior airborne frames, an extended context window, and the pack's x-strip.
# Indices begin at the first decoded video frame. End frames are inclusive.
JUMPS = [(238, 270, 228, 280, 84, 96), (332, 361, 321, 372, 85, 97)]
COLORS = ["#126b80", "#954621"]


def decode():
    if hashlib.sha256(SOURCE.read_bytes()).hexdigest() != YOUNG_SHA:
        raise ValueError("Unexpected source MPEG. Restore it with scripts/fetch_videos.py.")
    probe = subprocess.check_output([
        "ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
        "stream=width,height:frame=best_effort_timestamp_time", "-of", "json", SOURCE])
    metadata = json.loads(probe)
    width = metadata["streams"][0]["width"]
    height = metadata["streams"][0]["height"]
    times = np.array([float(r["best_effort_timestamp_time"]) for r in metadata["frames"]])
    if not np.all(np.diff(times) > 0):
        raise ValueError("Expected increasing source presentation timestamps")
    # ffprobe and both decoder calls emit frames in presentation order.
    def pixels(fmt, channels):
        raw = subprocess.check_output(["ffmpeg", "-v", "error", "-i", SOURCE, "-map",
            "0:v:0", "-fps_mode", "passthrough", "-pix_fmt", fmt, "-f", "rawvideo", "-"])
        return np.frombuffer(raw, dtype=np.uint8).reshape(len(times), height, width, channels)
    return times - times[0], pixels("gray", 1)[..., 0], pixels("rgb24", 3)


def edge(profile, lo, hi, direction):
    """Subpixel row of a rising (+1) or falling (-1) brightness transition."""
    smooth = np.convolve(profile.astype(float), [.25, .5, .25], mode="same")
    slope = np.diff(smooth) * direction
    peak = lo + int(np.argmax(slope[lo:hi]))
    weights = np.maximum(slope[peak-2:peak+3], 0)
    if weights.sum() == 0:
        raise ValueError("No image edge in measurement strip")
    return float(np.average(np.arange(peak-2, peak+3) + .5, weights=weights))


def track(frame, left, right):
    profile = np.median(frame[:, left:right], axis=1)
    top = edge(profile, 12, 76, 1)
    base = edge(profile, round(top) + 52, round(top) + 75, -1)
    horizon = np.median([edge(frame[:, x], 84, 110, 1) for x in range(158, 199, 3)])
    return top, base, horizon


def fit(times, rows, scale):
    # Image rows increase down. Time centering keeps the coefficients well scaled.
    t0 = float(np.mean(times))
    a, b, c = np.polyfit(times - t0, rows, 2)
    predicted = np.polyval([a, b, c], times - t0)
    rms = np.sqrt(np.mean((rows - predicted)**2))
    return {"gravity_m_s2": float(2*a*scale), "accel_px_s2": float(2*a),
            "rms_px": float(rms), "apex_s": float(t0-b/(2*a)),
            "apex_row": float(c-b*b/(4*a))}


def write_csv(path, rows):
    with path.open("w", newline="") as dest:
        writer = csv.DictWriter(dest, fieldnames=rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def write_figures(rgb, calibrations, samples, results):
    plt.rcParams.update({"font.size": 11, "axes.spines.top": False, "axes.spines.right": False})
    fig, axs = plt.subplots(2, 2, figsize=(9, 6.6), layout="constrained")
    for i, (cal, rows, result) in enumerate(zip(calibrations, samples, results)):
        f = int(cal["reference_frame"])
        x = int(cal["x_px"])
        top = int(cal["plss_top_y_px"])
        base = int(cal["plss_base_y_px"])
        ax = axs[i, 0]
        ax.imshow(rgb[f], interpolation="nearest")
        ax.plot([x, x], [top, base], color="#3ce1d4", lw=2, marker="_", ms=10)
        ax.text(x+9, (top+base)/2, f"{base-top} px", color="white", fontsize=11,
                bbox=dict(facecolor="#153444", edgecolor="none", alpha=.88, pad=2))
        ax.set_title(f"Jump {i+1} scale · Frame {f}", loc="left")
        ax.set(xlim=(48, 158), ylim=(146, 38))
        ax.set_axis_off()
        ax = axs[i, 1]
        peak = min((r for r in rows if r["used"]), key=lambda r: abs(r["time_s"]-result["apex_s"]))
        f = peak["frame"]
        ax.imshow(rgb[f], interpolation="nearest")
        left, right = JUMPS[i][-2:]
        ax.plot([left, right-1], [peak["top_y_px"]]*2, color="#3ce1d4", lw=2)
        ax.plot([left, right-1], [peak["base_y_px"]]*2, color="#3ce1d4", lw=2)
        ax.scatter([(left+right-1)/2], [peak["mid_y_px"]], s=38, color="#ffaf45",
                   edgecolor="black", linewidth=.7)
        ax.set_title(f"Near apex · Frame {f}", loc="left")
        ax.set(xlim=(42, 160), ylim=(164, 8))
        ax.set_axis_off()
    fig.suptitle("Measuring Young’s backpack", fontsize=17)
    fig.savefig(FIGURES / "backpack-measurement.png", dpi=145)
    plt.close(fig)

    fig, axs = plt.subplots(1, 2, figsize=(10, 4.1), sharey=True, layout="constrained")
    for i, (ax, rows, res) in enumerate(zip(axs, samples, results)):
        selected = [r for r in rows if r["used"]]
        t = np.array([r["time_s"] for r in selected])
        h = np.array([(res["apex_row"]-r["corrected_y_px"])*res["scale_m_px"] for r in selected])
        x = np.linspace(t.min(), t.max(), 200)
        ax.plot(x, -.5*res["gravity_m_s2"]*(x-res["apex_s"])**2, color="#202d3a",
                lw=1.8, label="Quadratic fit")
        ax.scatter(t, h, s=20, alpha=.85, color=COLORS[i], label="Video frames", zorder=3)
        ax.grid(alpha=.18)
        ax.set(xlabel="Time from first video frame (s)", title=f"Jump {i+1}   ·   {res['gravity_m_s2']:.2f} m/s²")
    axs[0].set_ylabel("Height relative to fitted apex (m)")
    axs[0].legend(frameon=False, loc="lower center")
    fig.suptitle("Airborne motion during the two salutes", fontsize=16)
    fig.savefig(FIGURES / "jump-trajectories.png", dpi=150)
    plt.close(fig)


def main():
    for folder in [DATA, FRAMES, FIGURES]:
        folder.mkdir(exist_ok=True)
    times, gray, rgb = decode()
    with (DATA / "calibration.csv").open() as fp:
        calibrations = list(csv.DictReader(fp))
    all_samples, results, trials = [], [], []
    for j, (cal, (lo, hi, start, end, left, right)) in enumerate(zip(calibrations, JUMPS), 1):
        height = float(cal["plss_height_m"])
        span = int(cal["plss_base_y_px"]) - int(cal["plss_top_y_px"])
        scale = height / span
        samples = []
        for f in range(start, end+1):
            top, base, horizon = track(gray[f], left, right)
            mid = (top + base) / 2
            samples.append(dict(jump=j, frame=f, time_s=times[f], used=lo<=f<=hi,
                top_y_px=top, base_y_px=base, mid_y_px=mid, horizon_y_px=horizon,
                corrected_y_px=mid-horizon))
        all_samples.append(samples)
        for f in [int(cal["reference_frame"]), *range(start, end+1)]:
            Image.fromarray(rgb[f]).save(FRAMES / f"young-{f:03d}.png")

        def measure(first, last, feature, span_px):
            chosen = samples[first-start:last-start+1]
            y = np.array([r[feature] - r["horizon_y_px"] for r in chosen])
            return fit(times[first:last+1], y, height / span_px)

        result = measure(lo, hi, "mid_y_px", span)
        for dl, dr, marker, ds in product([-2, 0, 2], [-2, 0, 2],
                ["top_y_px", "mid_y_px", "base_y_px"], [-3, 0, 3]):
            alternate = measure(lo+dl, hi+dr, marker, span+ds)
            trials.append(dict(jump=j, first_frame=lo+dl, last_frame=hi+dr,
                tracked_row=marker, calibration_px=span+ds, gravity_m_s2=alternate["gravity_m_s2"]))
        g_values = [r["gravity_m_s2"] for r in trials if r["jump"] == j]
        result.update(jump=j, first_frame=lo, last_frame=hi, first_time_s=times[lo],
            last_time_s=times[hi], n_frames=hi-lo+1, calibration_px=span, scale_m_px=scale,
            sensitivity_min=min(g_values), sensitivity_max=max(g_values))
        results.append(result)

    write_csv(DATA / "track.csv", [r for samples in all_samples for r in samples])
    write_csv(DATA / "sensitivity.csv", trials)
    summary = {"source_sha256": YOUNG_SHA, "jumps": results,
               "mean_gravity_m_s2": float(np.mean([r["gravity_m_s2"] for r in results]))}
    (DATA / "results.json").write_text(json.dumps(summary, indent=2) + "\n")
    write_figures(rgb, calibrations, all_samples, results)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
