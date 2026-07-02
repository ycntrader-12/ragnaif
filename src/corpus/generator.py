import json
from pathlib import Path
from typing import List, Dict, Any


CORPUS: List[Dict[str, Any]] = [
    {
        "id": "report_001",
        "type": "report",
        "title": "Rapport de projet Alpha",
        "content": (
            "Le projet Alpha a été piloté par Marie Dupont avec l’appui de l’équipe Data Science. "
            "Lucas Petit a supervisé la livraison en collaboration avec TechCorp."
        ),
        "entities_hint": {
            "Person": ["Marie Dupont", "Lucas Petit"],
            "Project": ["Projet Alpha"],
            "Team": ["Data Science"],
            "Company": ["TechCorp"],
        },
    },
    {
        "id": "email_001",
        "type": "email",
        "title": "Synthèse livraison",
        "content": (
            "Bonjour Sophie, la livraison du Projet Beta a été confirmée par Thomas Richard. "
            "Le département IT et InnovTech sont en attente des documents finaux."
        ),
        "entities_hint": {
            "Person": ["Sophie Bernard", "Thomas Richard"],
            "Project": ["Projet Beta"],
            "Department": ["IT"],
            "Company": ["InnovTech"],
        },
    },
]


def generate_corpus() -> List[Dict[str, Any]]:
    """Génère et sauvegarde le corpus localement."""
    output_path = Path("data/corpus.json")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(CORPUS, f, ensure_ascii=False, indent=2)
    return CORPUS
