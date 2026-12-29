# Multi-agents de maintenance (LangGraph)

Des agents détectent une anomalie sur une machine fictive, la diagnostiquent et proposent une intervention qu'un humain valide.

## Fonctionnalités

- Graphe d'états LangGraph avec branche conditionnelle
- Humain dans la boucle (interrupt / resume)
- Détection par z-score robuste
- Tests des scénarios : panne, fuite, rejet, machine saine

## Lancer le projet

```bash
python -m venv .venv && source .venv/bin/activate   # Windows : .venv\Scripts\activate
pip install -r requirements.txt
pytest -q
python app.py
```

## Limites

Données synthétiques ; diagnostic par règles, sans LLM ; état gardé en mémoire.
