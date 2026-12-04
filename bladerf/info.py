""" Example lists all bladerf devices and gets it's basic parameters
"""

from bladerf import _bladerf


print("libbladeRF version:", _bladerf.version()) # v2.5.0
print("BladeRF devices:")
for device in _bladerf.get_device_list():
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
        rx_ch = sdr.Channel(_bladerf.CHANNEL_RX(ch)) # задайте 0 або 1
        #print("sample_rate_range:", rx_ch.sample_rate_range)
        print("        Sample rate range:")
        print("            min  ", rx_ch.sample_rate_range.min)
        print("            max  ", rx_ch.sample_rate_range.max)
        print("            step ", rx_ch.sample_rate_range.step)
        print("            scale", rx_ch.sample_rate_range.scale)
        print("")
        #print("bandwidth_range:", rx_ch.bandwidth_range)
        print("        Bandwidth range:")
        print("            min  ", rx_ch.bandwidth_range.min)
        print("            max  ", rx_ch.bandwidth_range.max)
        print("            step ", rx_ch.bandwidth_range.step)
        print("            scale", rx_ch.bandwidth_range.scale)
        print("")
        #print("    Frequency range:", rx_ch.frequency_range)
        print("        Frequency range:")
        print("            min  ", rx_ch.frequency_range.min)
        print("            max  ", rx_ch.frequency_range.max)
        print("            step ", rx_ch.frequency_range.step)
        print("            scale", rx_ch.frequency_range.scale)
        print("")

        gain_modes = sdr.get_gain_modes(_bladerf.CHANNEL_RX(ch))
        #print("gain modes:", gain_modes) 
        print("        Gain modes:") 
        for gain_mode in gain_modes:
            print("           ", gain_mode)
        print("")

        main_gain_range = sdr.get_gain_range(_bladerf.CHANNEL_RX(ch))
        #print("manual gain range:", main_gain_range) 
        print("        Manual gain range:")
        print("            min  ", main_gain_range.min)
        print("            max  ", main_gain_range.max)
        print("            step ", main_gain_range.step)
        print("            scale", main_gain_range.scale)
        print("")

    sdr.close()
    print()
    
print()



