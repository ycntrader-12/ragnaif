"""
Moteur RAG (Retrieval-Augmented Generation) naïf basé sur le graphe.
Répond aux questions complexes en explorant le graphe de connaissances.
"""
import json
import logging
import re
from typing import List, Dict, Any, Optional

try:
    from groq import Groq
except ImportError:
    Groq = None

from src.graph.astra_client import AstraGraphClient
from src.config import CONFIG

logger = logging.getLogger("naive_rag")


class GroqFallback:
    """Fallback local minimaliste quand le package groq n'est pas installé."""

    class ResponseChoice:
        def __init__(self, content: str):
            self.message = type("Message", (), {"content": content})

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key
        self.chat = self
        self.completions = self

    def _extract_entities_from_question(self, prompt: str) -> List[str]:
        candidates = re.findall(r"[A-ZÉÈÀÙÂÊÎÔÛÄËÏÖÜŸ][\w\-éèàùâêîôûäëïöüÿ]+(?:\s+[A-ZÉÈÀÙÂÊÎÔÛÄËÏÖÜŸ][\w\-éèàùâêîôûäëïöüÿ]+)*", prompt)
        filtered = [token.strip() for token in candidates if len(token.strip()) > 1]
        return list(dict.fromkeys(filtered))[:8]

    def _build_answer(self, prompt: str) -> str:
        if "ENTITÉS :" not in prompt or "RELATIONS :" not in prompt:
            return "Je n’ai pas trouvé assez de contexte dans le graphe pour répondre précisément."

        lines = [line.strip() for line in prompt.splitlines() if line.strip()]
        summary_lines = []
        for line in lines:
            if line.startswith("- [") or "--[" in line:
                summary_lines.append(line)
            if len(summary_lines) >= 6:
                break

        if not summary_lines:
            return "Le contexte du graphe est présent, mais aucune relation ou entité exploitable n'a été retrouvée."

        answer = "Réponse basée sur le contexte du graphe :\n"
        answer += "\n".join(summary_lines)
        return answer

    def create(self, model: str, messages: List[Dict[str, str]], temperature: float = 0.0, max_tokens: int = 200):
        user_message = ""
        for message in messages:
            if message.get("role") == "user":
                user_message = message.get("content", "")

        if "extrais les entités nommées" in user_message.lower():
            question_match = re.search(r'Question\s*:\s*"([^"]+)"', user_message)
            question_text = question_match.group(1) if question_match else user_message
            entities = self._extract_entities_from_question(question_text)
            content = json.dumps(entities, ensure_ascii=False)
        else:
            content = self._build_answer(user_message)

        return type("Response", (), {"choices": [self.ResponseChoice(content)]})


class NaiveGraphRAG:
    """
    Moteur RAG naïf utilisant le graphe de connaissances stocké dans Astra DB.
    
    Stratégie :
    1. Analyser la question pour identifier les entités clés
    2. Rechercher ces entités dans le graphe
    3. Extraire le sous-graphe pertinent (voisins)
    4. Générer une réponse avec le LLM en contexte
    """
    
    def __init__(self):
        self.client = AstraGraphClient()
        if Groq is not None and CONFIG.GROQ_API_KEY:
            self.llm = Groq(api_key=CONFIG.GROQ_API_KEY)
        else:
            self.llm = GroqFallback(api_key=CONFIG.GROQ_API_KEY)
            if Groq is None:
                logger.info("Groq non installé : utilisation du fallback local.")
            else:
                logger.info("GROQ_API_KEY manquant : utilisation du fallback local.")
        self.model = CONFIG.GROQ_MODEL
    
    def _extract_query_entities(self, question: str) -> List[str]:
        """
        Utilise le LLM pour extraire les entités mentionnées dans la question.
        """
        prompt = f"""Analyse cette question et extrais les entités nommées (personnes, projets, équipes, départements, dates).
Réponds UNIQUEMENT par une liste JSON de noms trouvés.

Question : "{question}"

Exemple de réponse : ["Marie Dupont", "Data Science", "2023", "Projet Alpha"]"""
        
        try:
            response = self.llm.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": "Tu extrais uniquement des entités nommées en JSON."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.0,
                max_tokens=200
            )
            
            content = response.choices[0].message.content.strip()
            # Nettoyage du JSON
            content = content.replace("```json", "").replace("```", "").strip()
            import json
            entities = json.loads(content)
            return entities if isinstance(entities, list) else []
        except Exception as e:
            logger.warning(f"Échec extraction entités de la question: {e}")
            # Fallback : mots clés simples
            return []
    
    def _search_graph(self, entities: List[str]) -> Dict[str, Any]:
        """
        Recherche dans le graphe les entités et leurs voisins.
        """
        subgraph_entities = []
        subgraph_relations = []
        found_entity_ids = set()
        
        for entity_name in entities:
            # Recherche par nom
            results = self.client.search_entities(entity_name)
            for ent in results:
                eid = ent.get("_id")
                if eid and eid not in found_entity_ids:
                    found_entity_ids.add(eid)
                    subgraph_entities.append(ent)
                    
                    # Récupération des voisins (profondeur 1)
                    neighbors = self.client.get_neighbors(eid)
                    for rel in neighbors["outgoing"]:
                        if rel not in subgraph_relations:
                            subgraph_relations.append(rel)
                    for rel in neighbors["incoming"]:
                        if rel not in subgraph_relations:
                            subgraph_relations.append(rel)
        
        return {
            "entities": subgraph_entities,
            "relations": subgraph_relations,
            "query_matches": len(found_entity_ids)
        }
    
    def _build_context(self, subgraph: Dict) -> str:
        """
        Construit un contexte textuel à partir du sous-graphe pour le LLM.
        """
        lines = ["=== CONTEXTE DU GRAPHE DE CONNAISSANCES ===\n"]
        
        # Entités
        lines.append("ENTITÉS :")
        for ent in subgraph.get("entities", []):
            props = ent.get("properties", {})
            prop_str = ", ".join(f"{k}={v}" for k, v in props.items() if v)
            lines.append(f"  - [{ent.get('label', '?')}] {ent.get('name', '?')} ({ent.get('_id', '?')}) {prop_str}")
        
        # Relations
        lines.append("\nRELATIONS :")
        for rel in subgraph.get("relations", []):
            target_name = "?"
            if rel.get("target_entity"):
                target_name = rel["target_entity"].get("name", "?")
            source_name = "?"
            if rel.get("source_entity"):
                source_name = rel["source_entity"].get("name", "?")
            
            lines.append(f"  - {source_name} --[{rel.get('relation_type', '?')}]--> {target_name}")
            props = rel.get("properties", {})
            if props:
                lines.append(f"    ({', '.join(f'{k}={v}' for k, v in props.items())})")
        
        return "\n".join(lines)
    
    def answer(self, question: str) -> Dict[str, Any]:
        """
        Répond à une question en utilisant le graphe comme contexte.
        
        Args:
            question: Question en langage naturel
            
        Returns:
            Dict avec la réponse, le contexte utilisé, et les métadonnées.
        """
        logger.info(f"❓ Question: {question}")
        
        # Étape 1 : Extraction des entités de la question
        query_entities = self._extract_query_entities(question)
        logger.info(f"🔍 Entités détectées: {query_entities}")
        
        # Étape 2 : Recherche dans le graphe
        subgraph = self._search_graph(query_entities)
        logger.info(f"📊 Sous-graphe: {len(subgraph['entities'])} entités, "
                   f"{len(subgraph['relations'])} relations")
        
        # Étape 3 : Construction du contexte
        context = self._build_context(subgraph)
        
        # Étape 4 : Génération de la réponse avec le LLM
        system_prompt = """Tu es un assistant expert qui répond aux questions basées sur un graphe de connaissances.
Utilise UNIQUEMENT les informations fournies dans le contexte du graphe.
Si l'information n'est pas dans le contexte, dis-le clairement.
Sois concis mais complet. Cite les entités et relations pertinentes."""
        
        user_prompt = f"""{context}

===
QUESTION : {question}

Réponds en français. Si pertinent, structure ta réponse avec :
- Réponse directe
- Détails / preuves du graphe
- Incertitudes si l'information est incomplète"""
        
        try:
            response = self.llm.chat.completions.create(
                model=self.model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt}
                ],
                temperature=0.3,
                max_tokens=1500
            )
            
            answer_text = response.choices[0].message.content
            
            return {
                "question": question,
                "answer": answer_text,
                "query_entities": query_entities,
                "context_stats": {
                    "entities_found": len(subgraph["entities"]),
                    "relations_found": len(subgraph["relations"]),
                    "query_matches": subgraph["query_matches"]
                },
                "context": context  # Pour débogage
            }
            
        except Exception as e:
            logger.error(f"Erreur génération réponse: {e}")
            return {
                "question": question,
                "answer": f"Erreur lors de la génération: {str(e)}",
                "query_entities": query_entities,
                "context_stats": {
                    "entities_found": len(subgraph["entities"]),
                    "relations_found": len(subgraph["relations"]),
                    "query_matches": subgraph["query_matches"]
                },
                "context": context,
                "error": str(e)
            }
    
    def interactive(self):
        """
        Mode interactif pour poser des questions.
        """
        print("\n" + "="*50)
        print("🧠 YACINE GRAPH RAG - Mode Interactif")
        print("="*50)
        print("Posez vos questions (ou 'quit' pour sortir)\n")
        
        while True:
            question = input("❓ Votre question > ").strip()
            if question.lower() in ("quit", "exit", "q"):
                print("Au revoir !")
                break
            
            if not question:
                continue
            
            result = self.answer(question)
            print(f"\n{'='*50}")
            print(f"📊 Contexte utilisé: {result['context_stats']['entities_found']} entités, "
                  f"{result['context_stats']['relations_found']} relations")
            print(f"{'='*50}")
            print(f"\n💬 RÉPONSE :\n{result['answer']}\n")


# Questions d'exemple pour démonstration
DEMO_QUESTIONS = [
    "Quels projets ont impliqué l'équipe Data Science en 2023 ?",
    "Quels employés ont travaillé sur le projet Alpha avec Marie Dupont ?",
    "Quels sont les projets en retard impliquant le département IT ?",
    "Quel est le budget total des projets dirigés par Lucas Petit ?",
    "Quels projets impliquent à la fois Sophie Bernard et Thomas Richard ?",
    "Quelle est la hiérarchie de l'équipe Engineering ?",
    "Quels projets ont un partenariat avec TechCorp ou InnovTech ?",
    "Quels projets ont été livrés avec du retard en 2023 ?",
]


if __name__ == "__main__":
    rag = NaiveGraphRAG()
    
    # Mode démo avec questions prédéfinies
    print("\n" + "="*60)
    print("🧠 YACINE GRAPH RAG - Démonstration")
    print("="*60)
    
    for q in DEMO_QUESTIONS[:3]:  # 3 questions en démo
        result = rag.answer(q)
        print(f"\n{'─'*60}")
        print(f"Q: {q}")
        print(f"{'─'*60}")
        print(f"A: {result['answer'][:500]}...")
        input("\nAppuyez sur Entrée pour continuer...")
    
    # Propose le mode interactif
    print("\n")
    rag.interactive()