# 🚀 Assistant IA Douane Ivoirienne

Un chatbot IA basé sur **Streamlit**, avec support de **OpenAI** et **Ollama (LLM local)**.

---

## 📦 Installation

### 1. Créer un environnement virtuel

```bash
python -m venv venv
source venv/bin/activate   # macOS / Linux
venv\Scripts\activate      # Windows
```

### 2. Installer les dépendances

```bash
pip install -r requirements.txt
```

### 3. Installer Ollama (optionnel, pour exécuter un LLM local)

* Suivre les instructions officielles sur le site [Ollama](https://ollama.ai/).
* Disponible pour **macOS**, **Ubuntu** et **Windows**.

---

## ⚡ Utilisation avec GPU (LLM local via Ollama)

> Recommandé pour exécuter **Llama 3.2** en local.

1. Installer **Ollama** (voir doc officielle).

2. Lancer Ollama et télécharger le modèle :

```bash
ollama pull llama3.2
ollama run llama3.2
```

3. Définir l’URL local d’Ollama dans `.env` :

```env
OLLAMA_URL=http://localhost:11434
```

4. Installer les dépendances CPU (si nécessaire) :

```bash
pip install -r requirements.txt
```

---

## ▶️ Lancer l’application

```bash
streamlit run main.py
```

Une fois l’app démarrée :

* Dans le menu **Configuration IA** (barre latérale), choisissez :

  * **Local** → mode limité
  * **OpenAI** → entrez votre clé API
  * **Ollama** → utilisez votre LLM local

---
config.py #pour modifier les configurations
main.py # Pour lancer le streamlit
system_prompt.py # Pour modifier le systeme prompt pour le modele
ma
✅ Vous pouvez maintenant poser vos questions liées aux procédures douanières ivoiriennes directement via l’interface Streamlit.
