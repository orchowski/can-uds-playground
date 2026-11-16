#!/bin/bash

set -euo pipefail
sudo modprobe vcan      # virtual CAN kernel module
sudo modprobe can-isotp # here is a module to automatically split data into multiple frames to send more than 8 bytes - totally transparent from the code perspective - kernel automatically splits and joins data

sudo ip link add dev vcan0 type vcan 2>/dev/null || true
sudo ip link set up vcan0
ip -details link show vcan0
