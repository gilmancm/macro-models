import numpy as np
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.widgets import Button

ALPHA = 0.40  # Fixed production curvature so s can reach Golden Rule via buttons

BASE_STATE = {"s": 0, "delta": 0, "n": 0, "g": 0}
state = dict(BASE_STATE)

FACTORS = [
    {
        "key": "s",
        "label": "Saving rate (s)",
        "min": -3,
        "max": 3,
        "examples": {
            "low": "e.g. US, UK, South Africa",
            "mid": "e.g. OECD average",
            "high": "e.g. Sweden, high-saving East Asia",
        },
    },
    {
        "key": "delta",
        "label": "Depreciation rate (δ)",
        "min": -2,
        "max": 2,
        "examples": {
            "low": "e.g. structures-heavy economies",
            "mid": "e.g. mixed capital stock",
            "high": "e.g. tech/equipment-heavy economies",
        },
    },
    {
        "key": "n",
        "label": "Population growth (n)",
        "min": -2,
        "max": 2,
        "examples": {
            "low": "e.g. Japan, Italy, shrinking economies",
            "mid": "e.g. US, moderate growth",
            "high": "e.g. Nigeria, DR Congo, fast-growing",
        },
    },
    {
        "key": "g",
        "label": "Technological progress (g)",
        "min": -2,
        "max": 2,
        "examples": {
            "low": "e.g. stagnant productivity",
            "mid": "e.g. typical advanced-economy trend",
            "high": "e.g. rapid catch-up / frontier growth",
        },
    },
]

LEVEL_NAMES = ["Much Lower", "Lower", "Baseline", "Higher", "Much Higher"]


def level_text(factor, v):
    if factor["key"] == "s":
        tier = "Baseline" if v == 0 else (f"Higher (+{v})" if v > 0 else f"Lower ({v})")
    else:
        tier = LEVEL_NAMES[v + 2]
    ex = (
        factor["examples"]["low"]
        if v < 0
        else (factor["examples"]["high"] if v > 0 else factor["examples"]["mid"])
    )
    return f"{tier} ({ex})"


def compute_model(s_obj):
    s = 0.28 + s_obj["s"] * 0.06
    delta = 0.08 + s_obj["delta"] * 0.025
    n = 0.03 + s_obj["n"] * 0.02
    g = 0.03 + s_obj["g"] * 0.02

    be_rate = delta + n + g
    k_star = (s / be_rate) ** (1.0 / (1.0 - ALPHA))
    y_star = k_star ** ALPHA
    k_gold = (ALPHA / be_rate) ** (1.0 / (1.0 - ALPHA))
    return {
        "s": s,
        "delta": delta,
        "n": n,
        "g": g,
        "be_rate": be_rate,
        "k_star": k_star,
        "y_star": y_star,
        "k_gold": k_gold,
    }


def separate_1d(values, min_gap, low, high):
    order = sorted(range(len(values)), key=lambda i: values[i])
    vals = [values[i] for i in order]

    for i in range(1, len(vals)):
        if vals[i] - vals[i - 1] < min_gap:
            vals[i] = vals[i - 1] + min_gap

    if vals[-1] > high:
        vals[-1] = high
        for i in range(len(vals) - 2, -1, -1):
            if vals[i + 1] - vals[i] < min_gap:
                vals[i] = vals[i + 1] - min_gap

    if vals[0] < low:
        vals[0] = low
        for i in range(1, len(vals)):
            if vals[i] - vals[i - 1] < min_gap:
                vals[i] = vals[i - 1] + min_gap

    out = [0.0] * len(values)
    for idx, val in zip(order, vals):
        out[idx] = max(low, min(high, val))
    return out


fig = plt.figure(figsize=(12.6, 8.2))
fig.patch.set_facecolor("white")

# Offset plot right to keep a dedicated lane for i* and y* labels
ax = fig.add_axes([0.145, 0.10, 0.67, 0.52])
ax.set_facecolor("white")

# Reference (dotted baseline) artists
(ref_inv_line,) = ax.plot([], [], linestyle=":", linewidth=1.6, color="#9ca3af", zorder=1)
(ref_be_line,) = ax.plot([], [], linestyle=":", linewidth=1.6, color="#9ca3af", zorder=1)
ref_k_vert = ax.axvline(0, linestyle=":", linewidth=1.3, color="#9ca3af", zorder=1)

# Active curves
(out_line,) = ax.plot([], [], linewidth=2.4, color="#15803d", zorder=3)
(inv_line,) = ax.plot([], [], linewidth=2.4, color="#1d4ed8", zorder=3)
(be_line,) = ax.plot([], [], linewidth=2.4, color="#dc2626", zorder=3)

# Benchmarks & projections
k_gold_vert = ax.axvline(0, linestyle=(0, (3, 3)), linewidth=1.5, color="#7e22ce", zorder=2)
k_star_vert = ax.axvline(0, linestyle=(0, (5, 4)), linewidth=1.6, color="#ea580c", zorder=2)

(y_horiz_line,) = ax.plot([], [], linestyle=":", linewidth=1.6, color="#15803d", zorder=2)
(i_horiz_line,) = ax.plot([], [], linestyle=":", linewidth=1.6, color="#ea580c", zorder=2)
(y_dot,) = ax.plot([], [], marker="o", markersize=7, color="#15803d", zorder=4)
(k_dot,) = ax.plot([], [], marker="o", markersize=8, color="#ea580c", zorder=4)

# Right-margin curve labels
lbl_out = ax.text(1.02, 0, "f(k)", color="#15803d", fontweight="bold", fontsize=10.5, va="center", transform=ax.get_yaxis_transform(), clip_on=False)
lbl_inv = ax.text(1.02, 0, "s·f(k)", color="#1d4ed8", fontweight="bold", fontsize=10.5, va="center", transform=ax.get_yaxis_transform(), clip_on=False)
lbl_be = ax.text(1.02, 0, "(δ+n+g)k", color="#dc2626", fontweight="bold", fontsize=10.5, va="center", transform=ax.get_yaxis_transform(), clip_on=False)

# Axis & benchmark labels
label_box = dict(boxstyle="round,pad=0.18", facecolor="white", edgecolor="none", alpha=0.95)
lbl_y_star = ax.text(-0.014, 0, "y*", color="#15803d", fontweight="bold", fontsize=10, ha="right", va="center", transform=ax.get_yaxis_transform(), clip_on=False)
lbl_i_star = ax.text(-0.014, 0, "i*", color="#ea580c", fontweight="bold", fontsize=10, ha="right", va="center", transform=ax.get_yaxis_transform(), clip_on=False)
lbl_k_star = ax.text(0, 0, "k*", color="#ea580c", fontweight="bold", fontsize=9.5, bbox=label_box, zorder=5)
lbl_k_gold = ax.text(0, 0, "k*gold", color="#7e22ce", fontweight="bold", fontsize=9.5, bbox=label_box, zorder=5)

ax.set_xlabel("Capital per effective worker (k)", fontsize=10.5, labelpad=8)
fig.text(
    0.032,
    0.36,
    "Output & investment: f(k), s·f(k), (δ+n+g)k",
    fontsize=10.5,
    va="center",
    ha="center",
    rotation=90,
    color="#111827",
)
ax.set_xticks([])
ax.set_yticks([])
ax.spines["top"].set_visible(False)
ax.spines["right"].set_visible(False)
ax.spines["left"].set_linewidth(1.2)
ax.spines["bottom"].set_linewidth(1.2)

# Controls (top-left panel)
factor_texts = {}
buttons = []

for idx, factor in enumerate(FACTORS):
    y = 0.945 - idx * 0.044
    ax_low = fig.add_axes([0.145, y - 0.014, 0.058, 0.030])
    ax_high = fig.add_axes([0.209, y - 0.014, 0.058, 0.030])
    b_low = Button(ax_low, "Lower", color="#f3f4f6", hovercolor="#e5e7eb")
    b_high = Button(ax_high, "Higher", color="#f3f4f6", hovercolor="#e5e7eb")
    b_low.label.set_fontsize(8.8)
    b_high.label.set_fontsize(8.8)
    b_low.on_clicked(lambda _e, f=factor: adjust_factor(f, -1))
    b_high.on_clicked(lambda _e, f=factor: adjust_factor(f, 1))
    buttons.extend([b_low, b_high])

    txt = fig.text(0.278, y, "", fontsize=9.2, va="center", color="#111827")
    factor_texts[factor["key"]] = txt

ax_reset = fig.add_axes([0.145, 0.735, 0.082, 0.032])
reset_btn = Button(ax_reset, "Reset", color="#f3f4f6", hovercolor="#e5e7eb")
reset_btn.label.set_fontsize(9.2)
golden_status_text = fig.text(0.238, 0.751, "", fontsize=9.5, fontweight="bold", va="center", color="#374151")

# Static variable glossary in top-right blank space (no live recalculation)
var_ax = fig.add_axes([0.745, 0.725, 0.225, 0.235])
var_ax.set_facecolor("#f9fafb")
for spine in var_ax.spines.values():
    spine.set_color("#d1d5db")
    spine.set_linewidth(1.0)
var_ax.set_xticks([])
var_ax.set_yticks([])
var_ax.text(
    0.06,
    0.93,
    "What variables mean\n"
    "k: capital / eff. worker\n"
    "f(k): output per worker\n"
    "s: saving rate\n"
    "δ: depreciation rate\n"
    "n: population growth\n"
    "g: tech. progress\n"
    "α: capital share (fixed)\n"
    "k*: steady-state capital\n"
    "k*gold: Golden Rule k\n"
    "y*, i*: steady y & inv.",
    fontsize=8.6,
    va="top",
    ha="left",
    color="#111827",
    linespacing=1.28,
)

legend_handles = [
    Line2D([0], [0], color="#15803d", lw=2.4, label="f(k) & y*"),
    Line2D([0], [0], color="#1d4ed8", lw=2.4, label="s·f(k)"),
    Line2D([0], [0], color="#dc2626", lw=2.4, label="(δ+n+g)k"),
    Line2D([0], [0], color="#ea580c", lw=1.6, ls="--", label="k* & i*"),
    Line2D([0], [0], color="#7e22ce", lw=1.5, ls=":", label="k*gold"),
    Line2D([0], [0], color="#9ca3af", lw=1.6, ls=":", label="Baseline ref"),
]
ax.legend(
    handles=legend_handles,
    loc="lower left",
    bbox_to_anchor=(0.0, 1.04),
    ncol=6,
    frameon=False,
    fontsize=8.8,
    handlelength=1.7,
    columnspacing=1.1,
)


def render():
    current = compute_model(state)
    baseline = compute_model(BASE_STATE)

    for f in FACTORS:
        v = state[f["key"]]
        factor_texts[f["key"]].set_text(f"{f['label']}: {level_text(f, v)}")

    gap = current["k_star"] - current["k_gold"]
    if abs(gap) < 1e-3:
        gr_status = "At Golden Rule (k* = k*gold)"
        gr_color = "#7e22ce"
    elif gap < 0:
        gr_status = "Below Golden Rule (k* < k*gold) — raise saving"
        gr_color = "#1d4ed8"
    else:
        gr_status = "Above Golden Rule (k* > k*gold) — lower saving"
        gr_color = "#b45309"

    golden_status_text.set_text(gr_status)
    golden_status_text.set_color(gr_color)

    k_max = max(current["k_star"] * 1.75, current["k_gold"] * 1.4, baseline["k_star"] * 1.75, 14.0)
    y_max = max(
        k_max ** ALPHA * 1.08,
        current["be_rate"] * k_max * 1.08,
        baseline["be_rate"] * k_max * 1.08,
        4.0,
    )

    k_grid = np.linspace(0, k_max, 180)
    y_grid = k_grid ** ALPHA

    # Baseline reference
    ref_inv_line.set_data(k_grid, baseline["s"] * y_grid)
    ref_be_line.set_data([0, k_max], [0, baseline["be_rate"] * k_max])
    ref_k_vert.set_xdata([baseline["k_star"], baseline["k_star"]])

    # Active curves
    out_line.set_data(k_grid, y_grid)
    inv_line.set_data(k_grid, current["s"] * y_grid)
    be_line.set_data([0, k_max], [0, current["be_rate"] * k_max])

    k_star = current["k_star"]
    y_star = current["y_star"]
    i_star = current["s"] * y_star
    k_gold = current["k_gold"]

    k_star_vert.set_xdata([k_star, k_star])
    k_gold_vert.set_xdata([k_gold, k_gold])

    y_horiz_line.set_data([0, k_star], [y_star, y_star])
    i_horiz_line.set_data([0, k_star], [i_star, i_star])

    y_dot.set_data([k_star], [y_star])
    k_dot.set_data([k_star], [i_star])

    ax.set_xlim(0, k_max)
    ax.set_ylim(0, y_max)

    # Separate right-margin curve labels cleanly inside [0.04 * y_max, 0.96 * y_max]
    raw_end_ys = [y_grid[-1], current["s"] * y_grid[-1], current["be_rate"] * k_max]
    sep_end_ys = separate_1d(raw_end_ys, min_gap=y_max * 0.08, low=y_max * 0.04, high=y_max * 0.96)
    for lbl, yv in zip([lbl_out, lbl_inv, lbl_be], sep_end_ys):
        lbl.set_position((1.02, yv))

    # Separate left-axis y* and i* labels
    sep_yi = separate_1d([i_star, y_star], min_gap=y_max * 0.06, low=y_max * 0.03, high=y_max * 0.97)
    lbl_i_star.set_position((-0.014, sep_yi[0]))
    lbl_y_star.set_position((-0.014, sep_yi[1]))

    # Separate k* and k*gold callouts
    overlapping = abs(k_star - k_gold) < k_max * 0.03
    lbl_k_gold.set_text("k* = k*gold" if overlapping else "k*gold")

    k_star_x = min(max(k_star + k_max * 0.02, k_max * 0.04), k_max * 0.80)
    k_star_y = min(max(i_star + y_max * 0.04, y_max * 0.06), y_max * 0.82)

    if overlapping:
        k_gold_x = k_star_x
        k_gold_y = min(k_star_y + y_max * 0.09, y_max * 0.94)
    else:
        k_gold_x = min(max(k_gold + k_max * 0.02, k_max * 0.04), k_max * 0.78)
        k_gold_y = y_max * 0.93
        if abs(k_gold_x - k_star_x) < k_max * 0.14 and abs(k_gold_y - k_star_y) < y_max * 0.10:
            k_gold_x = min(k_gold_x + k_max * 0.14, k_max * 0.82)

    lbl_k_star.set_position((k_star_x, k_star_y))
    lbl_k_gold.set_position((k_gold_x, k_gold_y))

    fig.canvas.draw_idle()


def adjust_factor(factor, direction):
    nxt = state[factor["key"]] + direction
    if nxt < factor["min"] or nxt > factor["max"]:
        return
    state[factor["key"]] = nxt
    render()


def reset_model(_event):
    state.update(BASE_STATE)
    render()


reset_btn.on_clicked(reset_model)
render()
plt.show()
