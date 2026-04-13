"""TB3-specific MCP provider implementations."""

from pathlib import Path
from typing import Any

import yaml
from bt_mcp.providers import BTSchemaProvider, RootstocksProvider, SkillProvider, WorldEntitiesProvider

from .validation import validate_btcpp_xml

_DATA_DIR = Path(__file__).parent / "data"


class TB3SkillProvider(SkillProvider):
    """Loads TB3 BT.CPP node definitions from skills.yaml."""

    def __init__(self, skills_file: Path | None = None):
        self._skills_file = skills_file or (_DATA_DIR / "skills.yaml")

    def get_skills(self) -> list[dict[str, Any]]:
        data = yaml.safe_load(self._skills_file.read_text())
        return data["skills"]


class TB3BTSchemaProvider(BTSchemaProvider):
    """Provides BT.CPP XML format rules and injects XML validation."""

    def __init__(self, schema_file: Path | None = None):
        self._schema_file = schema_file or (_DATA_DIR / "bt_schema.yaml")

    def get_schema(self, restrict_control_flow: bool = False) -> dict[str, Any]:
        data = yaml.safe_load(self._schema_file.read_text())
        if restrict_control_flow:
            data["note"] = "restrict_control_flow is active: Fallback and Parallel nodes are not allowed."
        return data

    def validate_bt(self, bt: str, restrict_control_flow: bool = False) -> list[dict[str, Any]]:
        """Delegate to ElementTree-based BT.CPP XML validator."""
        return validate_btcpp_xml(bt, restrict_control_flow=restrict_control_flow)


class TB3RootstocksProvider(RootstocksProvider):
    """Loads BT XML rootstocks (subtree templates) from the rootstocks/ data directory."""

    def __init__(self, rootstocks_dir: Path | None = None):
        self._rootstocks_dir = rootstocks_dir or (_DATA_DIR / "rootstocks")

    def get_rootstocks(self) -> list[dict[str, Any]]:
        rootstocks = []
        for xml_file in sorted(self._rootstocks_dir.glob("*.xml")):
            content = xml_file.read_text()
            # Extract description from the first comment block in the file
            description = ""
            for line in content.splitlines():
                line = line.strip()
                if line.startswith("Description:"):
                    description = line[len("Description:"):].strip()
                    break
            rootstocks.append({
                "name": xml_file.stem,
                "description": description,
                "bt": content,
            })
        return rootstocks


class TB3WorldProvider(WorldEntitiesProvider):
    """Reads named locations from sim_house_locations.yaml."""

    def __init__(self, locations_file: Path):
        self._locations_file = locations_file

    def get_entities(
        self,
        mode: str = "vocab",
        world_file: str | None = None,
        control_url: str | None = None,
        robot: str | None = None,
    ) -> dict[str, Any]:
        data = yaml.safe_load(self._locations_file.read_text())
        locations = list(data.keys()) if isinstance(data, dict) else []
        return {"locations": locations}
