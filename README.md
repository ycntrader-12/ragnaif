# 🕸️ Yacine Graph RAG

> 🔍 RAG naïf (Retrieval-Augmented Generation) basé sur un graphe de connaissances local.

![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)
![Status](https://img.shields.io/badge/Status-Prototype-orange)
![License](https://img.shields.io/badge/License-MIT-green)

---

## 📖 Présentation

Ce projet est un **RAG graph-based** qui simule un pipeline complet :

1. 🧾 génère un corpus local
2. 🧩 extrait des entités et relations (factices)
3. 🗄️ charge le graphe dans un store local imitant **Astra DB**
4. 💬 répond aux questions via un moteur RAG simple

> ⚠️ **Note** : projet conçu comme **prototype pédagogique**, pas un système de production.

---

## 🏗️ Architecture

```
src/
├── main.py                    🚀 Point d'entrée CLI
├── config.py                  ⚙️  Configuration & .env
├── corpus/
│   └── generator.py           🧾 Génération du corpus
├── extractors/
│   └── llm_extractor.py       🧩 Extraction d'entités/relations
├── graph/
│   ├── schema.py               ✅ Validation du schéma
│   ├── astra_client.py         🗄️ Client de graphe local (simule Astra DB)
│   └── loader.py                📦 Orchestration du chargement
└── rag/
    └── naive_rag.py             💬 Moteur de réponse RAG
```

### 📂 Détail des modules

| Module | Icône | Rôle |
|---|---|---|
| `src/main.py` | 🚀 | Point d'entrée CLI — commandes `full`, `corpus`, `extract`, `load`, `query`, `demo`, `clear`, `stats` |
| `src/config.py` | ⚙️ | Charge les variables d'environnement depuis `.env` et définit `CONFIG` |
| `src/corpus/generator.py` | 🧾 | `CORPUS` (corpus d'exemple) + `generate_corpus()` → sauvegarde `data/corpus.json` |
| `src/extractors/llm_extractor.py` | 🧩 | `LLMExtractor` : extraction factice d'entités/relations à partir des hints du corpus → `data/extraction_result.json` |
| `src/graph/schema.py` | ✅ | Validation du format des entités/relations + `EntityLabel` (enum) |
| `src/graph/astra_client.py` | 🗄️ | Client de graphe local — simule insertion, recherche, navigation de voisinage → `data/graph_store.json` |
| `src/graph/loader.py` | 📦 | Orchestration du chargement du graphe (validation + insertion) |
| `src/rag/naive_rag.py` | 💬 | Moteur RAG — recherche d'entités, extraction du sous-graphe, génération via **Groq** ou fallback local |

---

## 🔄 Flux d'exécution

### 1️⃣ Pipeline complet
```bash
python -m src.main full
```
🧾 Génère le corpus → 🧩 extrait entités/relations → 🗄️ charge le graphe → 📊 affiche les statistiques

### 2️⃣ Mode interactif
```bash
python -m src.main query
```
💬 Lance le mode interactif de questions/réponses

### 3️⃣ Démo
```bash
python -m src.main demo
```
🎯 Exécute des questions prédéfinies contre le moteur RAG

---

## ⚙️ Configuration

Variables supportées dans `.env` :

```ini
GROQ_MODEL=gpt-4o-mini
GROQ_API_KEY=<votre_cle_api>
LOG_LEVEL=INFO
ASTRA_DB_ID=
ASTRA_DB_REGION=
ASTRA_DB_KEYSPACE=default
GRAPH_STORE_PATH=data/graph_store.json
```

📌 Le fichier `.env` est chargé automatiquement par `src/config.py`.

---

## 📦 Dépendances

| Package | Icône | Usage |
|---|---|---|
| `pytest` | 🧪 | Exécution des tests |
| `groq` | 🤖 | Optionnel — client Groq réel |

### 🔧 Installation minimale

```bash
pip install pytest
```

---

## 🧪 Tests

```bash
python -m pytest tests/test_graph.py -q
```

---

## 📝 Notes techniques

- 🧪 Projet conçu comme **prototype** de RAG graph-based, pas un système de production
- 🔁 Sans clé Groq (ou package non installé) → `src/rag/naive_rag.py` bascule sur un **fallback local**
- 💾 Le graphe est stocké localement dans `data/graph_store.json`

---

## 🖥️ Commandes principales

| Commande | Icône | Description |
|---|---|---|
| `python -m src.main full` | 🚀 | Pipeline complet |
| `python -m src.main corpus` | 🧾 | Génère le corpus |
| `python -m src.main extract` | 🧩 | Extrait entités/relations |
| `python -m src.main load` | 📦 | Charge le graphe |
| `python -m src.main query` | 💬 | Mode interactif Q/R |
| `python -m src.main demo` | 🎯 | Démo automatique |
| `python -m src.main clear` | 🗑️ | Vide le store |
| `python -m src.main stats` | 📊 | Affiche les statistiques |

---

<p align="center">Fait avec 🕸️ pour explorer les architectures RAG graph-based</p>
