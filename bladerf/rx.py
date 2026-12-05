from bladerf import _bladerf
import numpy as np
import matplotlib.pyplot as plt
import time
from scipy.ndimage import median_filter

sample_rate = 50e6
#bandwidth = sample_rate // 2
bandwidth = 56e6
#center_freq = 915e6
#center_freq = 100e6
#center_freq = 2450e6
center_freq = 100e6

RXgain = 50

bytes_per_sample = 4 # int16
num_buffers = 16
num_transfers = 8
#buffer_size = 8192 # must be a multiple of 1024
buffer_size = 65536
num_samples = num_buffers * num_transfers * buffer_size // bytes_per_sample

#sdrname = "3e32"
#sdr = _bladerf.BladeRF(device_identifier=f"*:serial={sdrname}")
sdr = _bladerf.BladeRF()
power = sdr.get_power_source()
sdrname = sdr.devinfo.serial_str
print(f"Power source for {sdrname}: {power}")

ch = 0
sdr_rx = sdr.Channel(_bladerf.CHANNEL_RX(ch))
sdr_rx.sample_rate = sample_rate
sdr_rx.bandwidth =  bandwidth
sdr_rx.gain_mode = _bladerf.GainMode.Manual 
sdr_rx.gain = RXgain
#sdr_rx.gain_mode = _bladerf.GainMode.FastAttack_AGC

x = np.zeros(num_samples, dtype=np.complex64) # сховище для IQ-вибірок
raw = np.empty((buffer_size, 2), dtype=np.int16) # I/Q int16-пари


sdr.sync_config(layout = _bladerf.ChannelLayout.RX_X1, 
    fmt = _bladerf.Format.SC16_Q11, 
    num_buffers    = num_buffers,
    buffer_size    = buffer_size, 
    num_transfers  = num_transfers,
    stream_timeout = 1000)
#sdr.set_bias_tee(0, True)

sdr_rx.frequency = int (center_freq) 
x = np.zeros(num_samples, dtype=np.complex64)
raw = np.empty((buffer_size, 2), dtype=np.int16)

def bladerf_capture_samples(sdr, sdr_rx, raw, out, num_samples, samples_per_buffer):
    num_samples_read = 0
    cnt = 0

    sdr_rx.enable = True
    while num_samples_read < num_samples:
        num = min(samples_per_buffer, num_samples - num_samples_read)
        sdr.sync_rx(raw, num)
        samples = (raw[:, 0] + 1j * raw[:, 1]) / 2048.0
        out[num_samples_read:num_samples_read + num] = samples[0:num]
        num_samples_read += num
        cnt += 1

    sdr_rx.enable = False
    return num_samples_read, cnt

cnt = 0
start_time = time.perf_counter()
num_samples_read, cnt = bladerf_capture_samples(sdr, sdr_rx, raw, x, num_samples, buffer_size // bytes_per_sample)
stop_time = time.perf_counter()
elepsed = stop_time - start_time
print(f"Time elapsed: {elepsed:.3f} seconds")

print(f"Total samples read: {num_samples_read} from {num_samples} requested")
print(len(x), "samples read")
print(cnt, "buffers read")


fft_size = 4096
#fft_size = 1024
num_rows = num_samples_read // fft_size
print(f"fft_size: {fft_size}, num_rows: {num_rows}, num_samples_read: {num_samples_read}")
spectrogram = np.zeros((num_rows, fft_size))
window = np.hanning(fft_size)
window_gain = np.sum(window)


def fft_amplitude(frame: np.ndarray) -> np.ndarray:
    #windowed_frame = frame * window
    windowed_frame = frame 
    windowed_frame = np.abs(np.fft.fftshift(np.fft.fft(windowed_frame)))
    #windowed_frame = median_filter(windowed_frame, size=5) #/ window_gain
    return windowed_frame #/ window_gain


#print(f"spectrogram.shape: {spectrogram.shape}, x.shape: {x.shape}, num_rows: {num_rows}, fft_size: {fft_size}")
for i in range(num_rows):

    frame = x[i * fft_size:(i + 1) * fft_size]
    amplitude = fft_amplitude(frame)
    amp_log = 10 * np.log10(amplitude ** 2)
    #signal_sweep.append(np.maximum(amp_log, 0))

    spectrogram[i, :] = amp_log


extent = [(center_freq + sample_rate / -2) / 1e6, (center_freq + sample_rate / 2) / 1e6, len(x)/sample_rate, 0]

#plt.imshow(spectrogram, aspect='auto', extent=extent)


vmin, vmax = np.percentile(spectrogram, [5, 99.5])
plt.figure(figsize=(15, 4))
plt.imshow(
    spectrogram,
    aspect="auto",
    extent=extent,
    cmap="viridis",
    vmin=vmin,
    vmax=vmax,
    interpolation="nearest",
)

#plt.colorbar(label="Power [dB]")
plt.xlabel("Frequency [MHz]")
plt.ylabel("Time [s]")
plt.show()
