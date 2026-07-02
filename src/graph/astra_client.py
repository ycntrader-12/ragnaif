import json
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional

from src.config import CONFIG

logger = logging.getLogger("astra_client")


class AstraGraphClient:
    """Client de graphe local simulant une base de connaissances Astra."""

    def __init__(self):
        self.store_path = Path(CONFIG.GRAPH_STORE_PATH)
        self.store_path.parent.mkdir(parents=True, exist_ok=True)
        self._load_store()

    def _load_store(self) -> None:
        if self.store_path.exists():
            try:
                with open(self.store_path, "r", encoding="utf-8") as f:
                    self.store = json.load(f)
            except Exception:
                self.store = {"entities": [], "relations": []}
        else:
            self.store = {"entities": [], "relations": []}

        self._ensure_entity_ids()

    def _save_store(self) -> None:
        with open(self.store_path, "w", encoding="utf-8") as f:
            json.dump(self.store, f, ensure_ascii=False, indent=2)

    def _ensure_entity_ids(self) -> None:
        for entity in self.store.get("entities", []):
            if "_id" not in entity and "id" in entity:
                entity["_id"] = entity["id"]

    def clear_graph(self) -> None:
        self.store = {"entities": [], "relations": []}
        self._save_store()

    def stats(self) -> Dict[str, int]:
        return {
            "entities": len(self.store.get("entities", [])),
            "relations": len(self.store.get("relations", [])),
        }

    def insert_entities(self, entities: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        inserted: List[Dict[str, Any]] = []
        existing_ids = {entity["id"] for entity in self.store.get("entities", [])}

        for entity in entities:
            entity_copy = dict(entity)
            entity_copy.setdefault("_id", entity_copy["id"])

            if entity_copy["id"] in existing_ids:
                for index, existing in enumerate(self.store["entities"]):
                    if existing.get("id") == entity_copy["id"]:
                        self.store["entities"][index] = entity_copy
                        break
            else:
                self.store["entities"].append(entity_copy)
                existing_ids.add(entity_copy["id"])

            inserted.append(entity_copy)

        self._save_store()
        return inserted

    def insert_relations(self, relations: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        inserted: List[Dict[str, Any]] = []
        existing_keys = {
            (relation.get("source_id"), relation.get("target_id"), relation.get("relation_type"))
            for relation in self.store.get("relations", [])
        }

        for relation in relations:
            key = (relation.get("source_id"), relation.get("target_id"), relation.get("relation_type"))
            relation_copy = dict(relation)

            if key in existing_keys:
                for index, existing in enumerate(self.store["relations"]):
                    existing_key = (
                        existing.get("source_id"),
                        existing.get("target_id"),
                        existing.get("relation_type"),
                    )
                    if existing_key == key:
                        self.store["relations"][index] = relation_copy
                        break
            else:
                self.store["relations"].append(relation_copy)
                existing_keys.add(key)

            inserted.append(relation_copy)

        self._save_store()
        return inserted

    def find_entity(self, entity_id: str) -> Optional[Dict[str, Any]]:
        for entity in self.store.get("entities", []):
            if entity.get("id") == entity_id or entity.get("_id") == entity_id:
                return entity
        return None

    def search_entities(self, query: str) -> List[Dict[str, Any]]:
        if not isinstance(query, str) or not query.strip():
            return []

        query_lower = query.lower()
        matches: List[Dict[str, Any]] = []
        for entity in self.store.get("entities", []):
            if query_lower in str(entity.get("name", "")).lower() or query_lower in str(entity.get("label", "")).lower():
                matches.append(entity)
        return matches

    def get_neighbors(self, entity_id: str) -> Dict[str, List[Dict[str, Any]]]:
        outgoing: List[Dict[str, Any]] = []
        incoming: List[Dict[str, Any]] = []

        for relation in self.store.get("relations", []):
            if relation.get("source_id") == entity_id:
                outgoing.append(self._attach_entities(relation))
            elif relation.get("target_id") == entity_id:
                incoming.append(self._attach_entities(relation))

        return {"outgoing": outgoing, "incoming": incoming}

    def _attach_entities(self, relation: Dict[str, Any]) -> Dict[str, Any]:
        return {
            **relation,
            "source_entity": self.find_entity(relation.get("source_id", "")),
            "target_entity": self.find_entity(relation.get("target_id", "")),
        }
