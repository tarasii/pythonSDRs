To install bladeRF for python on windows:

Insralling drivers: https://github.com/Nuand/bladeRF/releases/download/2025.10/bladeRF-win-installer-2025.10.exe

git clone --depth 1 https://github.com/Nuand/bladeRF.git
cd bladeRF/host

cmake


copy bladeRF.dll to C:\bladerf folder
add C:\bladerf folder to system variables PATH
win+r sysdm.cpl

pip install setuptools
cd ../libraries/libbladeRF_bindings/python
python3 setup.py install

Updating bladeRF firmware:

wget -O bladeRF_fw_latest.img https://www.nuand.com/fx3/bladeRF_fw_latest.img
wget -O hostedxA4-latest.rbf https://www.nuand.com/fpga/hostedxA4-latest.rbf

bladeRF-cli -f bladeRF_fw_latest.img
bladeRF-cli -L hostedxA4-latest.rbf

Updating bladeRF firmware for spetial serial:
bladeRF-cli -d "*:serial=c694d81b8f4a4830b82163b509ab4e1b" -f bladeRF_fw_latest.img
bladeRF-cli -d "*:serial=5d3332a22f8046bd8c6806498d0f41e8" -f bladeRF_fw_latest.img

bladeRF-cli -d "*:serial=c694d81b8f4a4830b82163b509ab4e1b" -L hostedxA4-latest.rbf
bladeRF-cli -d "*:serial=5d3332a22f8046bd8c6806498d0f41e8" -L hostedxA4-latest.rbf

files description:
info.py - Example lists all bladerf devices and gets it's basic parameters