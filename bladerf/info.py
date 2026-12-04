""" Example lists all bladerf devices and gets it's basic parameters
"""

from bladerf import _bladerf
import tree

class bladerf_info:

    def __init__(self):
        self.cf = tree.node("libbladeRF version:", _bladerf.version()) # v2.5.0
        #self.cf.add("Backend", _bladerf.Backend) 
        self.cf.add("Platform", _bladerf.platform) 
        for device in _bladerf.get_device_list():
            self.add_device_info(device)

    def add_range_info(self, parent, name, range_obj):
        range_node = parent.add(name)
        range_node.add("min", range_obj.min)
        range_node.add("max", range_obj.max)
        range_node.add("step", range_obj.step)
        range_node.add("scale", range_obj.scale)
        return range_node

    def add_gain_mode_info(self, parent, gain_modes):
        gain_modes_node = parent.add("Gain modes")
        for gain_mode in gain_modes:
            gain_modes_node.add(gain_mode)
        return gain_modes_node

    def add_device_info(self, device):
        dev_node = self.cf.add("BladeRF device", device.instance)
        serial_str = device.serial_str
        #dev_node.add("Serial", device.serial_str) #string
        #dev_node.add("Serial", device.serial) # bytes
        usb_bus = device.usb_bus
        usb_addr = device.usb_addr

        sdr = _bladerf.BladeRF(devinfo=device)
        #sdr = _bladerf.BladeRF(device_identifier=f"*:serial={device.serial_str}")
        #sdr = _bladerf.BladeRF(device_identifier=f"*:serial={device.serial_str[0:4]}") # only first 4 characters of serial
        dev_node.add("Board name", sdr.get_board_name())
        dev_node.add("Serial", sdr.get_serial())
        dev_node.add("Firmware version", sdr.get_fw_version())
        dev_node.add("FPGA version", sdr.get_fpga_version())
        dev_node.add("FPGA size", sdr.get_fpga_size())        
        dev_node.add("Power source", sdr.get_power_source())
        dev_node.add("Bus power", sdr.bus_power)
        dev_node.add("Bus voltage", sdr.bus_voltage)
        dev_node.add("Bus current", sdr.bus_current)
        dev_node.add("RX Channel count", sdr.get_channel_count(_bladerf.RX))
        dev_node.add("TX Channel count", sdr.get_channel_count(_bladerf.TX))    

        usb_node = dev_node.add("USB")
        usb_node.add("Bus", usb_bus)
        usb_node.add("Address", usb_addr)

        for ch in range(sdr.get_channel_count(_bladerf.RX)):
            ch_node = dev_node.add(f"RX CHANNEL {ch}")
            rx_ch = sdr.Channel(_bladerf.CHANNEL_RX(ch))

            self.add_range_info(ch_node, "Sample rate range", rx_ch.sample_rate_range)
            self.add_range_info(ch_node, "Bandwidth range", rx_ch.bandwidth_range)
            self.add_range_info(ch_node, "Frequency range", rx_ch.frequency_range)
            gain_modes = sdr.get_gain_modes(_bladerf.CHANNEL_RX(ch))
            self.add_gain_mode_info(ch_node, gain_modes)
            main_gain_range = sdr.get_gain_range(_bladerf.CHANNEL_RX(ch))
            self.add_range_info(ch_node, "Main gain range", main_gain_range)

            ch_node.add("Gain", sdr.get_gain(ch))
            ch_node.add("Gain mode", sdr.get_gain_mode(ch))
        
        sdr.close()

    def __str__(self):
        return str(self.cf)

def print_bladerf_info_old():
    print("Device info:", _bladerf.get_device_list()[0])
    sdr = _bladerf.BladeRF()
    print("libbladeRF version:", _bladerf.version()) # v2.5.0
    print("Firmware version:", sdr.get_fw_version()) # v2.4.0
    print("FPGA version:", sdr.get_fpga_version())   # v0.15.0
    rx_ch = sdr.Channel(_bladerf.CHANNEL_RX(0)) # ch: 0 or 1
    print("sample_rate_range:", rx_ch.sample_rate_range)
    print("bandwidth_range:", rx_ch.bandwidth_range)
    print("frequency_range:", rx_ch.frequency_range)
    print("gain_modes:", rx_ch.gain_modes)
    print("manual gain range:", sdr.get_gain_range(_bladerf.CHANNEL_RX(0))) # ch: 0 or 1

if __name__ == "__main__":

    bladerf_info = bladerf_info()
    print(bladerf_info)

    #print(dir(_bladerf))

    #print_bladerf_info_old()
