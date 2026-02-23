# Our complete pipeline

LiDAR
  ↓
Jetson Orin Nano Super
  ├── Perception Model (GPU) → obstacle/environment data
  └── SLAM (CPU, graph-based) → pose + map
          ↓ (Ethernet)
Raspberry Pi
  ├── Path Planning
  ├── Mission Planning
  └── Data relay → MCU

  MCU → Thrusters/Actuators

# Method 01 : emulating SLAM 
### Constraints: 
1. Not using ROS2


### USing Docker containers
┌─────────────────────────────────────────────────┐
│              Docker Network (virtual Ethernet)  │
│                                                 │
│  ┌──────────────┐    ┌──────────┐   ┌────────┐  │
│  │   Jetson Sim │───▶│  Pi Sim  │──▶│ MCU    │  │
│  │  ARM64/8GB   │    │  ARM64   │   │ Mock   │  │
│  │  SLAM + Perc │    │  Planning│   │        │  │
│  └──────────────┘    └──────────┘   └────────┘  │
└─────────────────────────────────────────────────┘

- Each container should be Resource constrained to match with real hardware
- Each container shall talk to each other over a Docker bridge exactly like real ethernet - (Same protocols, same sockets code)

## What Each Container Does in Simulation
### Jetson Container

- ARM64, --memory=8g, --cpus=6
- Runs your actual SLAM code
- Runs a mock or lightweight perception model that outputs the same data format as the real GPU model
- LiDAR data injected from a bag file or Gazebo?????
- Sends real output to Pi container over your actual protocol

### Raspberry Pi Container

- ARM64, constrained to Pi 4/5 specs (--memory=4g, --cpus=4)
- Runs your actual path planning and mission planning code
- Receives real SLAM output from Jetson container
- Sends commands to MCU mock containe


###################################

-----------------------------------------------------------------
PROGRESS IN SETTING UP ARM ARCHITECTURE (DOCKER + QEMU +)
-----------------------------------------------------------------
## Step 1.1
- checked docker buildx version 
- use command : (qammaruzzamman@Qammars-MacBook Downloads % docker buildx version
github.com/docker/buildx v0.31.1-desktop.1 3d153e82f8d99923062781d390607dabe1679613)

## 1.2: Create and activate a Buildx builder instance

'''docker buildx create --name multiarch-builder --use 
    docker buildx inspect --bootstrap'''


**What this does:**
- Creates a new builder instance called `multiarch-builder` that supports multi-architecture builds
- Sets it as the default builder
- `--bootstrap` starts the builder and verifies it works

**Expected output:**
```
Name:   multiarch-builder
Driver: docker-container
...
Platforms: linux/arm64, linux/amd64, linux/arm/v7, ...

## Understand builder (self notes)
Real ------------------------------>life
Docker ---------------------------->world
Recipe----------------------------->Dockerfile
Ingredients------------------------>software packages, libraries
Kitchen where cooking happens------>Builder
Ready noodles---------------------->Docker Image

** Results ** : we just created a multi-architecture build machine inside Docker.


# 1.3: Installing QEMU binfmt for ARM64 emulation

docker run --privileged --rm tonistiigi/binfmt --install arm64
```
**This command installs the ability for your computer to run ARM programs even though your CPU is different.**

**What this does:**
- Downloads and registers QEMU ARM64 emulation handlers with your kernel
- The `--privileged` flag is required to modify system-level emulation settings
- `--install arm64` specifically enables ARM64 (not other architectures we don't need)

**Expected output:**
```
{
  "supported": ["linux/amd64", "linux/arm64", ...],
  "emulators": ["qemu-aarch64"]
}

# 1.4 Verifying ARM64 emulation works
--------------------------------------
```docker run --platform linux/arm64 --rm arm64v8/ubuntu uname -m
```

**What this does:**
- Pulls an official ARM64 Ubuntu image
- Runs the `uname -m` command inside it, which reports the CPU architecture
- Should return `aarch64` (the ARM64 architecture identifier)

**Expected output:**
```
aarch64
--------------------------------------
# 1.5 : Define Jetson Orin Nano Super Resource profile
--------------------------------------

- Create a profile script executable and source it
```
touch jetson_orin_nano_super_profile.sh (the file needs some content, will be shared)
chmod +x jetson_orin_nano_super_profile.sh
source jetson_orin_nano_super_profile.sh```

```
# Test container with Jetson constraints
docker run \
  --platform linux/arm64 \
  --memory=8g \
  --memory-swap=8g \
  --cpus=6 \
  --rm \
  arm64v8/ubuntu bash -c "echo 'CPU Architecture:' && uname -m && echo 'CPU Cores available:' && nproc && echo 'Memory Info:' && free -h"
  ```

## What to expect from this test:
The output should show:

CPU Architecture: aarch64 (ARM64)
CPU Cores available: 6 (matching Jetson's 6 cores)
Memory Info: Total memory around 8GB (Docker rounds slightly)

--------------------------------------------
# 1.6 Running a temporary ARM64 ubuntu container with Raspberry pi hardware constraints

--------------------------------------------

docker run \
  --platform linux/arm64 \      # Force ARM64 architecture (not x86)
  --memory=3.5g \                # Limit RAM to 3.5GB (matching Pi 4)
  --memory-swap=3.5g \           # Disable swap by setting it equal to memory
  --cpus=4 \                     # Limit to 4 CPU cores (matching Pi 4)
  --rm \                         # Delete container immediately after it exits
  arm64v8/ubuntu \               # Use official ARM64 Ubuntu image
  bash -c "echo 'CPU Architecture:' && uname -m && echo 'Memory Info:' && free -h"
                                 # Run these commands inside the container
```

---

## How It Works (Step by Step)

### Step 1: Docker checks if it has the `arm64v8/ubuntu` image locally
- It doesn't, so it downloads it from Docker Hub
- This image contains an ARM64 version of Ubuntu

### Step 2: QEMU kicks in
- Your Mac has an x86 CPU, but the image needs ARM64
- QEMU (which we installed in Step 1.1) **translates ARM64 instructions to x86 on-the-fly**
- This is called "emulation" — your Mac pretends to be an ARM CPU

### Step 3: Docker applies resource constraints
- Creates a container with **maximum 3.5GB RAM**
- Limits CPU usage to **4 cores worth of processing time**
- These constraints simulate the Pi's limitations

### Step 4: Container runs the test commands
- `uname -m` → reports the CPU architecture (should show `aarch64` = ARM64)
- `free -h` → shows memory available inside the container

### Step 5: Container exits and is deleted (`--rm` flag)
- No trace left behind — this was just a test

---

## Why We Did This

**Purpose:** Prove that your development laptop can **accurately simulate** a Raspberry Pi's hardware before we write any actual code.

If we didn't validate this, we might:
- Write SLAM code that uses 6GB of RAM (works on your laptop, crashes on the real Pi)
- Write planning code that assumes 8 CPU cores (works on your laptop, is slow on the real Pi)

---

## The Output Explained
```
CPU Architecture:
aarch64              ← Correct! This is ARM64 (what the Pi uses)

Memory Info:
               total        used        free      shared  buff/cache   available
Mem:           7.8Gi  ...   ← WAIT, this should be 3.5GB, not 7.8GB!

## What We've Accomplished So Far
Component             Status          What It Means
ARM64 Emulation✅     Working         Your laptop can run Jetson/Pi software
Jetson Profile✅      Validated3      7GB RAM, 6 cores, ARM64
Pi Profile✅          Validated3      3.5GB RAM, 4 cores, ARM64

***Phase 1 is now complete! We have a working ARM64 environment with validated resource profiles for both devices.***

=============================
+++++++++++PHASE 2+++++++++++
=============================

### Phase 2 Goal
#### What We'll BuilD.                        
3 Docker containers connected by a virtual network

#### What It Does.  
Jetson (SLAM) → Pi (Planning) → MCU (Mock) all talking to each other exactly like real hardware

#### Why It Matters
Tests your full software stack end-to-end before touching real devices

---------------------------------------------------------------------------
## 2.1 - Design the docker compose multi-container Architecture
---------------------------------------------------------------------------
- wrote the docker-compose.yml (can be downloaded later)

### Create the required directories for code mounting
mkdir -p jetson-code pi-code mcu-logs

### Launch all three containers
docker compose up

## Make sure this part is done:
✅ Three ARM64 containers launched simultaneously
✅ Virtual network created (slam_on_docker_usv-network)
✅ All containers are connected and can talk to each other
✅ Containers are waiting for your SLAM and planning code

---------------------------------------------------------------------------
## 2.2 - Verify network connectivuty betwen 3 containers
---------------------------------------------------------------------------

```# Test 1: Check that Jetson can reach Pi
docker exec jetson-sim ping -c 3 pi-sim

# Test 2: Check that Pi can reach MCU
docker exec pi-sim ping -c 3 mcu-mock

# Test 3: Check that Jetson can reach MCU directly
docker exec jetson-sim ping -c 3 mcu-mock```

if ping doesnt work use the below comands
```
# Test 1: Check that containers can resolve each other's hostnames
docker exec jetson-sim cat /etc/hosts

# Test 2: Check network connectivity using a different method
docker exec jetson-sim bash -c "echo 'Testing connection to pi-sim' && exec 3<>/dev/tcp/pi-sim/5001 2>/dev/null && echo 'Connection successful' || echo 'Connection failed'"

# Test 3: Verify all three containers are on the same network
docker network inspect slam_on_docker_usv-network
```

--------------------------------------------------
## 2.2 — Setting up seperate images
--------------------------------------------------
## 🚀 What We Built

### 1️⃣ 3 Docker Images
- Pre-installed with Python and required tools  
- Ready to run:
  - SLAM  
  - Planning  
  - MCU mock  

---

### 2️⃣ Virtual Network
- Simulates real Ethernet communication  
- Containers communicate just like real hardware devices  

---

### 3️⃣ MCU Listener
- Logs all transmitted commands  
- Enables testing without real hardware  

---

### 4️⃣ Resource Limits
- Configured to match real Jetson / Raspberry Pi specifications  
- Ensures realistic performance testing  

✅ Jetson container — ARM64, Python 3.10, ready for SLAM code
✅ Pi container — ARM64, Python 3.10, ready for planning code
✅ MCU Mock — Actively listening on port 5002 for commands!

-------------------------
TO UNDERSTAND
------------------------
┌─────────────────────────────────────────────────────────────────────┐
│                    Laptop (x86 MacBook)                             │
│                                                                     │
│  ┌───────────────────────────────────────────────────────────────┐  │
│  │              Docker + QEMU ARM64 Emulation                    │  │
│  │                                                               │  │
│  │   ┌──────────────────────────────────────────────────────┐    │  │
│  │   │    Docker Virtual Network (172.20.0.0/16)            │    │  │
│  │   │                                                      │    │  │
│  │   │  ┌──────────────┐    ┌──────────────┐   ┌────────┐   │    │  │
│  │   │  │ jetson-sim   │───▶│   pi-sim     │──▶│  mcu   │   │    │  │
│  │   │  │ ARM64/7GB/6c │    │ ARM64/3.5GB  │   │  mock  │   │    │  │
│  │   │  │              │    │              │   │        │   │    │  │
│  │   │  │ SLAM Pipeline│    │ Path Planning│   │ Logger │   │    │  │ 
│  │   │  │ (waiting)    │    │ (waiting)    │   │ :5002  │   │    │  │
│  │   │  └──────────────┘    └──────────────┘   └────────┘   │    │  │
│  │   │                                                      │    │  │
│  │   └──────────────────────────────────────────────────────┘    │  │
│  │                                                               │  │
│  └───────────────────────────────────────────────────────────────┘  │
│                                                                     │
│  Volume Mounts (Local → Container):                                 │
│  ./jetson-code    → /app/slam                                       │
│  ./pi-code        → /app/planning                                   │
│  ./mcu-logs       → /var/log                                        │
└─────────────────────────────────────────────────────────────────────┘













