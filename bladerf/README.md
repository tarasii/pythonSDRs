- Windows bladeRF instalation for python: https://github.com/Nuand/bladeRF/wiki/Building-libbladeRF-for-Windows

Installing drivers: https://github.com/Nuand/bladeRF/releases/download/2025.10/bladeRF-win-installer-2025.10.exe

Download the latest Windows binary release of [libusb](https://github.com/libusb/libusb/releases) , including development headers.  [Version 1.0.30](https://github.com/libusb/libusb/releases/download/v1.0.30/libusb-1.0.30.7z).

Installing [pthreads-win32](https://www.sourceware.org/pthreads-win32/)

Installing [CMake](http://www.cmake.org/cmake/resources/software.html) 

Building with CMake and Visual Studio Community 2017
```bash
git clone --depth 1 https://github.com/Nuand/bladeRF.git
cd bladeRF/host
```

copy bladeRF.dll to C:\bladerf folder

add C:\bladerf folder to system variables PATH

win+r sysdm.cpl

```bash
pip install setuptools
cd ../libraries/libbladeRF_bindings/python
python3 setup.py install
```

- Linux bladeRF instalation for python: https://pysdr.org/ukraine/content-ukraine/bladerf

```bash
sudo apt update
sudo apt install cmake python3-pip libusb-1.0-0
cd ~
git clone --depth 1 https://github.com/Nuand/bladeRF.git
cd bladeRF/host
mkdir build && cd build
cmake ..
make -j8
sudo make install
sudo ldconfig
cd ../libraries/libbladeRF_bindings/python
sudo python3 setup.py install
```

- to check bladeRF successfully installed
```bash
bladeRF-cli - p
```

- to check bladeRF successfully installed for python
```python
import bladerf
bladerf.BladeRF()
exit()
```
- Updating bladeRF firmware:
```bash
wget -O bladeRF_fw_latest.img https://www.nuand.com/fx3/bladeRF_fw_latest.img
wget -O hostedxA4-latest.rbf https://www.nuand.com/fpga/hostedxA4-latest.rbf
bladeRF-cli -f bladeRF_fw_latest.img
bladeRF-cli -L hostedxA4-latest.rbf
```

- Updating bladeRF firmware for spetial serial:
```bash
bladeRF-cli -d "*:serial=c694d81b8f4a4830b82163b509ab4e1b" -f bladeRF_fw_latest.img
bladeRF-cli -d "*:serial=5d3332a22f8046bd8c6806498d0f41e8" -f bladeRF_fw_latest.img
bladeRF-cli -d "*:serial=c694d81b8f4a4830b82163b509ab4e1b" -L hostedxA4-latest.rbf
bladeRF-cli -d "*:serial=5d3332a22f8046bd8c6806498d0f41e8" -L hostedxA4-latest.rbf
```
- files description:

info.py - Example lists all bladerf devices and gets it's basic parameters