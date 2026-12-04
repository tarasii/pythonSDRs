from    bladerf         import _bladerf
import numpy as np
import matplotlib.pyplot as plt
import time
from scipy.ndimage import median_filter


sample_rate = 50e6
bandwidth = sample_rate // 2
#center_freq = 915e6
#center_freq = 100e6
#center_freq = 2450e6
center_freq = 125e6
RXgain = 30

num_sweeps = 118
#num_samples = int(10e3)

bytes_per_sample = 4 # int16
num_buffers = 16
num_transfers = 8
buffer_size = 8192 # must be a multiple of 1024
num_samples = num_buffers * num_transfers * buffer_size // bytes_per_sample

#SDR = _bladerf.BladeRF(device_identifier=f"*:serial={sdrname}")
SDR = _bladerf.BladeRF()
sdrname = SDR.devinfo.serial_str
power = SDR.get_power_source()
print(f"Power source for {sdrname}: {power}")

ch = 0
SDR_RX1 = SDR.Channel(_bladerf.CHANNEL_RX(ch))
SDR_RX1.sample_rate = sample_rate
SDR_RX1.bandwidth =  bandwidth
SDR_RX1.gain_mode = _bladerf.GainMode.Manual 
SDR_RX1.gain = RXgain
#SDR_RX1.gain_mode = _bladerf.GainMode.FastAttack_AGC


buf = bytearray(buffer_size * bytes_per_sample)

cnt = 0

x = np.zeros(num_samples * num_sweeps, dtype=np.complex64) # сховище для IQ-вибірок

params = []
num_samples_read_prev = 0
start_time = time.perf_counter()

for i in range(num_sweeps):
    SDR_RX1.frequency = int (center_freq) 

    SDR.sync_config(layout = _bladerf.ChannelLayout.RX_X1, 
        fmt = _bladerf.Format.SC16_Q11, 
        num_buffers    = 16,
        buffer_size    = 8192, 
        num_transfers  = 8,
        stream_timeout = 1000)
    #self.SDR.set_bias_tee(0, True)


    SDR_RX1.enable = True
    num_samples_read = 0
    while True:
        if num_samples > 0 and num_samples_read == num_samples:
            break
        elif num_samples > 0:
            num = min(len(buf) // bytes_per_sample, num_samples - num_samples_read)
        else:
            num = len(buf) // bytes_per_sample
        SDR.sync_rx(buf, num) # зчитування у буфер
        samples = np.frombuffer(buf, dtype=np.int16)
        samples = samples[0::2] + 1j * samples[1::2] # перетворення у комплексний тип
        samples /= 2048.0 # масштабування до -1...1 (використовується 12-бітний ADC)
        x[i * num_samples + num_samples_read:i * num_samples + num_samples_read + num] = samples[0:num] # збереження буфера у масиві вибірок
        num_samples_read += num
        cnt += 1

    start_idx = i * num_samples
    last_idx = i * num_samples + num_samples_read

    SDR_RX1.enable = False
    params.append( {"start_idx": start_idx, "last_idx": last_idx, "center_freq": center_freq } )


    center_freq += 50e6 # зміщення частоти на 50 MHz для наступного sweep

print("Stopping")

stop_time = time.perf_counter()
elepsed = stop_time - start_time
print(f"Time elapsed: {elepsed:.3f} seconds")

print(len(x), "samples read")
#print("First 10 samples:", x[:10])
#print("Last 10 samples:", x[-10:])
print(cnt, "buffers read")

out_smpls = []
li = []
for param in params:
    out_smpls.append(x[param["start_idx"]:param["last_idx"]])
    #print(f"Captured {param['last_idx'] - param['start_idx']} I/Q samples for center frequency {param['center_freq']/1e6} MHz")
    li.append(param['last_idx'] - param['start_idx'])

#fft_size = 2048
#num_rows = len(x) // fft_size # // — цілочисельне ділення з округленням донизу
#spectrogram = np.zeros((num_rows, fft_size))
#for i in range(num_rows):
#    spectrogram[i,:] = 10*np.log10(np.abs(np.fft.fftshift(np.fft.fft(x[i*fft_size:(i+1)*fft_size])))**2)
#extent = [(center_freq + sample_rate/-2)/1e6, (center_freq + sample_rate/2)/1e6, len(x)/sample_rate, 0]

fft_size = 4096
#fft_size = 1024
num_rows = min(li) // fft_size
print(f"fft_size: {fft_size}, num_rows: {num_rows}, last_idx: {min(li)}")
spectrogram = np.zeros((num_rows, num_sweeps * fft_size))
window = 1.0 - np.hanning(fft_size)
window_gain = np.sum(window)


def fft_amplitude(frame: np.ndarray) -> np.ndarray:
    #windowed_frame = frame * window
    windowed_frame = frame 
    windowed_frame = np.abs(np.fft.fftshift(np.fft.fft(windowed_frame)))
    windowed_frame = median_filter(windowed_frame, size=5) #/ window_gain
    return windowed_frame  #/ window_gain


#print(f"spectrogram.shape: {spectrogram.shape}, out_smpls[0].shape: {out_smpls[0].shape}, out_smpls[1].shape: {out_smpls[1].shape}, out_smpls[2].shape: {out_smpls[2].shape}, out_smpls[3].shape: {out_smpls[3].shape}")
for i in range(num_rows):
    signal_sweep = []
    for sweep in range(num_sweeps):
        frame = out_smpls[sweep][i * fft_size:(i + 1) * fft_size]
        amplitude = fft_amplitude(frame)
        amp_log = 10 * np.log10(amplitude ** 2)
        signal_sweep.append(np.maximum(amp_log, 0))
    
    spectrogram[i, :] = np.concatenate(tuple(signal_sweep))


extent = [(params[0]["center_freq"] + sample_rate / -2) / 1e6, (params[-1]["center_freq"] + sample_rate / 2) / 1e6, len(x)/sample_rate/num_sweeps, 0]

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