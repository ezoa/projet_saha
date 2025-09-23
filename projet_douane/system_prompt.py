"""
Ezoa 20250922
"""

import streamlit as st
import openai
import datetime
from typing import List, Dict, Tuple
import config

class CustomsChatbot:
    def __init__(self):
        self.knowledge_base = config.KNOWLEDGE_BASE
        self.common_questions = config.COMMON_QUESTIONS
        self.system_prompt = self._create_system_prompt()
    
    def _create_system_prompt(self) -> str:
        """Crée le prompt système pour les APIs IA avec le contexte douanier ivoirien"""
        return """Tu es un assistant IA spécialisé dans les procédures douanières de la Côte d'Ivoire. 
        Tu travailles pour la Direction Générale des Douanes de Côte d'Ivoire.

        CONTEXTE IMPORTANT :
        - Système SYDAM : plateforme de dédouanement électronique obligatoire
        - Tarif douanier basé sur la nomenclature HS (Harmonized System)
        - TVA : 18% sur valeur CAF + droits de douane
        - Redevance statistique : 1% de la valeur CAF
        - Prélèvement CEDEAO : 0,5%
        - Bureaux principaux : Port d'Abidjan, Aéroport FHB, frontières terrestres
        - Horaires : 7h30-17h30 en semaine, service 24h/24 au port et aéroport

        INSTRUCTIONS :
        1. Réponds UNIQUEMENT aux questions liées aux douanes ivoiriennes
        2. Utilise un langage professionnel mais accessible
        3. Fournis des informations précises et officielles
        4. Propose toujours des liens vers les formulaires pertinents
        5. Si tu n'es pas certain, recommande de contacter un agent douanier
        6. Utilise des listes à puces pour structurer tes réponses
        7. Mentionne les références légales quand c'est pertinent

        SUJETS PRINCIPAUX :
        - Import/Export de marchandises
        - Calcul des droits et taxes
        - Documents requis
        - Procédures SYDAM
        - Régimes douaniers (transit, entrepôt, etc.)
        - Contacts et horaires des services
        """
    
    def get_relevant_context(self, user_input: str) -> str:
        """Extrait le contexte pertinent de la base de connaissances"""
        input_lower = user_input.lower()
        relevant_info = []
        
        for item in self.knowledge_base:
            for keyword in item['keywords']:
                if keyword.lower() in input_lower:
                    relevant_info.append({
                        'response': item['response'],
                        'links': item['links']
                    })
                    break
        
        if relevant_info:
            context = "INFORMATIONS OFFICIELLES PERTINENTES :\n\n"
            for info in relevant_info[:2]:  # Limite à 2 contextes pour éviter la surcharge
                context += f"{info['response']}\n\n"
            return context
        
        return ""
    
    def generate_ai_response(self, user_input: str, client, provider: str, model: str) -> Dict:
        """Génère une réponse avec OpenAI ou Ollama en utilisant le contexte spécialisé"""
        try:
            # Obtenir le contexte pertinent
            context = self.get_relevant_context(user_input)
            
            # Construire le message avec contexte
            user_message = f"{context}\nQUESTION DE L'USAGER : {user_input}"
            
            # Adapter les paramètres selon le provider
            if provider == "ollama":
                response = client.chat.completions.create(
                    model=model,
                    messages=[
                        {"role": "system", "content": self.system_prompt},
                        {"role": "user", "content": user_message}
                    ],
                    max_tokens=config.API_SETTINGS['max_tokens'],
                    temperature=config.API_SETTINGS['temperature'],
                    stream=False
                )
            else:  # OpenAI
                response = client.chat.completions.create(
                    model=model,
                    messages=[
                        {"role": "system", "content": self.system_prompt},
                        {"role": "user", "content": user_message}
                    ],
                    max_tokens=config.API_SETTINGS['max_tokens'],
                    temperature=config.API_SETTINGS['temperature'],
                    presence_penalty=config.API_SETTINGS['presence_penalty'],
                    frequency_penalty=config.API_SETTINGS['frequency_penalty']
                )
            
            ai_response = response.choices[0].message.content
            
            # Extraire les liens suggérés basés sur le contexte
            suggested_links = self._extract_relevant_links(user_input)
            
            return {
                'response': ai_response,
                'links': suggested_links,
                'source': provider
            }
            
        except Exception as e:
            st.error(f"Erreur API {provider.upper()} : {str(e)}")
            # Fallback vers la méthode locale
            return self.find_best_response(user_input)
    
    def _extract_relevant_links(self, user_input: str) -> List[Dict]:
        """Extrait les liens pertinents basés sur les mots-clés"""
        input_lower = user_input.lower()
        relevant_links = []
        
        for keyword, links in config.LINK_MAPPING.items():
            if keyword in input_lower:
                relevant_links.extend(links)
        
        # Ajouter des liens génériques si aucun spécifique trouvé
        if not relevant_links:
            relevant_links = config.DEFAULT_LINKS.copy()
        
        return relevant_links[:3]  # Limite à 3 liens
    
    def find_best_response(self, user_input: str) -> Dict:
        """Méthode de fallback utilisant la base de connaissances locale"""
        input_lower = user_input.lower()
        best_match = None
        max_score = 0
        
        for item in self.knowledge_base:
            score = 0
            for keyword in item['keywords']:
                if keyword.lower() in input_lower:
                    # Score plus élevé pour les mots-clés plus longs (plus spécifiques)
                    score += len(keyword.split())
            
            if score > max_score:
                max_score = score
                best_match = item
        
        if max_score > 0:
            return {**best_match, 'source': 'local'}
        
        # Réponse par défaut avec suggestions
        return {
            'response': """Je ne suis pas certain de comprendre votre question. 

Pourriez-vous la reformuler ou préciser votre demande ? 

Vous pouvez également choisir parmi les questions fréquentes dans le menu latéral ou contacter directement un agent douanier pour une assistance personnalisée.""",
            'links': [
                {'text': 'Contactez un agent douanier', 'url': 'https://www.douanes.ci/'},
                {'text': 'FAQ complète', 'url': 'https://www.douanes.ci/'},
                {'text': 'Guide utilisateur', 'url': 'https://www.douanes.ci/'}
            ],
            'source': 'local'
        }


def get_ai_client():
    """Initialise le client IA (OpenAI ou Ollama)"""
    with st.sidebar:
        ai_provider = st.selectbox(
            "🤖 Fournisseur IA",
            config.AI_PROVIDERS,
            help="Choisissez votre fournisseur d'IA préféré"
        )
        
        if ai_provider == "OpenAI":
            api_key = st.secrets.get("OPENAI_API_KEY") or st.text_input(
                "🔑 Clé API OpenAI", 
                type="password", 
                help="Entrez votre clé API OpenAI"
            )
            
            if api_key:
                client = openai.OpenAI(api_key=api_key)
                return client, "openai", "gpt-3.5-turbo"
                
        elif ai_provider == "Ollama":
            ollama_base_url = st.text_input(
                "🌐 URL Ollama", 
                value=config.DEFAULT_OLLAMA_URL,
                help="URL de votre serveur Ollama"
            )
            
            ollama_model = st.selectbox(
                "🧠 Modèle Ollama",
                config.OLLAMA_MODELS,
                help="Choisissez le modèle Ollama à utiliser"
            )
            
            if ollama_base_url:
                try:
                    client = openai.OpenAI(
                        base_url=ollama_base_url,
                        api_key="ollama"  # Ollama n'a pas besoin de vraie clé API
                    )
                    return client, "ollama", ollama_model
                except Exception as e:
                    st.error(f"Erreur de connexion Ollama: {e}")
    
    return None, "local", None


@st.cache_data
def setup_ai():
    """Configuration sécurisée des APIs IA"""
    return True