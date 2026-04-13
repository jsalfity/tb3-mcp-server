"""BT.CPP XML validation for TB3 skill library."""

import xml.etree.ElementTree as ET
from typing import Any

# Action node IDs registered in the TB3 autonomy_node C++ factory
VALID_ACTION_IDS = {
    "SetLocations", "GetLocationFromQueue", "GoToPose", "LookForObject",
    "Rotate", "DetectLive", "ApproachObject",
}

# Required attributes per action node
REQUIRED_ATTRS: dict[str, list[str]] = {
    "SetLocations": ["num_locs", "loc_names", "loc_poses"],
    "GetLocationFromQueue": ["loc_names", "target_location"],
    "GoToPose": ["loc", "loc_poses"],
    "LookForObject": ["target_color"],
    "Rotate": ["target_yaw"],
    "DetectLive": ["target_color"],
    "ApproachObject": ["target_color"],
}


def validate_btcpp_xml(bt_xml: str, restrict_control_flow: bool = False) -> list[dict[str, Any]]:
    """
    Validate a BT.CPP v4 XML string against the TB3 skill library.

    Checks:
    - XML is well-formed
    - Root has BTCPP_format="4"
    - <BehaviorTree ID="MainTree"> is present
    - <TreeNodesModel> is present
    - All action node IDs are valid TB3 skills
    - Required attributes are present on each action node
    - All action IDs used in tree body appear in TreeNodesModel

    Args:
        bt_xml: Raw XML string
        restrict_control_flow: If True, flag use of Fallback/Parallel (sequence-only mode)

    Returns:
        List of issue dicts with keys: code, message, path
    """
    issues: list[dict[str, Any]] = []

    # 1. Parse XML
    try:
        root = ET.fromstring(bt_xml)
    except ET.ParseError as e:
        return [{"code": "xml_parse_error", "message": str(e), "path": "root"}]

    # 2. Root element and BTCPP_format attribute
    if root.tag != "root":
        issues.append({
            "code": "missing_root_element",
            "message": f"Root element must be <root>, got <{root.tag}>",
            "path": "root",
        })
        return issues  # Can't continue without proper root

    if root.get("BTCPP_format") != "4":
        issues.append({
            "code": "missing_btcpp_format",
            "message": "Root element must have attribute BTCPP_format=\"4\"",
            "path": "root",
        })

    # 3. BehaviorTree element
    bt_el = root.find("BehaviorTree")
    if bt_el is None:
        issues.append({
            "code": "missing_behavior_tree",
            "message": "<BehaviorTree ID=\"MainTree\"> element not found",
            "path": "root",
        })
        return issues

    if bt_el.get("ID") != "MainTree":
        issues.append({
            "code": "wrong_tree_id",
            "message": f"BehaviorTree ID must be 'MainTree', got '{bt_el.get('ID')}'",
            "path": "root/BehaviorTree",
        })

    # 4. TreeNodesModel element
    model_el = root.find("TreeNodesModel")
    if model_el is None:
        issues.append({
            "code": "missing_tree_nodes_model",
            "message": "<TreeNodesModel> element not found",
            "path": "root",
        })

    # 5. Collect all action node IDs used in the tree body
    action_ids_in_tree: set[str] = set()
    _collect_action_ids(bt_el, action_ids_in_tree, issues, restrict_control_flow)

    # 6. Validate each action node's required attributes
    _validate_action_attrs(bt_el, issues)

    # 7. Check all action IDs appear in TreeNodesModel
    if model_el is not None:
        model_ids = {child.get("ID") for child in model_el if child.get("ID")}
        for action_id in action_ids_in_tree:
            if action_id not in model_ids:
                issues.append({
                    "code": "action_missing_from_model",
                    "message": f"Action '{action_id}' used in tree but not declared in <TreeNodesModel>",
                    "path": "TreeNodesModel",
                })

    return issues


def _collect_action_ids(
    el: ET.Element,
    action_ids: set[str],
    issues: list[dict[str, Any]],
    restrict_control_flow: bool,
    path: str = "BehaviorTree",
) -> None:
    """Recursively walk tree body, collect action IDs, flag unknown ones."""
    control_flow_tags = {
        "Sequence", "Fallback", "RetryUntilSuccessful", "AlwaysSuccess",
        "Parallel", "Inverter", "ForceSuccess", "ForceFailure", "KeepRunningUntilFailure",
        "BehaviorTree",
    }

    for child in el:
        child_path = f"{path}/{child.tag}"

        if child.tag in control_flow_tags:
            if restrict_control_flow and child.tag in ("Fallback", "Parallel"):
                issues.append({
                    "code": "restricted_control_flow",
                    "message": f"<{child.tag}> is not allowed in sequence-only mode",
                    "path": child_path,
                })
            _collect_action_ids(child, action_ids, issues, restrict_control_flow, child_path)
        else:
            # Treat as action node
            action_ids.add(child.tag)
            if child.tag not in VALID_ACTION_IDS:
                issues.append({
                    "code": "unknown_action",
                    "message": f"Unknown action node '{child.tag}'. Valid actions: {sorted(VALID_ACTION_IDS)}",
                    "path": child_path,
                })


def _validate_action_attrs(el: ET.Element, issues: list[dict[str, Any]], path: str = "BehaviorTree") -> None:
    """Recursively check required attributes on known action nodes."""
    control_flow_tags = {
        "Sequence", "Fallback", "RetryUntilSuccessful", "AlwaysSuccess",
        "Parallel", "Inverter", "ForceSuccess", "ForceFailure", "KeepRunningUntilFailure",
        "BehaviorTree",
    }

    for child in el:
        child_path = f"{path}/{child.tag}"
        if child.tag in control_flow_tags:
            _validate_action_attrs(child, issues, child_path)
        elif child.tag in REQUIRED_ATTRS:
            for attr in REQUIRED_ATTRS[child.tag]:
                if child.get(attr) is None:
                    issues.append({
                        "code": "missing_required_attr",
                        "message": f"Action '{child.tag}' missing required attribute '{attr}'",
                        "path": child_path,
                    })
