""" Example lists all bladerf devices and gets it's basic parameters
"""

from bladerf import _bladerf

def print_range(in_range):
    print("            min  ", in_range.min)
    print("            max  ", in_range.max)
    print("            step ", in_range.step)
    print("            scale", in_range.scale)
    print("")

def print_gain_mode(gain_modes):
    for gain_mode in gain_modes:
        print("           ", gain_mode)
    print("")
    
def print_ch_info(sdr, ch):
    rx_ch = sdr.Channel(_bladerf.CHANNEL_RX(ch))
    
    #print("sample_rate_range:", rx_ch.sample_rate_range)
    print("        Sample rate range:")
    print_range(rx_ch.sample_rate_range)
    
    #print("bandwidth_range:", rx_ch.bandwidth_range)
    print("        Bandwidth range:")
    print_range(rx_ch.bandwidth_range)
    
    #print("    Frequency range:", rx_ch.frequency_range)
    print("        Frequency range:")
    print_range(rx_ch.frequency_range)
    
    gain_modes = sdr.get_gain_modes(_bladerf.CHANNEL_RX(ch))
    #print("gain modes:", gain_modes) 
    print("        Gain modes:") 
    print_gain_mode(gain_modes)

    main_gain_range = sdr.get_gain_range(_bladerf.CHANNEL_RX(ch))
    #print("manual gain range:", main_gain_range) 
    print("        Manual gain range:")
    print_range(main_gain_range)

def print_device_info(device):
    print(f"    Instance: {device.instance}") 
    #print(f"    Serial: {device.serial}") #bytes 
    print(f"    Serial: {device.serial_str}") # str
    print(f"    USB:")
    print(f"        bus: {device.usb_bus}") 
    print(f"        address: {device.usb_addr}")
    print("")
    sdr = _bladerf.BladeRF(devinfo=device)
    #sdr = _bladerf.BladeRF(device_identifier=f"*:serial={device.serial_str}")
    #sdr = _bladerf.BladeRF(device_identifier=f"*:serial={device.serial_str[0:4]}") # only first 4 characters of serial
    #print("Device info:",  sdr.devinfo) #serial, usb_bus, usb_addr, instance
    print("    Firmware version:", sdr.get_fw_version()) # v2.4.0
    print("    FPGA version:", sdr.get_fpga_version())   # v0.15.0

    for ch in [0, 1]:
        print(f"    RX CHANNEL {ch}:")
        print_ch_info(sdr, ch)

    sdr.close()
    print()

if __name__ == "__main__":
    print("libbladeRF version:", _bladerf.version()) # v2.5.0
    print("BladeRF devices:")
    for device in _bladerf.get_device_list():
        print_device_info(device)
    
    print()

