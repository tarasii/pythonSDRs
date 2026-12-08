from __future__ import annotations

import argparse
import csv
import queue
import shutil
import subprocess
import sys
import threading

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.animation import FuncAnimation


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Live HackRF spectrum viewer powered by hackrf_sweep")
    #parser.add_argument("--min-mhz", type=float, default=2300.0, help="start frequency in MHz (default: 88)")
    #parser.add_argument("--max-mhz", type=float, default=2600.0, help="end frequency in MHz (default: 108)")
    parser.add_argument("--min-mhz", type=float, default=600.0, help="start frequency in MHz (default: 88)")
    parser.add_argument("--max-mhz", type=float, default=700.0, help="end frequency in MHz (default: 108)")
    parser.add_argument("--bin-hz", type=int, default=100_000, help="FFT bin width in Hz (2445–5000000)")
    parser.add_argument("--lna", type=int, default=16, help="LNA gain, 0–40 dB in 8 dB steps")
    parser.add_argument("--vga", type=int, default=16, help="VGA gain, 0–62 dB in 2 dB steps")
    parser.add_argument("--hackrf-sweep", default="hackrf_sweep", help="path to hackrf_sweep executable")
    args = parser.parse_args()
    if args.min_mhz >= args.max_mhz:
        parser.error("--min-mhz must be lower than --max-mhz")
    if not 2445 <= args.bin_hz <= 5_000_000:
        parser.error("--bin-hz must be between 2445 and 5000000")
    if not 0 <= args.lna <= 40 or args.lna % 8:
        parser.error("--lna must be 0–40 in steps of 8 dB")
    if not 0 <= args.vga <= 62 or args.vga % 2:
        parser.error("--vga must be 0–62 in steps of 2 dB")
    return args


def main() -> int:
    args = parse_args()
    executable = shutil.which(args.hackrf_sweep)
    if executable is None:
        print("Could not find hackrf_sweep. Install HackRF Tools or pass --hackrf-sweep PATH.", file=sys.stderr)
        return 2

    command = [
        executable, "-f", f"{args.min_mhz:g}:{args.max_mhz:g}",
        "-w", str(args.bin_hz), "-l", str(args.lna), "-g", str(args.vga), "-r", "-",
    ]
    try:
        process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                   text=True, bufsize=1)
    except OSError as exc:
        print(f"Could not start hackrf_sweep: {exc}", file=sys.stderr)
        return 2

    rows: queue.Queue[list[str]] = queue.Queue()
    errors: queue.Queue[str] = queue.Queue()

    def read_sweeps() -> None:
        assert process.stdout is not None
        try:
            for row in csv.reader(process.stdout):
                if len(row) >= 7:
                    rows.put(row)
                    #print(len(row), row)
        except (OSError, ValueError) as exc:
            errors.put(str(exc))

    def read_errors() -> None:
        assert process.stderr is not None
        for line in process.stderr:
            line = line.strip()
            if line:
                errors.put(line)

    threading.Thread(target=read_sweeps, daemon=True).start()
    threading.Thread(target=read_errors, daemon=True).start()

    latest: dict[float, float] = {}
    current_sweep: dict[float, float] = {}
    current_timestamp: str | None = None
    bin_count = max(1, int(np.ceil((args.max_mhz - args.min_mhz) * 1_000_000 / args.bin_hz)))
    print(f"Displaying {bin_count} bins from {args.min_mhz:g} MHz to {args.max_mhz:g} MHz with {args.bin_hz} Hz bin width")
    waterfall_rows = 120
    waterfall = np.full((waterfall_rows, bin_count), np.nan, dtype=float)
    fig, (ax, water_ax) = plt.subplots(
        2, 1, figsize=(11, 8), sharex=True,
        gridspec_kw={"height_ratios": [2, 1]},
    )
    fig.canvas.manager.set_window_title("HackRF Spectrum Viewer")
    line, = ax.plot([], [], color="#35d07f", linewidth=0.8)
    #image = water_ax.imshow(
    #    waterfall, origin="upper", aspect="auto", interpolation="nearest",
    #    extent=(args.min_mhz, args.max_mhz, 0, waterfall_rows),
    #    cmap="turbo", vmin=-110, vmax=-30,
    #)
    image = water_ax.imshow(
        waterfall, origin="upper", aspect="auto", interpolation="nearest",
        extent=(args.min_mhz, args.max_mhz, 0, waterfall_rows),
        cmap="viridis", vmin=-80, vmax=-60,
    )
    ax.set_facecolor("#101820")
    water_ax.set_facecolor("#101820")
    fig.patch.set_facecolor("#101820")
    ax.tick_params(colors="#d5e2e8")
    water_ax.tick_params(colors="#d5e2e8")
    for plot_ax in (ax, water_ax):
        for spine in plot_ax.spines.values():
            spine.set_color("#54636d")
    ax.set_title("HackRF live spectrum", color="white")
    ax.set_ylabel("Power (dB)", color="white")
    ax.set_xlim(args.min_mhz, args.max_mhz)
    ax.set_ylim(-120, 0)
    ax.grid(True, alpha=0.2)
    water_ax.set_xlabel("Frequency (MHz)", color="white")
    water_ax.set_ylabel("Recent sweeps\n(newest at bottom)", color="white")
    #colorbar = fig.colorbar(image, ax=water_ax, pad=0.015)
    #colorbar.set_label("Power (dB)", color="white")
    #colorbar.ax.tick_params(colors="#d5e2e8")
    status = ax.text(0.01, 0.98, "Waiting for sweep…", transform=ax.transAxes,
                     va="top", color="#d5e2e8")

    def finish_sweep() -> None:
        if not current_sweep:
            return
        row = np.full(bin_count, np.nan, dtype=float)
        for frequency, power in current_sweep.items():
            column = int((frequency - args.min_mhz) * 1_000_000 / args.bin_hz)
            if 0 <= column < bin_count:
                row[column] = power
        #for index, frequency in enumerate(sorted(current_sweep)):
        #    #print(f"index: {index} frequency: {frequency} power: {current_sweep[frequency]}")
        #    if index < bin_count:
        #        row[index] = current_sweep[frequency]
        waterfall[1:] = waterfall[:-1]
        waterfall[0] = row
        image.set_data(waterfall)

    def update(_frame: int):
        current_timestamp = None
        while True:
            try:
                row = rows.get_nowait()
            except queue.Empty:
                break
            try:
                timestamp = f"{row[0]} {row[1]}"
                low_hz = float(row[2])
                bin_width_hz = float(row[4])
                powers = [float(value) for value in row[6:]]
            except ValueError:
                continue
            #if current_timestamp is not None and timestamp != current_timestamp:
                #finish_sweep()
                #current_sweep.clear()
            current_timestamp = timestamp
            for index, power in enumerate(powers):
                center_mhz = (low_hz + (index + 0.5) * bin_width_hz) / 1_000_000
                if args.min_mhz <= center_mhz <= args.max_mhz:
                    latest[center_mhz] = power
                    current_sweep[center_mhz] = power
            
        finish_sweep()

        if latest:
            frequencies = sorted(latest)
            line.set_data(frequencies, [latest[f] for f in frequencies])
            status.set_text(f"{len(frequencies)} bins | LNA {args.lna} dB | VGA {args.vga} dB | close window to stop")
        if process.poll() is not None:
            try:
                message = errors.get_nowait()
            except queue.Empty:
                message = f"hackrf_sweep exited with code {process.returncode}"
            status.set_text(f"Stopped: {message[:110]}")
        return line, image, status

    animation = FuncAnimation(fig, update, interval=150, blit=False, cache_frame_data=False)
    try:
        plt.show()
    finally:
        if process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=3)
            except subprocess.TimeoutExpired:
                process.kill()
        if process.stdout:
            process.stdout.close()
        if process.stderr:
            process.stderr.close()
        del animation
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
