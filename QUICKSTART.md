# 🚀 Quick Start Guide - Crazyflie MCP Server

Get your Crazyflie drones flying with Claude Code in 5 minutes!

## Prerequisites

- Python 3.8+
- Crazyradio 2.0 USB dongle
- Crazyflie 2.1+ drone(s)

## Installation (Windows, Linux, macOS)

### Step 1: Clone or Download
```bash
cd ~/your-projects-folder
# Download or git clone this repository
cd crazyflight_mcp
```

### Step 2: Create Virtual Environment (Recommended)
```bash
# Windows
python -m venv venv
venv\Scripts\activate

# Linux/macOS
python3 -m venv venv
source venv/bin/activate
```

### Step 3: Install Dependencies
```bash
pip install -r requirements.txt
```

### Step 4: Verify Installation
```bash
python test_imports.py
```

You should see:
```
✓ All tests passed! Server is ready to use.
```

## Running the Server

### Step 1: Plug in Crazyradio 2.0
Connect the USB dongle to your computer.

### Step 2: Start the Server
```bash
python mcp_server.py
```

You should see:
```
INFO: Crazyflie MCP Server initialized
INFO: USB watching started
INFO: Crazyflie MCP Server is running
```

### Step 3: Power On Drone(s)
Turn on your Crazyflie drone(s).

The server is now ready for Claude Code commands!

## Using with Claude Code

Once the server is running, you can use Claude Code to:

### Scan for Drones
```
"Scan for available drones"
→ Returns list of detected drones
```

### Connect to a Drone
```
"Connect to the drone at radio://0/80/2M/E7E7E7E7E7"
→ Establishes connection
```

### Takeoff and Land
```
"Make the drone takeoff to 0.5 meters"
→ Automatic takeoff

"Land the drone"
→ Automatic landing
```

### Flight Movements
```
"Move the drone to position (1, 0.5, 0.8)"
→ Goes to absolute position

"Move the drone forward 1 meter"
→ Relative movement
```

### Get Telemetry
```
"Show me the drone's battery, position, and sensors"
→ Complete telemetry snapshot
```

### Emergency
```
"Emergency stop all drones"
→ Immediate motor cutoff (safety critical!)
```

## Common Commands

| Task | Command |
|------|---------|
| List drones | `cf_scan_drones()` |
| Connect | `cf_connect(uri="radio://...")` |
| Takeoff | `flight_takeoff(uri="...", height_m=0.5)` |
| Land | `flight_land(uri="...")` |
| Go to position | `flight_goto(uri="...", x=1, y=0.5, z=0.8)` |
| Get position | `flight_get_position(uri="...")` |
| Get telemetry | `log_get_telemetry(uri="...")` |
| Emergency stop | `flight_emergency_stop()` |

## Troubleshooting

### Crazyradio Not Detected

**Windows:**
```bash
# Check Device Manager for USB devices
# Look for "Crazyradio PA" or similar
```

**Linux:**
```bash
lsusb | grep Bitcraze
# Should show "Bitcraze AB Crazyradio 2.0"
```

**macOS:**
```bash
system_profiler SPUSBDataType | grep -i bitcraze
```

### No Drones Found

1. **Make sure drones are powered on**
2. **Check batteries** - Low battery drones won't respond
3. **Increase scan timeout** - Use `cf_scan_drones(timeout_seconds=10)`
4. **Try specific channels** - Use `cf_scan_drones(channels=[80, 100])`

### Connection Issues

```bash
# Check for errors
tail -f crazyflie_mcp.log

# Reset USB connection (Linux)
sudo systemctl restart usbmuxd
```

### cflib Not Installed

```bash
pip install cflib
# If that fails, try with specific version
pip install cflib==0.1.25
```

## Example: Complete Flight Sequence

With Claude Code, you can say:

```
"Let's do a test flight:
1. Scan for drones
2. Connect to the first one
3. Takeoff to 0.5m
4. Move forward 1 meter
5. Show me the current position
6. Land
7. Disconnect"
```

Claude will execute:
1. `cf_scan_drones()`
2. `cf_connect(uri="...")`
3. `flight_takeoff(uri="...", height_m=0.5)`
4. `flight_move_distance(uri="...", forward_m=1)`
5. `flight_get_position(uri="...")`
6. `flight_land(uri="...")`
7. `cf_disconnect(uri="...")`

## Configuration

Edit `config.yaml` to customize:

```yaml
mcp_crazyflie:
  safety:
    max_flight_height_m: 2.5      # Change max height
    battery_warning_threshold_v: 3.2  # Battery alarm level

  mocap:
    enabled: true              # Enable Motion Capture
    system: "optitrack"        # System type
```

## File Structure

```
crazyflight_mcp/
├── mcp_server.py          ← Run this file
├── config.yaml            ← Configuration
├── requirements.txt       ← Dependencies
├── test_imports.py        ← Run tests
│
├── core/                  ← USB, connection, state
├── controllers/           ← Flight, logging, AI
├── utils/                 ← Validators, converters
│
├── README.md              ← Full documentation
├── IMPLEMENTATION_SUMMARY.md  ← Architecture
└── QUICKSTART.md          ← This file
```

## Next Steps

1. ✅ **Run the server** and connect with Claude Code
2. 📚 **Read README.md** for full documentation
3. 🔧 **Explore config.yaml** for customization
4. 🚁 **Start flying!** with Claude Code commands

## Getting Help

1. Check the **logs**: `tail -f crazyflie_mcp.log`
2. Run **diagnostics**: `diag_get_error_log()`
3. Review **documentation**: `doc.md`
4. Check **README.md** for FAQs

## Safety First! ⚠️

- Always test in a **safe flying space** (large room, outdoor area)
- Keep people and objects clear of the drone
- Have a **charged LiPo battery** (not too old)
- Test each new command in **manual mode first**
- Keep the **emergency stop** command ready
- Never fly **high or near obstacles**

## Getting Started with Claude Code

Once the server is running:

1. Open your **IDE/editor** with Claude Code plugin
2. Connect to the **MCP server** (if not auto-connected)
3. Start asking Claude to **control your drones**!

Example:
```
"What drones are available?"
"Connect to the closest one and tell me its battery level"
"Make it takeoff and hover at 1 meter"
"Send it to position (0.5, 0.5, 1)"
```

Enjoy flying! 🚁✨
