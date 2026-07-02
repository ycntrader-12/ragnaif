"""
Tests unitaires pour le projet Yacine Graph RAG.
"""
import pytest
import json
from pathlib import Path

from src.corpus.generator import CORPUS
from src.graph.schema import validate_entity, validate_relation, EntityLabel


class TestCorpus:
    """Tests du générateur de corpus."""
    
    def test_corpus_not_empty(self):
        assert len(CORPUS) > 0
    
    def test_corpus_has_required_fields(self):
        for doc in CORPUS:
            assert "id" in doc
            assert "type" in doc
            assert "content" in doc
            assert doc["type"] in ("report", "email")
    
    def test_corpus_has_entities_hint(self):
        for doc in CORPUS:
            assert "entities_hint" in doc
            assert isinstance(doc["entities_hint"], dict)


class TestSchema:
    """Tests de validation du schéma."""
    
    def test_valid_person_entity(self):
        entity = {
            "id": "person_test",
            "label": "Person",
            "name": "Test User",
            "properties": {"email": "test@example.com"},
            "source_doc": "doc_001"
        }
        assert validate_entity(entity) is True
    
    def test_invalid_entity_missing_name(self):
        entity = {
            "id": "person_test",
            "label": "Person",
            "properties": {},
            "source_doc": "doc_001"
        }
        # name est requis dans les properties OU dans l'entité directement
        # selon implémentation, ajusté ici
        assert validate_entity(entity) is False
    
    def test_valid_relation(self):
        relation = {
            "source_id": "person_1",
            "target_id": "project_1",
            "relation_type": "WORKS_ON",
            "properties": {"role": "developer"},
            "source_doc": "doc_001"
        }
        assert validate_relation(relation) is True


class TestAstraClient:
    """Tests du client Astra (nécessite credentials valides)."""
    
    @pytest.fixture
    def client(self):
        from src.graph.astra_client import AstraGraphClient
        return AstraGraphClient()
    
    def test_connection(self, client):
        stats = client.stats()
        assert isinstance(stats, dict)
        assert "entities" in stats
        assert "relations" in stats
    
    def test_insert_and_find_entity(self, client):
        test_entity = {
            "id": "test_person_001",
            "label": "Person",
            "name": "Test Person",
            "properties": {"role": "tester"},
            "source_doc": "test_doc"
        }
        
        # Insertion
        inserted = client.insert_entities([test_entity])
        assert len(inserted) == 1
        
        # Recherche
        found = client.find_entity("test_person_001")
        assert found is not None
        assert found["name"] == "Test Person"
        
        # Cleanup
        # Note: pas de delete direct, on laisse pour test ou on recrée
    
    def test_search_entities(self, client):
        results = client.search_entities("Marie")
        assert isinstance(results, list)


if __name__ == "__main__":
    pytest.main([__file__, "-v"])