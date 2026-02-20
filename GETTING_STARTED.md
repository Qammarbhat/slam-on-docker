# USV SLAM Simulation - Getting Started Guide

Quick setup guide for running the USV simulation environment on your laptop.

---

## Prerequisites

- **Docker Desktop** installed
- **macOS, Linux, or Windows** with WSL2
- **8GB+ RAM** allocated to Docker

---

## One-Time Setup

### Step 1: Enable ARM64 Emulation

```bash
docker run --privileged --rm tonistiigi/binfmt --install arm64
```

Verify it works:
```bash
docker run --platform linux/arm64 --rm arm64v8/ubuntu uname -m
# Should output: aarch64
```

---

### Step 2: Clone/Download Project Files

Your project directory should have:
```
slam_on_docker/
├── docker-compose.yml
├── Dockerfile.jetson
├── Dockerfile.pi
├── Dockerfile.mcu
├── mcu_mock_listener.py
├── jetson-code/          (create if missing)
├── pi-code/              (create if missing)
└── mcu-logs/             (create if missing)
```

Create missing directories:
```bash
mkdir -p jetson-code pi-code mcu-logs
```

---

### Step 3: Build Container Images

```bash
cd slam_on_docker
docker compose build
```

This takes 3-5 minutes. You only do this once (or when Dockerfiles change).

---

## Daily Usage

### Start the Simulation

```bash
docker compose up
```

You should see:
```
jetson-sim  | === Jetson Orin Nano Super SLAM Container ===
pi-sim      | === Raspberry Pi 4 Planning Container ===
mcu-mock    | MCU Mock ready and listening on port 5002
```

Press `Ctrl+C` to stop.

---

### Run in Background (Recommended)

```bash
# Start
docker compose up -d

# Check status
docker ps

# View logs
docker logs jetson-sim
docker logs pi-sim
docker logs mcu-mock

# Stop
docker compose down
```

---

## Adding Your Code

### SLAM Code (Jetson)
1. Put your SLAM code in `jetson-code/`
2. It appears in the container at `/app/slam/`
3. Run it: `docker exec -it jetson-sim python3 /app/slam/your_slam.py`

### Planning Code (Pi)
1. Put your planning code in `pi-code/`
2. It appears in the container at `/app/planning/`
3. Run it: `docker exec -it pi-sim python3 /app/planning/your_planner.py`

### View MCU Logs
Commands sent to the MCU are logged in `mcu-logs/mcu_commands.log`

---

## Testing Inter-Container Communication

```bash
# Test Pi → MCU connection
docker exec -it pi-sim python3 /app/planning/test_pi_to_mcu.py
```

You should see commands logged in the MCU container output.

---

## Architecture Overview

```
┌─────────────────────────────────────────┐
│         Docker Virtual Network          │
│                                         │
│  Jetson (SLAM)  →  Pi (Planning)  →  MCU│
│  ARM64 / 7GB       ARM64 / 3.5GB   Mock │
│  6 cores           4 cores              │
└─────────────────────────────────────────┘
```

**Network:**
- Jetson IP: 172.20.0.2
- Pi IP: 172.20.0.3
- MCU IP: 172.20.0.4

**Ports:**
- Jetson SLAM output: 5000
- Pi SLAM input: 5001
- MCU commands: 5002

---

## Troubleshooting

### "No services to build"
Your docker-compose.yml is outdated. Make sure it has `build:` sections.

### "Platform not found"
Run the ARM64 emulation command again:
```bash
docker run --privileged --rm tonistiigi/binfmt --install arm64
```

### Out of memory
Increase Docker Desktop memory limit:
- Open Docker Desktop → Settings → Resources
- Set Memory to at least 10GB

### Containers won't start
```bash
# Clean up and rebuild
docker compose down
docker system prune -f
docker compose build
docker compose up
```

---

## Quick Command Reference

```bash
# Start
docker compose up          # with logs
docker compose up -d       # background

# Stop
docker compose down

# Rebuild (after changing Dockerfiles)
docker compose build

# Shell access
docker exec -it jetson-sim bash
docker exec -it pi-sim bash

# View logs
docker logs -f jetson-sim

# Network info
docker network inspect slam_on_docker_usv-network
```

---

## What's Simulated vs Real

**Simulated:**
- ✅ ARM64 CPU architecture
- ✅ Memory and CPU constraints
- ✅ Network communication between devices

**Not Simulated (validate on real hardware):**
- ❌ CUDA/GPU acceleration
- ❌ Real sensor timing and noise
- ❌ Actual marine environment conditions

---

## Next Steps

1. Add your SLAM code to `jetson-code/`
2. Add your planning code to `pi-code/`
3. Create sensor data injectors (Phase 3)
4. Benchmark your algorithms under constraints
5. Deploy to real hardware when ready

---

*For questions, refer to the full documentation in the project repo.*
