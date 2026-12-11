
from python_hackrf import pyhackrf  # type: ignore
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation
import numpy as np
import time

# These settings should match the hackrf_transfer example used in the textbook, and the resulting waterfall should look about the same
recording_time = 1  # seconds
center_freq = 4990e6  # Hz
sample_rate = 20e6
#baseband_filter = 7.5e6
baseband_filter = 24e6  # Hz
lna_gain = 30 # 0 to 40 dB in 8 dB steps
vga_gain = 50 # 0 to 62 dB in 2 dB steps

pyhackrf.pyhackrf_init()
sdr = pyhackrf.pyhackrf_open()

allowed_baseband_filter = pyhackrf.pyhackrf_compute_baseband_filter_bw_round_down_lt(baseband_filter) # calculate the supported bandwidth relative to the desired one

sdr.pyhackrf_set_sample_rate(sample_rate)
sdr.pyhackrf_set_baseband_filter_bandwidth(allowed_baseband_filter)
sdr.pyhackrf_set_antenna_enable(False)  # It seems this setting enables or disables power supply to the antenna port. False by default. the firmware auto-disables this after returning to IDLE mode

sdr.pyhackrf_set_freq(center_freq)
sdr.pyhackrf_set_amp_enable(False)  # False by default
sdr.pyhackrf_set_lna_gain(lna_gain)  # LNA gain - 0 to 40 dB in 8 dB steps
sdr.pyhackrf_set_vga_gain(vga_gain)  # VGA gain - 0 to 62 dB in 2 dB steps

print(f'center_freq: {center_freq} sample_rate: {sample_rate} baseband_filter: {allowed_baseband_filter}')

#num_samples = int(recording_time * sample_rate)
num_samples = int(200e3)
samples = np.zeros(num_samples, dtype=np.complex64)
last_idx = 0

def rx_callback(device, buffer, buffer_length, valid_length):  # this callback function always needs to have these four args
    global samples, last_idx

    accepted = min(valid_length // 2, len(samples) - last_idx)
    if accepted <= 0:
        return 0
    accepted_samples = buffer[:accepted * 2].astype(np.int8) # -128 to 127
    accepted_samples = accepted_samples[0::2] + 1j * accepted_samples[1::2]  # Convert to complex type (de-interleave the IQ)
    accepted_samples /= 128 # -1 to +1
    samples[last_idx: last_idx + accepted] = accepted_samples

    last_idx += accepted

    return 0

sdr.set_rx_callback(rx_callback)
sdr.pyhackrf_start_rx()
#print('is_streaming', sdr.pyhackrf_is_streaming())

time.sleep(recording_time)

sdr.pyhackrf_stop_rx()
#sdr.pyhackrf_close()
#pyhackrf.pyhackrf_exit()

#samples = samples[100000:] # get rid of the first 100k samples just to be safe, due to transients  
#print(last_idx, last_idx // 2048, len(samples))

def on_close(event):
    if receiving:
        sdr.pyhackrf_stop_rx()
    sdr.pyhackrf_close()
    pyhackrf.pyhackrf_exit()
    print('Closed Figure!')

fft_size = 2048
#num_rows = len(samples) // fft_size
num_rows = last_idx // fft_size
spectrogram = np.zeros((num_rows, fft_size))

def get_line(samples, fft_size):
    return 10 * np.log10(np.abs(np.fft.fftshift(np.fft.fft(samples))) ** 2)

def get_spectrogram(samples, fft_size):
    for i in range(num_rows - 2):
        spectrogram[i, :] = get_line(samples[i * fft_size:(i+1) * fft_size], fft_size)

get_spectrogram(samples, fft_size)

extent = [(center_freq + sample_rate / -2) / 1e6, (center_freq + sample_rate / 2) / 1e6, len(samples) / sample_rate, 0]

fig, (ax, water_ax) = plt.subplots(
    2, 1, figsize=(15, 8), sharex=True,
    gridspec_kw={"height_ratios": [2, 1]},
)

ax.set_facecolor("#101820")
water_ax.set_facecolor("#101820")
fig.patch.set_facecolor("#101820")
ax.tick_params(colors="#d5e2e8")
water_ax.tick_params(colors="#d5e2e8")
for plot_ax in (ax, water_ax):
    for spine in plot_ax.spines.values():
        spine.set_color("#54636d")

line, = ax.plot([], [], color="#35d07f", linewidth=0.8)
#line.set_data(np.linspace(extent[0], extent[1], fft_size), get_line(samples[0:fft_size], fft_size))
frequencies = np.linspace(extent[0], extent[1], fft_size)
line.set_data(frequencies, spectrogram[10, :])
ax.set_ylim(-20, 60)
cmap="viridis"
#vmin, vmax = np.percentile(spectrogram, [5, 99.5])
vmin = 10
vmax = 50
#print(f"vmin:{vmin}, vmax:{vmax}")
image = water_ax.imshow(
    spectrogram, origin="upper", aspect="auto", interpolation="nearest",
    extent=extent,
    cmap=cmap, vmin=vmin, vmax=vmax,
)

receiving = False
fig.canvas.mpl_connect("close_event", on_close)

def update(_frame: int):
    global image, line, spectrogram, last_idx, samples, num_rows, fft_size, receiving

    #if not receiving:
    #    last_idx = 0
    #    sdr.pyhackrf_start_rx()
    #    receiving = True

    #if last_idx < num_rows * fft_size:
    #    return line, image

    #sdr.pyhackrf_stop_rx()
    #receiving = False

    last_idx = 0
    sdr.pyhackrf_start_rx()

    while last_idx < num_rows * fft_size:
        time.sleep(0.01)

    sdr.pyhackrf_stop_rx()
    receiving = False


    get_spectrogram(samples, fft_size)

    line.set_data(frequencies, spectrogram[10, :])

    image.set_data(spectrogram)
    #print(f"Updated spectrogram at {time.time()}")
    return line, image


animation = FuncAnimation(fig, update, interval=20, blit=False, cache_frame_data=False)

plt.show()