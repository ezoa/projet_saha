"""
Configuration file for the Customs AI Assistant
Contains all configuration settings, CSS styles, and constants
"""

import streamlit as st
from typing import List, Dict

# Page Configuration
PAGE_CONFIG = {
    "page_title": "Assistant IA Douane Ivoirienne",
    "page_icon": "🏛️",
    "layout": "wide",
    "initial_sidebar_state": "expanded"
}

# AI Configuration
AI_PROVIDERS = ["Local (Base)", "OpenAI", "Ollama"]
OPENAI_MODELS = ["gpt-3.5-turbo", "gpt-4", "gpt-4-turbo-preview"]
OLLAMA_MODELS = ["llama3.2:latest"]
DEFAULT_OLLAMA_URL = "http://localhost:11434/v1"

# Common Questions
COMMON_QUESTIONS = [
    "Comment importer des marchandises ?",
    "Quels sont les droits de douane ?",
    "Documents requis pour l'export",
    "Comment utiliser SYDAM ?",
    "Horaires des bureaux de douane",
    "Procédure de transit",
    "Régime d'entrepôt sous douane",
    "Calcul des taxes d'importation"
]

# Knowledge Base
KNOWLEDGE_BASE = [
    {
        'keywords': ['import', 'importer', 'importation', 'marchandises étrangères'],
        'response': """Pour importer des marchandises en Côte d'Ivoire, vous devez :
• Obtenir un numéro d'importateur auprès des services douaniers
• Présenter une facture commerciale légalisée
• Fournir un connaissement ou lettre de transport aérien
• Déclarer vos marchandises via le système SYDAM
• Payer les droits et taxes applicables
• Respecter les normes et réglementations spécifiques aux produits""",
        'links': [
            {'text': 'Formulaire de déclaration d\'importation', 'url': 'https://www.douanes.ci/'},
            {'text': 'Tarif douanier 2024', 'url': 'https://www.douanes.ci/'},
            {'text': 'Guide de l\'importateur', 'url': 'https://www.douanes.ci/'}
        ]
    },
    {
        'keywords': ['export', 'exporter', 'exportation', 'vendre à l\'étranger'],
        'response': """Pour exporter depuis la Côte d'Ivoire :
• Enregistrez-vous comme exportateur agréé
• Obtenez les certificats nécessaires (origine, phytosanitaire, etc.)
• Déclarez vos marchandises via SYDAM
• Respectez les quotas et restrictions éventuels
• Acquittez les taxes d'exportation si applicables
• Suivez les procédures de change pour les devises""",
        'links': [
            {'text': 'Demande de certificat d\'origine', 'url': 'https://www.douanes.ci/'},
            {'text': 'Liste des produits soumis à restrictions', 'url': 'https://www.douanes.ci/'},
            {'text': 'Procédures d\'exportation', 'url': 'https://www.douanes.ci/'}
        ]
    },
    {
        'keywords': ['droits', 'taxes', 'tarifs', 'coût', 'combien', 'prix', 'calcul'],
        'response': """Les droits et taxes à l'importation comprennent :
• Droits de douane (selon classification HS du tarif douanier)
• TVA (18% calculée sur valeur + droits de douane)
• Redevance statistique (1% de la valeur CAF)
• Prélèvement communautaire CEDEAO (0,5%)
• Taxes spécifiques selon le type de produit

Formule de calcul : Valeur CAF + Droits + Taxes = Coût total""",
        'links': [
            {'text': 'Simulateur de droits et taxes', 'url': 'https://www.douanes.ci/'},
            {'text': 'Grille tarifaire officielle', 'url': 'https://www.douanes.ci/'},
            {'text': 'Guide de calcul des taxes', 'url': 'https://www.douanes.ci/'}
        ]
    },
    {
        'keywords': ['documents', 'papiers', 'dossier', 'pièces', 'formulaires'],
        'response': """Documents requis pour le dédouanement :
• Facture commerciale originale et certifiée
• Connaissement maritime ou LTA (Lettre de Transport Aérien)
• Liste de colisage détaillée
• Certificat d'origine (si préférence tarifaire)
• Permis/licences spécifiques selon le produit
• Attestation de change (si montant > 5 millions FCFA)
• Certificats sanitaires/phytosanitaires si requis""",
        'links': [
            {'text': 'Check-list complète des documents', 'url': 'https://www.douanes.ci/'},
            {'text': 'Modèles de documents', 'url': 'https://www.douanes.ci/'},
            {'text': 'Légalisation des documents', 'url': 'https://www.douanes.ci/'}
        ]
    },
    {
        'keywords': ['sydam', 'système', 'déclaration', 'électronique', 'en ligne'],
        'response': """SYDAM (Système de Dédouanement Automatisé des Marchandises) :
• Déclaration électronique obligatoire pour tous les dédouanements
• Paiement en ligne des droits et taxes via banques agréées
• Suivi en temps réel de vos dossiers de dédouanement
• Interface disponible 24h/24 et 7j/7
• Formation gratuite disponible pour les nouveaux utilisateurs
• Support technique disponible pendant les heures ouvrables""",
        'links': [
            {'text': 'Accès au portail SYDAM', 'url': 'https://www.douanes.ci/info/sydam-world'},
            {'text': 'Manuel utilisateur SYDAM', 'url': 'https://www.douanes.ci/info/sydam-world'},
            {'text': 'Formation SYDAM', 'url': 'https://www.douanes.ci/info/sydam-world'}
        ]
    },
    {
        'keywords': ['horaires', 'heures', 'ouverture', 'bureau', 'contact'],
        'response': """Horaires des services douaniers :
• Bureaux de douane : Lundi-Vendredi 7h30-17h30, Samedi 8h-12h
• Service de garde : 24h/24 au Port d'Abidjan et Aéroport FHB
• SYDAM : Disponible 24h/24, 7j/7 (maintenance dimanche 2h-6h)
• Centre d'appels : Lundi-Vendredi 8h-18h
• Service clients : +225 XX XX XX XX""",
        'links': [
            {'text': 'Localisation des bureaux', 'url': 'https://www.douanes.ci/'},
            {'text': 'Contacts d\'urgence', 'url': 'https://www.douanes.ci/'},
            {'text': 'Annuaire des services', 'url': 'https://www.douanes.ci/'}
        ]
    },
    {
        'keywords': ['transit', 'marchandises en transit', 'passage', 'transitaire'],
        'response': """Le régime de transit permet le passage de marchandises :
• Déclaration de transit obligatoire via SYDAM
• Garantie bancaire ou caution égale aux droits et taxes
• Scellement des marchandises par les services douaniers
• Délai maximum : 15 jours ouvrables (renouvelable)
• Contrôle aux bureaux de départ et d'arrivée
• Itinéraire obligatoirement respecté""",
        'links': [
            {'text': 'Demande de régime de transit', 'url': 'https://www.douanes.ci/'},
            {'text': 'Liste des bureaux de transit', 'url': 'https://www.douanes.ci/'},
            {'text': 'Procédure de cautionnement', 'url': 'https://www.douanes.ci/'}
        ]
    },
    {
        'keywords': ['entrepôt', 'stockage', 'magasin sous douane', 'entreposage'],
        'response': """L'entreposage douanier permet de stocker des marchandises :
• Suspension des droits et taxes pendant la durée de stockage
• Durée maximum : 2 ans renouvelable une fois
• Possibilité de transformation sous surveillance douanière
• Autorisation préalable obligatoire
• Contrôles périodiques par les services douaniers
• Tenue d'un registre des mouvements""",
        'links': [
            {'text': 'Demande d\'autorisation d\'entrepôt', 'url': 'https://www.douanes.ci/'},
            {'text': 'Cahier des charges entreposage', 'url': 'https://www.douanes.ci/'},
            {'text': 'Réglementation entrepôts', 'url': 'https://www.douanes.ci/'}
        ]
    }
]

# Links mapping for extracting relevant links
LINK_MAPPING = {
    'import': [
        {'text': 'Formulaire de déclaration d\'importation', 'url': 'https://www.douanes.ci/'},
        {'text': 'Tarif douanier 2025', 'url': 'https://www.douanes.ci/'}
    ],
    'export': [
        {'text': 'Demande de certificat d\'origine', 'url': 'https://www.douanes.ci/'},
        {'text': 'Procédures d\'exportation', 'url': 'https://www.douanes.ci/'}
    ],
    'sydam': [
        {'text': 'Accès au portail SYDAM', 'url': 'https://www.douanes.ci/info/sydam-world'},
        {'text': 'Manuel utilisateur SYDAM', 'url': 'https://www.douanes.ci/info/sydam-world'}
    ],
    'taxes': [
        {'text': 'Simulateur de droits et taxes', 'url': 'https://www.douanes.ci/professionnel'},
        {'text': 'Grille tarifaire officielle', 'url': 'https://www.douanes.ci/professionnel'}
    ],
    'documents': [
        {'text': 'Check-list complète des documents', 'url': 'https://www.douanes.ci/documentpublic'},
        {'text': 'Modèles de documents', 'url': 'https://www.douanes.ci/documentpublic'}
    ]
}

# Default links for fallback
DEFAULT_LINKS = [
    {'text': 'Contactez un agent douanier', 'url': 'https://www.douanes.ci/'},
    {'text': 'FAQ complète', 'url': 'https://www.douanes.ci/documentpublic'}
]

# CSS Styles
CSS_STYLES = """
<style>
    /* Variables CSS pour les thèmes */
    :root {
        --primary-color: #ff7900;
        --primary-light: #ff9f40;
        --success-color: #4CAF50;
        --warning-color: #ff9800;
        --info-color: #2196f3;
        --text-primary: #333;
        --text-secondary: #666;
        --bg-primary: #ffffff;
        --bg-secondary: #f5f5f5;
        --border-color: #e0e0e0;
        --shadow: rgba(0,0,0,0.1);
    }

    /* Détection automatique du thème sombre */
    @media (prefers-color-scheme: dark) {
        :root {
            --text-primary: #ffffff;
            --text-secondary: #cccccc;
            --bg-primary: #1e1e1e;
            --bg-secondary: #2d2d2d;
            --border-color: #404040;
            --shadow: rgba(255,255,255,0.1);
        }
    }

    /* Styles adaptatifs */
    .main-header {
        background: linear-gradient(90deg, var(--primary-color), var(--primary-light));
        padding: 1rem;
        border-radius: 10px;
        color: white;
        margin-bottom: 2rem;
        box-shadow: 0 4px 8px var(--shadow);
    }

    .chat-message {
        padding: 1rem;
        border-radius: 10px;
        margin: 0.5rem 0;
        border: 1px solid var(--border-color);
        background-color: var(--bg-primary);
        color: var(--text-primary);
        box-shadow: 0 2px 4px var(--shadow);
        transition: all 0.3s ease;
    }

    .user-message {
        background: linear-gradient(135deg, #e3f2fd, #bbdefb);
        border-left: 4px solid var(--info-color);
    }

    .bot-message {
        background: linear-gradient(135deg, #fff3e0, #ffe0b2);
        border-left: 4px solid var(--warning-color);
    }

    /* Adaptation pour le thème sombre */
    @media (prefers-color-scheme: dark) {
        .user-message {
            background: linear-gradient(135deg, #1a237e, #283593);
            color: white;
        }
        
        .bot-message {
            background: linear-gradient(135deg, #e65100, #ff9800);
            color: white;
        }
    }

    .metric-card {
        background: var(--bg-primary);
        padding: 1rem;
        border-radius: 8px;
        border: 1px solid var(--border-color);
        text-align: center;
        color: var(--text-primary);
        box-shadow: 0 2px 4px var(--shadow);
        transition: transform 0.2s ease;
    }

    .metric-card:hover {
        transform: translateY(-2px);
        box-shadow: 0 4px 8px var(--shadow);
    }

    .quick-question {
        background-color: var(--bg-secondary);
        border: 1px solid var(--border-color);
        border-radius: 8px;
        padding: 0.5rem;
        margin: 0.2rem 0;
        cursor: pointer;
        transition: all 0.3s ease;
        color: var(--text-primary);
    }

    .quick-question:hover {
        background: linear-gradient(135deg, var(--primary-color), var(--primary-light));
        color: white;
        transform: translateX(5px);
    }

    .link-button {
        background: linear-gradient(135deg, var(--primary-color), var(--primary-light));
        color: white;
        padding: 0.3rem 0.8rem;
        border-radius: 5px;
        text-decoration: none;
        font-size: 0.8rem;
        margin: 0.2rem;
        display: inline-block;
        transition: all 0.3s ease;
        box-shadow: 0 2px 4px var(--shadow);
    }

    .link-button:hover {
        transform: translateY(-2px);
        box-shadow: 0 4px 8px var(--shadow);
        filter: brightness(1.1);
    }

    .timestamp {
        font-size: 0.7rem;
        color: var(--text-secondary);
        text-align: right;
    }

    .ai-provider-badge {
        display: inline-block;
        padding: 2px 8px;
        border-radius: 12px;
        font-size: 0.6rem;
        font-weight: bold;
        text-transform: uppercase;
        margin-left: 5px;
    }

    .openai-badge {
        background-color: #10a37f;
        color: white;
    }

    .ollama-badge {
        background-color: #7c3aed;
        color: white;
    }

    .local-badge {
        background-color: var(--text-secondary);
        color: white;
    }

    /* Animations */
    @keyframes fadeIn {
        from { opacity: 0; transform: translateY(10px); }
        to { opacity: 1; transform: translateY(0); }
    }

    .chat-message {
        animation: fadeIn 0.3s ease-out;
    }

    /* Style pour les indicateurs de statut */
    .status-indicator {
        display: inline-block;
        width: 8px;
        height: 8px;
        border-radius: 50%;
        margin-right: 5px;
    }

    .status-online { background-color: var(--success-color); }
    .status-offline { background-color: #f44336; }
    .status-loading { background-color: var(--warning-color); animation: pulse 1s infinite; }

    @keyframes pulse {
        0% { opacity: 1; }
        50% { opacity: 0.5; }
        100% { opacity: 1; }
    }

    /* Responsive design */
    @media (max-width: 768px) {
        .main-header {
            padding: 0.5rem;
            margin-bottom: 1rem;
        }
        
        .chat-message {
            padding: 0.7rem;
            margin: 0.3rem 0;
        }
    }
</style>
"""

# Default statistics
DEFAULT_STATS = {
    'total_questions': 1247,
    'resolved': 1089,
    'avg_response_time': 2.3,
    'satisfaction': 94,
    'ai_responses': 0
}

# Welcome message
WELCOME_MESSAGE = {
    'role': 'assistant',
    'content': "Bonjour ! Je suis votre assistant virtuel de la Douane Ivoirienne. Comment puis-je vous aider aujourd'hui ?",
    'links': [],
    'source': 'system'
}

# API settings
API_SETTINGS = {
    'max_tokens': 800,
    'temperature': 0.3,
    'presence_penalty': 0.1,
    'frequency_penalty': 0.1
}