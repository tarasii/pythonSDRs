
import argparse
import queue
import threading

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.animation import FuncAnimation


from python_hackrf import pyhackrf_sweep


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Live HackRF spectrum viewer powered by python_hackrf")
    #parser.add_argument("--min-mhz", type=float, default=2300.0, help="start frequency in MHz (default: 88)")
    #parser.add_argument("--max-mhz", type=float, default=2600.0, help="end frequency in MHz (default: 108)")
    parser.add_argument("--min-mhz", type=float, default=100.0, help="start frequency in MHz (default: 88)")
    parser.add_argument("--max-mhz", type=float, default=6000.0, help="end frequency in MHz (default: 108)")
    parser.add_argument("--bin-hz", type=int, default=500_000, help="FFT bin width in Hz (2445–5000000)")
    parser.add_argument("--lna", type=int, default=16, help="LNA gain, 0–40 dB in 8 dB steps")
    parser.add_argument("--vga", type=int, default=30, help="VGA gain, 0–62 dB in 2 dB steps")
    args = parser.parse_args()
    if args.min_mhz >= args.max_mhz:
        parser.error("--min-mhz must be lower than --max-mhz")
    if not args.min_mhz.is_integer() or not args.max_mhz.is_integer():
        parser.error("--min-mhz and --max-mhz must be whole MHz values")
    if not 2445 <= args.bin_hz <= 5_000_000:
        parser.error("--bin-hz must be between 2445 and 5000000")
    if not 0 <= args.lna <= 40 or args.lna % 8:
        parser.error("--lna must be 0–40 in steps of 8 dB")
    if not 0 <= args.vga <= 62 or args.vga % 2:
        parser.error("--vga must be 0–62 in steps of 2 dB")
    return args


def main() -> int:
    args = parse_args()
    rows: queue.Queue[dict[str, object]] = queue.Queue()
    errors: queue.Queue[str] = queue.Queue()
    sweep_done = threading.Event()

    def run_sweep() -> None:
        try:
            pyhackrf_sweep.pyhackrf_sweep(
                frequencies=[int(args.min_mhz), int(args.max_mhz)],
                bin_width=args.bin_hz,
                lna_gain=args.lna,
                vga_gain=args.vga,
                queue=rows,
                print_to_console=False,
            )
        except Exception as exc:
            errors.put(str(exc))
        finally:
            sweep_done.set()

    sweep_thread = threading.Thread(target=run_sweep, daemon=True)
    sweep_thread.start()

    latest: dict[float, float] = {}
    current_sweep: dict[float, float] = {}
    bin_count = max(1, int(np.ceil((args.max_mhz - args.min_mhz) * 1_000_000 / args.bin_hz)))
    print(f"Displaying {bin_count} bins from {args.min_mhz:g} MHz to {args.max_mhz:g} MHz with {args.bin_hz} Hz bin width")
    waterfall_rows = 200
    waterfall = np.full((waterfall_rows, bin_count), np.nan, dtype=float)
    fig, (ax, water_ax) = plt.subplots(
        2, 1, figsize=(15, 8), sharex=True,
        gridspec_kw={"height_ratios": [2, 1]},
    )
    #cmap="viridis"
    #cmap="turbo"
    cmap="coolwarm"
    fig.canvas.manager.set_window_title("HackRF Spectrum Viewer")
    line, = ax.plot([], [], color="#35d07f", linewidth=0.8)
    image = water_ax.imshow(
        waterfall, origin="upper", aspect="auto", interpolation="nearest",
        extent=(args.min_mhz, args.max_mhz, 0, waterfall_rows),
        cmap=cmap, vmin=-115, vmax=-90,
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
    ax.set_ylim(-140, -70)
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
        #vmin, vmax = np.percentile(waterfall, [5, 99.5])
        #image.set_vmin(vmin)
        #image.set_vmax(vmax)

    def update(_frame: int):
        while True:
            try:
                sweep_record = rows.get_nowait()
            except queue.Empty:
                break
            try:
                low_hz = float(sweep_record["start_frequency"])
                high_hz = float(sweep_record["stop_frequency"])
                powers = np.asarray(sweep_record["dbfs"], dtype=float)
                bin_width_hz = (high_hz - low_hz) / len(powers)
            except (KeyError, TypeError, ValueError, ZeroDivisionError):
                continue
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
        if sweep_done.is_set():
            try:
                message = errors.get_nowait()
            except queue.Empty:
                message = "Sweep stopped"
            status.set_text(f"Stopped: {message[:110]}")
        return line, image, status

    animation = FuncAnimation(fig, update, interval=150, blit=False, cache_frame_data=False)
    try:
        plt.show()
    finally:
        pyhackrf_sweep.stop_all()
        sweep_thread.join(timeout=3)
        del animation
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
