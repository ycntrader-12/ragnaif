#!/usr/bin/env python3
"""
YACINE GRAPH RAG - Pipeline complet
==================================

Pipeline d'exécution :
1. Génération du corpus d'exemples
2. Extraction d'entités/relations via LLM (Groq)
3. Chargement dans Astra DB
4. Requêtes RAG naïf

Usage:
    python -m src.main [command]

Commands:
    full        Exécute le pipeline complet
    corpus      Génère uniquement le corpus
    extract     Extrait les entités/relations
    load        Charge le graphe dans Astra
    query       Mode interactif de questions
    demo        Démo avec questions prédéfinies
    clear       Vide le graphe
    stats       Affiche les statistiques
"""
import sys
import json
import logging
from pathlib import Path

from src.config import CONFIG
from src.corpus.generator import generate_corpus, CORPUS
from src.extractors.llm_extractor import LLMExtractor
from src.graph.loader import GraphLoader
from src.rag.naive_rag import NaiveGraphRAG, DEMO_QUESTIONS

logging.basicConfig(
    level=getattr(logging, CONFIG.LOG_LEVEL),
    format="%(asctime)s | %(name)s | %(levelname)s | %(message)s"
)
logger = logging.getLogger("main")


def step_corpus():
    """Étape 1 : Génération du corpus."""
    print("\n" + "="*60)
    print("📄 ÉTAPE 1 : Génération du corpus d'exemples")
    print("="*60)
    return generate_corpus()


def step_extract(documents=None):
    """Étape 2 : Extraction LLM."""
    print("\n" + "="*60)
    print("🔍 ÉTAPE 2 : Extraction d'entités et relations (Groq LLM)")
    print("="*60)
    
    docs = documents or CORPUS
    extractor = LLMExtractor()
    result = extractor.extract_batch(docs)
    
    # Sauvegarde du résultat
    output_path = Path("data/extraction_result.json")
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(f"\n💾 Extraction sauvegardée: {output_path}")
    
    return result


def step_load(extraction_result=None):
    """Étape 3 : Chargement dans Astra."""
    print("\n" + "="*60)
    print("🗄️ ÉTAPE 3 : Chargement dans Astra DB")
    print("="*60)
    
    if extraction_result is None:
        input_path = Path("data/extraction_result.json")
        if not input_path.exists():
            print("❌ Fichier d'extraction non trouvé. Lancez 'extract' d'abord.")
            return None
        with open(input_path, "r", encoding="utf-8") as f:
            extraction_result = json.load(f)
    
    loader = GraphLoader()
    report = loader.load_from_extraction(extraction_result)
    
    print(f"\n📊 Rapport de chargement:")
    print(f"   Entités: {report['entities_inserted']}/{report['entities_total']}")
    print(f"   Relations: {report['relations_inserted']}/{report['relations_total']}")
    
    return report


def step_query():
    """Étape 4 : Mode interactif."""
    print("\n" + "="*60)
    print("💬 ÉTAPE 4 : Questions/Réponses (RAG naïf)")
    print("="*60)
    
    rag = NaiveGraphRAG()
    rag.interactive()


def step_demo():
    """Démo avec questions prédéfinies."""
    print("\n" + "="*60)
    print("🎬 DÉMONSTRATION")
    print("="*60)
    
    rag = NaiveGraphRAG()
    
    for q in DEMO_QUESTIONS:
        print(f"\n{'─'*60}")
        print(f"❓ {q}")
        print(f"{'─'*60}")
        result = rag.answer(q)
        print(f"\n💬 {result['answer']}")
        print(f"\n📊 Contexte: {result['context_stats']['entities_found']} entités, "
              f"{result['context_stats']['relations_found']} relations")


def step_clear():
    """Vide le graphe."""
    print("\n" + "="*60)
    print("🗑️ Suppression du graphe")
    print("="*60)
    
    from src.graph.astra_client import AstraGraphClient
    client = AstraGraphClient()
    client.clear_graph()


def step_stats():
    """Affiche les statistiques."""
    print("\n" + "="*60)
    print("📊 Statistiques du graphe")
    print("="*60)
    
    from src.graph.astra_client import AstraGraphClient
    client = AstraGraphClient()
    stats = client.stats()
    print(f"   Entités: {stats['entities']}")
    print(f"   Relations: {stats['relations']}")


def run_full_pipeline():
    """Exécute le pipeline complet."""
    print("""
    ╔══════════════════════════════════════════════════════════════╗
    ║           YACINE GRAPH RAG - Pipeline Complet              ║
    ║                                                              ║
    ║   Corpus → Extraction LLM → Graphe Astra → RAG naïf        ║
    ╚══════════════════════════════════════════════════════════════╝
    """)
    
    # Étape 1 : Corpus
    corpus = step_corpus()
    
    # Étape 2 : Extraction
    extraction = step_extract(corpus)
    
    # Étape 3 : Chargement
    load_report = step_load(extraction)
    
    # Étape 4 : Stats
    step_stats()
    
    print("\n" + "="*60)
    print("✅ Pipeline terminé avec succès !")
    print("="*60)
    print("\nLancez 'python -m src.main query' pour le mode interactif.")
    
    return True


def main():
    """Point d'entrée principal."""
    commands = {
        "full": run_full_pipeline,
        "corpus": step_corpus,
        "extract": step_extract,
        "load": step_load,
        "query": step_query,
        "demo": step_demo,
        "clear": step_clear,
        "stats": step_stats,
    }
    
    if len(sys.argv) < 2 or sys.argv[1] not in commands:
        print(__doc__)
        print("\nCommandes disponibles:")
        for cmd, func in commands.items():
            print(f"  {cmd:12} - {func.__doc__.strip()}")
        print(f"\nUsage: python -m src.main <command>")
        sys.exit(1)
    
    command = sys.argv[1]
    try:
        commands[command]()
    except Exception as e:
        logger.error(f"Erreur lors de l'exécution de '{command}': {e}")
        raise


if __name__ == "__main__":
    main()