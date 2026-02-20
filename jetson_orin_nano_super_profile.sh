#!/bin/bash
# Jetson Orin Nano Super 8GB - Docker Resource Profile
# This file defines the exact Docker flags needed to constrain containers
# to match the Jetson's hardware specifications

# Hardware Specifications
# CPU: 6x ARM Cortex-A78AE @ 1.5 GHz
# RAM: 8GB LPDDR5 (unified memory, shared with GPU)
# GPU: 1024 CUDA cores, Ampere architecture (SM87)
# Memory Model: Unified (no separate swap)

# Docker Resource Flags
# Note: Using 7GB instead of 8GB to account for:
# - Docker overhead (~500MB)
# - Jetson OS overhead (~500MB-1GB)
# - More realistic available memory for applications on real hardware
JETSON_PLATFORM="linux/arm64"
JETSON_MEMORY="7g"
JETSON_MEMORY_SWAP="7g"  # Setting swap equal to memory effectively disables swap
JETSON_CPUS="6"
JETSON_CPU_SHARES="1024"  # Default weight, can adjust for priority

# Example Docker Run Command
# docker run \
#   --platform $JETSON_PLATFORM \
#   --memory=$JETSON_MEMORY \
#   --memory-swap=$JETSON_MEMORY_SWAP \
#   --cpus=$JETSON_CPUS \
#   --name jetson-sim \
#   your-image:tag

echo "Jetson Orin Nano Super 8GB Resource Profile"
echo "============================================"
echo "Platform:      $JETSON_PLATFORM"
echo "Memory:        $JETSON_MEMORY (accounts for OS overhead)"
echo "Memory Swap:   $JETSON_MEMORY_SWAP (unified memory, swap disabled)"
echo "CPU Cores:     $JETSON_CPUS"
echo ""
echo "Use these flags in all Jetson simulation containers."
