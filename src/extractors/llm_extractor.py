import json
import logging
import re
from pathlib import Path
from typing import List, Dict, Any

logger = logging.getLogger("llm_extractor")


class LLMExtractor:
    """Extracteur factice d'entités et relations à partir d'un corpus local."""

    def __init__(self):
        self.output_path = Path("data/extraction_result.json")

    @staticmethod
    def _normalize_id(label: str, text: str) -> str:
        normalized = re.sub(r"[^a-zA-Z0-9]+", "_", text.lower()).strip("_")
        return f"{label.lower()}_{normalized}"

    def extract_batch(self, documents: List[Dict[str, Any]]) -> Dict[str, List[Dict[str, Any]]]:
        entities_by_id: Dict[str, Dict[str, Any]] = {}
        relations: List[Dict[str, Any]] = []

        for document in documents:
            source_doc = document.get("id", "unknown_doc")
            hints = document.get("entities_hint", {})
            entity_ids: List[str] = []

            for label, values in hints.items():
                if not isinstance(values, list):
                    continue
                for value in values:
                    entity_id = self._normalize_id(label, value)
                    if entity_id not in entities_by_id:
                        entities_by_id[entity_id] = {
                            "id": entity_id,
                            "_id": entity_id,
                            "label": label,
                            "name": value,
                            "properties": {"source_doc": source_doc},
                            "source_doc": source_doc,
                        }
                    entity_ids.append(entity_id)

            for index, source_id in enumerate(entity_ids):
                for target_id in entity_ids[index + 1 :]:
                    relation_id = f"relation_{source_id}_{target_id}"
                    relations.append(
                        {
                            "source_id": source_id,
                            "target_id": target_id,
                            "relation_type": "RELATED_TO",
                            "properties": {"source_doc": source_doc},
                            "source_doc": source_doc,
                        }
                    )

        result = {
            "entities": list(entities_by_id.values()),
            "relations": relations,
        }

        self.output_path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.output_path, "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False, indent=2)

        logger.info(
            "Extraction factice terminée: %s entités, %s relations",
            len(result["entities"]),
            len(result["relations"]),
        )

        return result
