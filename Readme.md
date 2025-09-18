# README — Demo Gestion intelligente des sinistres



---

## 1 — Préparer l'environnement

1. Crée un environnement Python (venv ou conda) et active-le :

```bash
python -m venv .venv
# macOS / Linux
source .venv/bin/activate
# Windows (PowerShell)
.venv\Scripts\Activate.ps1
```

2. Copie le fichier d’exemple d’environnement :

```bash
cp env-example .env
```

3. Édite `.env` et ajoute les variables nécessaires :

* `OPENAI_API_KEY` (si tu utilises l’API OpenAI)
* `OLLAMA_URL` → par ex. `http://localhost:11434` si tu utilises Ollama localement
* `BACKEND_URL` ou `BACKEND_PORT` → par ex. `http://localhost:8000` si le backend tourne localement en GPU
* Tout autre paramètre présent dans `env-example`

---

## 2 —  GPU (exécuter LLM local via Ollama)

> Recommandé pour exécuter Llama 3.2 localement.

1. Installe **Ollama** (instructions officielles pour macOS / Ubuntu / Windows sur le site Ollama).
2. Lancer Ollama et charger le modèle Llama 3.2 :

```bash
# exemple Ollama (commande générale — vérifie la doc officielle)
ollama pull llama3.2
ollama run llama3.2
```

3. Mets l’URL local d’Ollama dans `.env` :

```
OLLAMA_URL=http://localhost:11434
```

4. Installer les dépendances GPU :

```bash
pip install -r requirements.txt
```

5. Démarrer le backend Python (si fourni) :

```bash
python backend.py
# ou si backend écoute un port spécifique, vérifie les logs pour confirmer (par ex. localhost:8000)
```

6. Lancer le frontend Streamlit :

```bash
streamlit run frontend.py
```

---

## 3 — Si tu n’as pas de GPU (utiliser API distante / mode frontend-only)

1. Installer Ollama en Local .
2. Installer les dépendances frontend légères :

```bash
pip install -r requirements-frontend.txt
```

3. Si tu utilises OpenAI, ajoute `OPENAI_API_KEY` dans `.env`.
4. Lancer uniquement Streamlit (frontend) :

```bash
streamlit run frontend.py
```

> Le frontend utilisera alors l’API configurée (OpenAI ou un endpoint distant) selon les variables dans `.env`.





---

## 5 — Conseils et dépannages rapides


* Si Ollama ne répond pas, vérifie le port (11434) et que le modèle est bien chargé (`ollama ls` / `ollama ps`).
* Pour tests rapides sans LLM local, utilise `OPENAI_API_KEY` et le modèle cloud (gpt-3.5/gpt-4) si disponible.

---

## 6 — Commandes utiles résumé

```bash
# préparer env
python -m venv .venv
source .venv/bin/activate   # ou .venv\Scripts\Activate.ps1

cp env-example .env
# éditer .env

# GPU local (Ollama + backend)
# installer deps GPU
pip install -r requirements.txt
# lancer ollama/llama3.2 (dans un terminal séparé)
ollama run llama3.2
# lancer backend
python backend.py
# lancer frontend
streamlit run frontend.py

# Pas de GPU (frontend only)
pip install -r requirements-frontend.txt
streamlit run frontend.py
```





