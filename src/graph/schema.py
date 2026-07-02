from enum import Enum
from typing import Any, Dict


class EntityLabel(Enum):
    Person = "Person"
    Project = "Project"
    Company = "Company"
    Team = "Team"
    Department = "Department"
    Document = "Document"


VALID_RELATION_TYPES = {
    "RELATED_TO",
    "MENTIONED_IN",
    "WORKS_ON",
    "PARTNER_WITH",
}


def validate_entity(entity: Dict[str, Any]) -> bool:
    if not isinstance(entity, dict):
        return False

    required_fields = {"id", "label", "source_doc"}
    if not required_fields.issubset(entity.keys()):
        return False

    if not isinstance(entity["id"], str) or not entity["id"]:
        return False

    if entity["label"] not in {label.value for label in EntityLabel}:
        return False

    if "properties" in entity and not isinstance(entity["properties"], dict):
        return False

    has_name = bool(isinstance(entity.get("name"), str) and entity["name"].strip())
    has_properties_name = bool(
        isinstance(entity.get("properties"), dict)
        and isinstance(entity["properties"].get("name"), str)
        and entity["properties"].get("name").strip()
    )

    return has_name or has_properties_name


def validate_relation(relation: Dict[str, Any]) -> bool:
    if not isinstance(relation, dict):
        return False

    required_fields = {"source_id", "target_id", "relation_type", "source_doc"}
    if not required_fields.issubset(relation.keys()):
        return False

    if not isinstance(relation["source_id"], str) or not relation["source_id"]:
        return False

    if not isinstance(relation["target_id"], str) or not relation["target_id"]:
        return False

    if relation["relation_type"] not in VALID_RELATION_TYPES:
        return False

    return True
