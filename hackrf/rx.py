from python_hackrf import pyhackrf  # type: ignore
import matplotlib.pyplot as plt
import numpy as np
import time

# These settings should match the hackrf_transfer example used in the textbook, and the resulting waterfall should look about the same
recording_time = 0.01  # seconds
center_freq = 110e6  # Hz
#center_freq = 2450e6  # Hz
sample_rate = 20e6
#sample_rate = 10e6
#baseband_filter = 7.5e6
#baseband_filter = 15e6
baseband_filter = 30e6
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

num_samples = int(3 * recording_time * sample_rate)
samples = np.zeros(num_samples, dtype=np.complex64)
last_idx = 0
num_rx = 0

def rx_callback(device, buffer, buffer_length, valid_length):  # this callback function always needs to have these four args
    global samples, last_idx, num_rx
    num_rx += 1

    accepted = valid_length // 2
    accepted_samples = buffer[:valid_length].astype(np.int8) # -128 to 127
    accepted_samples = accepted_samples[0::2] + 1j * accepted_samples[1::2]  # Convert to complex type (de-interleave the IQ)
    accepted_samples /= 128 # -1 to +1
    samples[last_idx: last_idx + accepted] = accepted_samples

    last_idx += accepted

    return 0

print('is_streaming', sdr.pyhackrf_is_streaming())

sdr.set_rx_callback(rx_callback)
sdr.pyhackrf_start_rx()

sleep_start = time.perf_counter()
#time.sleep(recording_time)
while not last_idx:
    time.sleep(0.001)  # sleep for 1 ms to avoid busy waiting
sleep_elapsed = time.perf_counter() - sleep_start

sdr.pyhackrf_stop_rx()
print(f"Sleep elapsed: {sleep_elapsed:.6f} seconds")

sdr.pyhackrf_close()
pyhackrf.pyhackrf_exit()

print(f"Number of received packets: {num_rx}, Captured {last_idx} from possible {len(samples)} I/Q samples")

fft_size = 1024
#fft_size = 2048
#fft_size = 4096
#fft_size = 8192
#num_rows = len(samples) // fft_size

window = np.hanning(fft_size)
#window = [1.0] * fft_size  # no windowing
window_gain = np.sum(window)

def fft_amplitude(frame: np.ndarray) -> np.ndarray:
    windowed_frame = frame * window
    return np.abs(np.fft.fftshift(np.fft.fft(windowed_frame))) #/ window_gain

def fft_amplitude1(frame: np.ndarray) -> np.ndarray:
    return np.abs(np.fft.fftshift(np.fft.fft(frame))) 

num_rows = last_idx // fft_size
spectrogram = np.zeros((num_rows, fft_size))
for i in range(num_rows):
    spectrogram[i, :] = 10 * np.log10(fft_amplitude1(samples[i * fft_size:(i+1) * fft_size]) ** 2)
    #spectrogram[i, :] = 10 * np.log10(np.abs(np.fft.fft(samples[i * fft_size:(i+1) * fft_size])[0:]) ** 2)
    #spectrogram[i, :] = np.abs(np.fft.fft(samples[i * fft_size:(i+1) * fft_size])) 
    #spectrogram[i, :] = np.abs(np.fft.fftshift(np.fft.fft(samples[i * fft_size:(i+1) * fft_size])))
#extent = [(center_freq + sample_rate / -2) / 1e6, (center_freq + sample_rate / 2) / 1e6, len(samples) / sample_rate, 0]
extent = [(center_freq + sample_rate / -2) / 1e6, (center_freq + sample_rate / 2) / 1e6, sleep_elapsed, 0]

plt.figure(0)
vmin, vmax = np.percentile(spectrogram, (5, 99))
plt.imshow(spectrogram, aspect='auto', extent=extent, vmin=vmin, vmax=vmax,) # type: ignore
plt.xlabel("Frequency [MHz]")
plt.ylabel("Time [s]")


i = 10
zz = 10 * np.log10(fft_amplitude1(samples[i * fft_size:(i+1) * fft_size]) ** 2)

#plt.figure(2)
#plt.plot(zz)


plt.show()