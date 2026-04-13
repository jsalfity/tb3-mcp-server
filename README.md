# tb3-mcp-server

MCP server that exposes a **BT.CPP skill library** for composing behavior trees on a TurtleBot3 in a ROS 2 / Nav2 / Gazebo simulation. An AI agent connects to this server to generate, validate, and submit BT XML files that run on the robot.

## Skill Library

| Skill | Type | Description |
|-------|------|-------------|
| `GoToPose` | Navigation | Drive to a named map location via Nav2 |
| `Rotate` | Navigation | Spin in place by `target_yaw` radians via Nav2 `/spin` |
| `LookForObject` | Vision | Single camera snapshot HSV blob detection |
| `DetectLive` | Vision | Continuous HSV blob detection — returns RUNNING until object found (for Parallel nodes) |
| `ApproachObject` | Vision | Visual P-control: center object and drive forward until `stop_size_px` reached |
| `SetLocations` | Utility | Load YAML locations file onto the blackboard |
| `GetLocationFromQueue` | Utility | Pop next location from the blackboard queue |

Supported colors: `red`, `green`, `blue`

### Standard scan pattern

```xml
<Parallel success_count="1" failure_count="1">
  <Inverter><Rotate target_yaw="6.28"/></Inverter>
  <DetectLive target_color="{target_color}"/>
</Parallel>
```

Spins 360° while watching the camera. Succeeds when object is detected, fails when rotation completes without detection.

## Install

```bash
pip install -e .
```

Requires `bt-mcp-server` to be installed in the same environment.

## Run

```bash
# stdio (for MCP client config)
tb3-mcp-server --transport stdio

# HTTP (for browser / curl testing)
tb3-mcp-server --transport streamable-http --host 0.0.0.0 --port 9000
```

Options:
- `--locations-file` — path to `sim_house_locations.yaml` (defaults to `~/Documents/dev/ros2_ws/...`)
- `--generated-dir` — output directory for generated XMLs and submissions log (default: `./generated`)

## Structure

```
tb3_mcp/
  server.py        # Entry point — wires providers into BTMCPServer
  providers.py     # TB3-specific skill, schema, world, and rootstock providers
  validation.py    # Port validation for all 7 skills
  data/
    skills.yaml         # Skill descriptions and port schemas
    bt_schema.yaml      # BT structure rules and node catalog
    rootstocks/         # Pre-built subtree XML templates
      rotate_scan.xml
      search_all_locations.xml
      search_and_approach.xml
```

## C++ Skill Implementations

The C++ BT.CPP node implementations live in the companion ROS 2 workspace:

- `ros2_ws/src/turtlebot3_behavior_demos/tb_autonomy/src/navigation_behaviors.cpp`
- `ros2_ws/src/turtlebot3_behavior_demos/tb_autonomy/src/vision_behaviors.cpp`
