#!/bin/bash
# Raspberry Pi 4 (4GB) - Docker Resource Profile
# This file defines the exact Docker flags needed to constrain containers
# to match the Raspberry Pi's hardware specifications

# Hardware Specifications
# CPU: 4x ARM Cortex-A72 @ 1.5 GHz
# RAM: 4GB LPDDR4
# Architecture: ARM64 (AArch64)

# Docker Resource Flags
# Note: Using 3.5GB instead of 4GB to account for:
# - Docker overhead (~200MB)
# - Pi OS overhead (~300MB)
# - More realistic available memory for applications on real hardware
PI_PLATFORM="linux/arm64"
PI_MEMORY="3.5g"
PI_MEMORY_SWAP="3.5g"  # Setting swap equal to memory effectively disables swap
PI_CPUS="4"
PI_CPU_SHARES="768"  # Lower priority than Jetson if running on same host

# Example Docker Run Command
# docker run \
#   --platform $PI_PLATFORM \
#   --memory=$PI_MEMORY \
#   --memory-swap=$PI_MEMORY_SWAP \
#   --cpus=$PI_CPUS \
#   --name pi-sim \
#   your-image:tag

echo "Raspberry Pi 4 (4GB) Resource Profile"
echo "======================================"
echo "Platform:      $PI_PLATFORM"
echo "Memory:        $PI_MEMORY (accounts for OS overhead)"
echo "Memory Swap:   $PI_MEMORY_SWAP (swap disabled)"
echo "CPU Cores:     $PI_CPUS"
echo ""
echo "Use these flags in all Raspberry Pi simulation containers."
