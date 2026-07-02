"""
Chargeur de graphe : insère entités et relations dans Astra DB.
"""
import json
import logging
from pathlib import Path
from typing import List, Dict, Any

from src.graph.astra_client import AstraGraphClient
from src.graph.schema import validate_entity, validate_relation

logger = logging.getLogger("graph_loader")


class GraphLoader:
    """
    Orchestrateur de chargement du graphe de connaissances.
    """
    
    def __init__(self):
        self.client = AstraGraphClient()
    
    def load_from_extraction(self, extraction_result: Dict[str, List]) -> Dict[str, Any]:
        """
        Charge le graphe à partir d'un résultat d'extraction LLM.
        
        Args:
            extraction_result: Dict avec 'entities' et 'relations'
            
        Returns:
            Rapport de chargement.
        """
        entities = extraction_result.get("entities", [])
        relations = extraction_result.get("relations", [])
        
        # Validation
        valid_entities = [e for e in entities if validate_entity(e)]
        valid_relations = [r for r in relations if validate_relation(r)]
        
        logger.info(f"Validation: {len(valid_entities)}/{len(entities)} entités, "
                   f"{len(valid_relations)}/{len(relations)} relations")
        
        # Insertion
        inserted_ent = self.client.insert_entities(valid_entities)
        inserted_rel = self.client.insert_relations(valid_relations)
        
        return {
            "entities_total": len(entities),
            "entities_valid": len(valid_entities),
            "entities_inserted": len(inserted_ent),
            "relations_total": len(relations),
            "relations_valid": len(valid_relations),
            "relations_inserted": len(inserted_rel),
        }
    
    def load_from_file(self, filepath: Path) -> Dict[str, Any]:
        """
        Charge le graphe depuis un fichier JSON d'extraction.
        """
        with open(filepath, "r", encoding="utf-8") as f:
            data = json.load(f)
        return self.load_from_extraction(data)
    
    def rebuild_graph(self, extraction_result: Dict[str, List]) -> Dict[str, Any]:
        """
        Reconstruit le graphe from scratch (supprime puis recrée).
        """
        self.client.clear_graph()
        return self.load_from_extraction(extraction_result)


if __name__ == "__main__":
    # Test avec un fichier d'extraction existant
    from src.config import CONFIG
    
    loader = GraphLoader()
    print(f"📊 Stats actuelles: {loader.client.stats()}")