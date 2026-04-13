"""TB3 MCP server entry point."""

import argparse
from pathlib import Path

from bt_mcp.config import ServerValidationConfig
from bt_mcp.server import BTMCPServer

from .providers import TB3BTSchemaProvider, TB3RootstocksProvider, TB3SkillProvider, TB3WorldProvider

_DEFAULT_LOCATIONS_FILE = (
    Path.home()
    / "Documents/dev/ros2_ws/src/turtlebot3_behavior_demos/tb_worlds/maps/sim_house_locations.yaml"
)


def create_server(
    locations_file: Path = _DEFAULT_LOCATIONS_FILE,
    generated_dir: Path | None = None,
) -> BTMCPServer:
    """Create and return the TB3 MCP server instance."""
    generated_dir = generated_dir or Path("generated")
    xmls_dir = generated_dir / "xmls"

    return BTMCPServer(
        server_name="tb3",
        skill_provider=TB3SkillProvider(),
        bt_schema_provider=TB3BTSchemaProvider(),
        world_entities_provider=TB3WorldProvider(locations_file=locations_file),
        rootstocks_provider=TB3RootstocksProvider(),
        config=ServerValidationConfig(
            bt_format="xml",
            generated_dir=xmls_dir,
            submission_file=generated_dir / "submissions.jsonl",
            expose_validate_tool=True,
            expose_rootstocks=True,
            check_vocabulary=False,
            send_static_enforce=False,
        ),
        location_param_names=["loc"],
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="TB3 BT.CPP XML MCP server")
    parser.add_argument(
        "--locations-file",
        type=Path,
        default=_DEFAULT_LOCATIONS_FILE,
        help="Path to sim_house_locations.yaml",
    )
    parser.add_argument(
        "--generated-dir",
        type=Path,
        default=Path("generated"),
        help="Base directory for generated XMLs and submissions log",
    )
    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument("--port", type=int, default=9000)
    parser.add_argument(
        "--transport",
        default="streamable-http",
        choices=["streamable-http", "stdio"],
    )
    args = parser.parse_args()

    server = create_server(
        locations_file=args.locations_file,
        generated_dir=args.generated_dir,
    )
    server.run(transport=args.transport, host=args.host, port=args.port)


if __name__ == "__main__":
    main()
