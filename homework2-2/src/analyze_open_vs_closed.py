"""Compare two 3 m squares from independent turtlesim recordings.

Velocity columns are the latest commands at each pose callback. Use the first
nonzero command through the first final stop sample for duration, sample count
and cross-track statistics. This excludes launch and screenshot dwell times.
"""

import json
from pathlib import Path

import matplotlib as mpl
mpl.use('Agg')
from matplotlib import font_manager as fm
from matplotlib import pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data'
IMAGE = ROOT / 'images' / 't2_open_vs_closed_comparison.png'
METHODS = ('open_loop', 'closed_loop')
COLORS = ('#D55E00', '#0072B2')
LABELS = ('开环', '闭环')
COLUMNS = ('t_rel', 'x', 'y', 'theta', 'linear_v', 'angular_v')


def analyze(path, *, disturbed=False):
    with path.open() as stream:
        if tuple(stream.readline().strip().split(',')) != COLUMNS:
            raise ValueError(f'{path}: unexpected CSV header')
        rows = np.loadtxt(stream, delimiter=',', ndmin=2)
    if (rows.shape[1] != 6 or not np.isfinite(rows).all()
            or np.any(np.diff(rows[:, 0]) <= 0)):
        raise ValueError(f'{path}: invalid pose or time sequence')
    moving = np.flatnonzero(np.any(rows[:, 4:] != 0, axis=1))
    if not moving.size or moving[0] == 0 or moving[-1] == len(rows) - 1:
        raise ValueError(f'{path}: need initial rest, motion and final stop')
    samples = rows[moving[0]:moving[-1] + 2]
    t = samples[:, 0] - samples[0, 0]
    origin = rows[0, 1:4]
    end = rows[-1, 1:4]
    xy = samples[:, 1:3] - origin[:2]
    corners = np.array([[0, 0], [3, 0], [3, 3], [0, 3], [0, 0]], dtype=float)

    # Project onto each finite reference segment, including the corner endpoints.
    sides = np.diff(corners, axis=0)
    offsets = xy[:, None, :] - corners[:-1]
    fraction = (offsets * sides).sum(axis=2) / (sides**2).sum(axis=1)
    residual = offsets - fraction.clip(0, 1)[:, :, None] * sides
    cross = np.linalg.norm(residual, axis=2).min(axis=1)

    # A straight-to-turn transition identifies each arrival without mixing laps.
    forward = samples[:, 4] > 0
    arrivals = np.flatnonzero(forward[:-1] & ~forward[1:]) + 1
    if disturbed:
        # The feedback controller can pause to correct yaw immediately after
        # teleportation on side 2. This is not a waypoint in either protocol.
        jump = disturbance_index(xy)
        arrivals = arrivals[(t[arrivals] < t[jump]) | (t[arrivals] > t[jump] + .15)]
    if len(arrivals) != 8:
        raise ValueError(f'{path}: expected 8 forward runs, found {len(arrivals)}')
    targets = np.tile(corners[1:], (2, 1))
    waypoint = np.linalg.norm(xy[arrivals] - targets, axis=1)
    yaw = end[2] - origin[2]
    heading = abs(np.arctan2(np.sin(yaw), np.cos(yaw)))
    stats = dict(
        start_pose=origin.tolist(), end_pose=end.tolist(),
        closure_pos_err_m=np.linalg.norm(end[:2] - origin[:2]),
        final_heading_err_rad=heading, final_heading_err_deg=np.degrees(heading),
        cross_track_rmse_m=np.sqrt(np.mean(cross**2)), cross_track_max_m=cross.max(),
        waypoint_err_mean_m=waypoint.mean(), waypoint_err_max_m=waypoint.max(),
        lap1_closure_err_m=waypoint[3], lap2_closure_err_m=waypoint[7],
        duration_s=t[-1], num_samples=len(samples),
    )
    if disturbed:
        stats['jump_sample_s'] = t[jump]
    return stats, (t, xy, cross)


def set_fonts():
    mono = Path.home() / '.local/share/fonts/MapleMono-NF-CN-Regular.ttf'
    if mono.is_file():
        fm.fontManager.addfont(mono)
    families = ['Times New Roman', 'Noto Serif CJK SC', 'Maple Mono NF CN']
    for family in families:
        fm.findfont(fm.FontProperties(family=family), fallback_to_default=False)
    mpl.rcParams.update({
        'font.family': families, 'font.serif': families[:2],
        'mathtext.fontset': 'stix', 'axes.unicode_minus': False,
        'font.size': 9, 'axes.labelsize': 9.5, 'axes.linewidth': 0.8,
        'axes.edgecolor': '#1A1A1A', 'xtick.labelsize': 8.5, 'ytick.labelsize': 8.5,
        'xtick.direction': 'in', 'ytick.direction': 'in', 'figure.dpi': 300,
        'figure.constrained_layout.use': False, 'savefig.bbox': None,
    })


def trajectories(ax, traces, scale=1):
    square = np.array([[0, 0], [3, 0], [3, 3], [0, 3], [0, 0]]) * scale
    for (_, xy, _), color in zip(traces, COLORS):
        ax.plot(*(xy * scale).T, color=color, lw=1.4)
    ax.plot(*square.T, color='#222222', lw=0.9, ls=(0, (4, 3)))
    for (_, xy, _), color, marker in zip(traces, COLORS, ('o', 's')):
        ax.plot(*(xy[-1] * scale), marker=marker, ms=7, mec=color, mew=1.3,
                mfc='white', zorder=4)
    ax.plot(0, 0, '+', color='black', ms=5, mew=1.1, zorder=5)


def plot(stats, traces):
    set_fonts()
    fig = plt.figure(figsize=(7.1, 5.35))
    a = fig.add_axes([.132, .507, .303, .402])
    b = fig.add_axes([.57, .507, .408, .402])
    c = fig.add_axes([.132, .099, .311, .282])
    d = fig.add_axes([.57, .099, .408, .282])
    for ax, key in zip((a, b, c, d), 'abcd'):
        ax.text(-.025, 1.018, f'({key})', transform=ax.transAxes,
                fontsize=10.5, fontweight='bold', va='bottom')
        ax.tick_params(length=3, width=.8)

    trajectories(a, traces)
    a.set(xlim=(-.23, 3.23), ylim=(-.23, 3.23), aspect='equal',
          xticks=range(4), yticks=range(4),
          xlabel=r'$x-x_0\ (\mathrm{m})$', ylabel=r'$y-y_0\ (\mathrm{m})$')
    zoom = a.inset_axes([.305, .31, .435, .435])
    trajectories(zoom, traces, scale=1000)
    ends = np.array([xy[-1] for _, xy, _ in traces]) * 1000
    low = np.minimum(ends.min(axis=0), 0)
    high = np.maximum(ends.max(axis=0), 0)
    mid = (low + high) / 2
    span = max(25, (high - low).max()) * 1.8
    zoom.set(xlim=mid[0] + np.array([-.5, .5])*span,
             ylim=mid[1] + np.array([-.5, .5])*span, aspect='equal')
    for axis in [zoom.xaxis, zoom.yaxis]:
        axis.set_major_locator(mpl.ticker.MaxNLocator(nbins=3, steps=[1, 2, 5, 10]))
    zoom.tick_params(labelsize=8, length=2, pad=2)
    zoom.set_title(r'起点局部放大（$\mathrm{mm}$）', fontsize=8.5, pad=4, fontfamily='Noto Serif CJK SC')
    a.add_patch(Rectangle((-.08, -.08), .16, .16, fill=False, lw=.75, zorder=6))
    a.plot([.08, .825], [.08, 1.10], lw=.65, color='#444444', ls=':')

    for (t, _, cross), color in zip(traces, COLORS):
        b.plot(t, cross, color=color, lw=1.35)
    b.set(xlim=(0, max(t[-1] for t, _, _ in traces) * 1.025),
          xlabel=r'时间 $t\ (\mathrm{s})$', ylabel=r'横向误差 $e_{\perp}\ (\mathrm{m})$')
    b.yaxis.set_major_locator(mpl.ticker.MaxNLocator(nbins=5, steps=[1, 2, 5, 10]))
    b.grid(axis='y', alpha=.18, ls='--', lw=.6)

    keys = ['closure_pos_err_m', 'waypoint_err_max_m', 'cross_track_rmse_m']
    pos = np.arange(len(keys))
    largest = max(row[key] for row in stats for key in keys)
    for row, color, offset in zip(stats, COLORS, [-.18, .18]):
        vals = [row[key] for key in keys]
        bars = c.barh(pos + offset, vals, height=.31, color=color)
        c.bar_label(bars, fmt='%.4f', padding=3, fontsize=8, fontfamily='Maple Mono NF CN')
    c.set(yticks=pos, yticklabels=['终点位置', '最大航点', '横向均方根'],
          xlabel=r'位置误差 $\mathrm{(m)}$', xlim=(0, largest*1.35), ylim=(2.48, -.48))
    c.xaxis.set_major_locator(mpl.ticker.MaxNLocator(nbins=6, steps=[1, 2, 5, 10]))
    for i, (row, color) in enumerate(zip(stats, COLORS)):
        angle = row['final_heading_err_deg']
        label = f'{angle:.4f}'
        if 0 < angle < 1e-4:
            exponent = int(np.floor(np.log10(angle)))
            label = rf'${angle/10**exponent:.3f}\times10^{{{exponent}}}$'
        bars = d.barh(i, angle, color=color, height=.39)
        d.bar_label(bars, labels=[label], padding=4, fontsize=8, fontfamily='Maple Mono NF CN')
    d.set(yticks=[0, 1], yticklabels=LABELS, ylim=(1.55, -.55),
          xlabel=r'终点航向绝对误差 $|\Delta\theta|\ ({}^\circ)$',
          xlim=(0, max(row['final_heading_err_deg'] for row in stats)*1.25))
    for ax in (c, d):
        ax.tick_params(axis='y', length=0, pad=5)
        ax.spines[['right', 'top']].set_visible(False)
        ax.set_axisbelow(True)
        ax.grid(axis='x', lw=.6, ls='--', alpha=.18)

    for label in (b.xaxis.label, b.yaxis.label, c.xaxis.label, d.xaxis.label):
        label.set_fontfamily('Noto Serif CJK SC')

    handles = [Line2D([], [], color='#222222', ls='--', lw=.9, label='参考轨迹')]
    handles.extend(Line2D([], [], color=color, lw=1.5, label=name)
                   for name, color in zip(LABELS, COLORS))
    handles.append(Line2D([], [], color='black', marker='+', ls='', label='起点'))
    handles.extend(Line2D([], [], marker=m, color=color, mfc='white', mew=1.3,
                          ls='', label=name + '终点')
                   for name, color, m in zip(LABELS, COLORS, ('o', 's')))
    fig.legend(handles=handles, loc='upper center', bbox_to_anchor=(.52, 1.007),
               ncol=6, frameon=False, columnspacing=1.25, handlelength=1.7, handletextpad=.4)
    return fig


def disturbance_index(xy):
    jumps = np.flatnonzero(np.linalg.norm(np.diff(xy, axis=0), axis=1) > .25) + 1
    if len(jumps) != 1:
        raise ValueError('Expected one teleport in the disturbed run')
    return jumps[0]


def plot_disturbance(traces):
    set_fonts()
    fig = plt.figure(figsize=(7.1, 3.45))
    a = fig.add_axes([.086, .15, .35, .705])
    b = fig.add_axes([.553, .15, .427, .705])
    for ax, key in zip((a, b), 'ab'):
        ax.text(-.03, 1.03, f'({key})', transform=ax.transAxes,
                fontsize=10.5, fontweight='bold', va='bottom')
        ax.tick_params(length=3, width=.8)
    for (t, xy, cross), color in zip(traces, COLORS):
        idx = disturbance_index(xy)
        a.plot(*xy.T, lw=1.4, color=color)
        a.plot(*xy[idx], 'o', ms=6, mec=color, mfc='white', mew=1.4, zorder=6)
        a.plot(*xy[-1], 's', ms=4.5, color=color, zorder=5)
        b.plot(t, cross, color=color, lw=1.4)
    a.plot([0, 3, 3, 0, 0], [0, 0, 3, 3, 0], '--', color='#222222', lw=.9)
    a.set(aspect='equal', xlabel=r'$x-x_0\ (\mathrm{m})$', ylabel=r'$y-y_0\ (\mathrm{m})$')
    a.margins(.065)
    b.axvline(4, color='#333333', lw=.9, ls='--', zorder=0)
    b.text(4.6, .93, r'$t=4.0\ \mathrm{s}$', transform=b.get_xaxis_transform(), fontsize=9)
    b.set(xlim=(0, max(t[-1] for t, _, _ in traces)*1.02),
          xlabel=r'时间 $t\ (\mathrm{s})$', ylabel=r'横向误差 $e_{\perp}\ (\mathrm{m})$')
    b.grid(axis='y', lw=.6, alpha=.2, ls='--')
    for label in [b.xaxis.label, b.yaxis.label]:
        label.set_fontfamily('Noto Serif CJK SC')
    handles = [Line2D([], [], color='#222222', ls='--', lw=.9, label='参考轨迹')]
    handles.extend(Line2D([], [], color=c, lw=1.5, label=n) for c, n in zip(COLORS, LABELS))
    handles.extend([Line2D([], [], color='#222222', mfc='white', marker='o', ls='',
                          label='扰动后首帧'),
                    Line2D([], [], color='#222222', marker='s', ls='', label='终点')])
    fig.legend(handles=handles, loc='upper center', bbox_to_anchor=(.5, 1.012), ncol=5, frameon=False,
               columnspacing=1.35, handlelength=1.7, handletextpad=.45)
    return fig


def disturbed_runs():
    results = [analyze(DATA / f'{name}_disturbed_trace.csv', disturbed=True)
               for name in METHODS]
    stats, traces = zip(*results)
    if stats[0]['start_pose'] != stats[1]['start_pose']:
        raise ValueError('Disturbed initial poses differ')
    fig = plot_disturbance(traces)
    fig.savefig(IMAGE.with_name('t2_disturbance_rejection.png'), dpi=300, facecolor='white')
    plt.close(fig)
    (DATA / 'disturbance_metrics.json').write_text(
        json.dumps(dict(zip(METHODS, stats)), indent=2, allow_nan=False) + '\n',
        encoding='utf-8')


def main():
    results = [analyze(DATA / f'{name}_trace.csv') for name in METHODS]
    stats, traces = zip(*results)
    if stats[0]['start_pose'] != stats[1]['start_pose']:
        raise ValueError('Initial poses differ')
    fig = plot(stats, traces)
    fig.savefig(IMAGE, dpi=300, facecolor='white')
    plt.close(fig)
    (DATA / 'comparison_metrics.json').write_text(
        json.dumps(dict(zip(METHODS, stats)), indent=2, allow_nan=False) + '\n',
        encoding='utf-8')


if __name__ == '__main__':
    main()
    disturbed_runs()
