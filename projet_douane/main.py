"""
Main application file for the Customs AI Assistant
Streamlit interface and main application logic
"""

import streamlit as st
import time
import datetime
import json

# Import custom modules
import config
from system_prompt import CustomsChatbot, get_ai_client, setup_ai

# Configuration de la page
st.set_page_config(**config.PAGE_CONFIG)

# Apply CSS styles
st.markdown(config.CSS_STYLES, unsafe_allow_html=True)

# Initialisation du chatbot et du state
def initialize_session_state():
    """Initialize all session state variables"""
    if 'chatbot' not in st.session_state:
        st.session_state.chatbot = CustomsChatbot()

    if 'ai_client' not in st.session_state:
        st.session_state.ai_client = None

    if 'ai_provider' not in st.session_state:
        st.session_state.ai_provider = "local"

    if 'ai_model' not in st.session_state:
        st.session_state.ai_model = None

    if 'messages' not in st.session_state:
        welcome_msg = config.WELCOME_MESSAGE.copy()
        welcome_msg['timestamp'] = datetime.datetime.now().strftime("%H:%M")
        st.session_state.messages = [welcome_msg]

    if 'stats' not in st.session_state:
        st.session_state.stats = config.DEFAULT_STATS.copy()

def render_header():
    """Render the main header"""
    st.markdown("""
    <div class="main-header">
        <h1>🏛️ Assistant IA - Douane Ivoirienne</h1>
        <p>Service d'information automatisé disponible 24h/24 - 7j/7</p>
    </div>
    """, unsafe_allow_html=True)

def render_sidebar():
    """Render the sidebar with configuration and quick questions"""
    with st.sidebar:
        st.header("🔧 Configuration IA")
        
        # Configuration des APIs IA
        client, provider, model = get_ai_client()
        
        if client and provider != "local":
            st.session_state.ai_client = client
            st.session_state.ai_provider = provider
            st.session_state.ai_model = model
            
            # Badge de statut
            status_badges = {
                "openai": "🟢 OpenAI",
                "ollama": "🟣 Ollama"
            }
            st.success(f"✅ {status_badges.get(provider, provider.upper())} configuré")
            
            # Test de connexion pour Ollama
            if provider == "ollama":
                with st.spinner("Test de connexion Ollama..."):
                    try:
                        test_response = client.chat.completions.create(
                            model=model,
                            messages=[{"role": "user", "content": "Test"}],
                            max_tokens=5
                        )
                        st.info("🔗 Connexion Ollama établie")
                    except Exception as e:
                        st.error(f"❌ Échec connexion Ollama: {e}")
            
            # Options avancées
            with st.expander("⚙️ Paramètres IA"):
                if provider == "openai":
                    model_choice = st.selectbox(
                        "Modèle OpenAI",
                        config.OPENAI_MODELS,
                        help="GPT-4 offre de meilleures réponses mais coûte plus cher"
                    )
                    st.session_state.ai_model = model_choice
                
                temperature = st.slider(
                    "Créativité des réponses", 
                    0.0, 1.0, 0.3, 0.1,
                    help="0 = très cohérent, 1 = plus créatif"
                )
                
                st.session_state.ai_settings = {
                    'temperature': temperature
                }
        else:
            st.warning("⚠️ Mode local - Configurez OpenAI ou Ollama pour des réponses améliorées")
            st.session_state.ai_client = None
            st.session_state.ai_provider = "local"
        
        st.divider()
        
        # Questions fréquentes
        st.header("🔥 Questions Fréquentes")
        
        # Boutons pour questions rapides
        for question in config.COMMON_QUESTIONS:
            if st.button(question, key=f"q_{question}", use_container_width=True):
                handle_quick_question(question)
        
        st.divider()
        
        # Statistiques
        render_stats()
        
        st.divider()
        
        # Statut des services
        render_service_status()
        
        st.divider()
        
        # Informations système
        render_system_info()

def handle_quick_question(question):
    """Handle quick question button clicks"""
    # Ajouter la question comme message utilisateur
    st.session_state.messages.append({
        'role': 'user',
        'content': question,
        'timestamp': datetime.datetime.now().strftime("%H:%M")
    })
    
    # Générer la réponse
    if st.session_state.ai_client and st.session_state.ai_provider != "local":
        response_data = st.session_state.chatbot.generate_ai_response(
            question, 
            st.session_state.ai_client,
            st.session_state.ai_provider,
            st.session_state.ai_model
        )
    else:
        response_data = st.session_state.chatbot.find_best_response(question)
    
    st.session_state.messages.append({
        'role': 'assistant',
        'content': response_data['response'],
        'timestamp': datetime.datetime.now().strftime("%H:%M"),
        'links': response_data.get('links', []),
        'source': response_data.get('source', 'local')
    })
    st.rerun()

def render_stats():
    """Render statistics section"""
    st.header("📊 Statistiques en Temps Réel")
    
    col1, col2 = st.columns(2)
    with col1:
        st.metric("Questions traitées", st.session_state.stats['total_questions'])
        st.metric("Temps de réponse", f"{st.session_state.stats['avg_response_time']}s")
    
    with col2:
        resolution_rate = round((st.session_state.stats['resolved']/st.session_state.stats['total_questions'])*100)
        st.metric("Taux de résolution", f"{resolution_rate}%")
        st.metric("Satisfaction", f"{st.session_state.stats['satisfaction']}%")
    
    # Nouvelle métrique IA
    if st.session_state.stats['ai_responses'] > 0:
        ai_percentage = round((st.session_state.stats['ai_responses']/st.session_state.stats['total_questions'])*100)
        st.metric("Réponses IA avancées", st.session_state.stats['ai_responses'], 
                 delta=f"{ai_percentage}%")

def render_service_status():
    """Render service status section"""
    st.header("🌐 Statut des Services")
    
    services_status = {
        "SYDAM": "online",
        "Base de données": "online", 
        "OpenAI API": "online" if st.session_state.ai_provider == "openai" else "offline",
        "Ollama Local": "online" if st.session_state.ai_provider == "ollama" else "offline"
    }
    
    for service, status in services_status.items():
        status_class = f"status-{status}"
        status_text = "🟢 En ligne" if status == "online" else "🔴 Hors ligne"
        st.markdown(f'<span class="status-indicator {status_class}"></span>{service}: {status_text}', 
                   unsafe_allow_html=True)

def render_system_info():
    """Render system information section"""
    st.header("ℹ️ Informations")
    st.info("""
    **🤖 Intelligence Artificielle**
    - Support OpenAI et Ollama
    - Réponses contextualisées
    - Apprentissage continu
    
    
    **⏰ Disponibilité**
    - Service 24h/24, 7j/7
    - Réponses instantanées
    - Support multimodal
    
    **📋 Services**
    - Procédures simplifiées
    - Formulaires adaptés
    - Documentation officielle
    """)

def render_chat_messages():
    """Render chat messages"""
    chat_container = st.container()
    
    with chat_container:
        for message in st.session_state.messages:
            if message['role'] == 'user':
                st.markdown(f"""
                <div class="chat-message user-message">
                    <strong>👤 Vous</strong> <span class="timestamp">{message['timestamp']}</span>
                    <br>{message['content']}
                </div>
                """, unsafe_allow_html=True)
            else:
                # Badge du provider IA
                source = message.get('source', 'local')
                badge_class = f"{source}-badge"
                
                links_html = ""
                if message.get('links'):
                    links_html = "<br><br><strong>📎 Liens utiles :</strong><br>"
                    for link in message['links']:
                        links_html += f'<a href="{link["url"]}" class="link-button" target="_blank">📄 {link["text"]}</a>'
                
                st.markdown(f"""
                <div class="chat-message bot-message">
                    <strong>🤖 Assistant IA</strong> 
                    <span class="ai-provider-badge {badge_class}">{source}</span>
                    <span class="timestamp">{message['timestamp']}</span>
                    <br>{message['content']}{links_html}
                </div>
                """, unsafe_allow_html=True)

def render_chat_input():
    """Render chat input section"""
    st.divider()
    
    # Indicateur de statut en temps réel
    col1, col2, col3 = st.columns([2, 1, 1])
    with col1:
        st.markdown(f"**Statut:** 🟢 En ligne | **Provider:** {st.session_state.ai_provider.upper()}")
    with col2:
        if st.session_state.ai_model:
            st.markdown(f"**Modèle:** {st.session_state.ai_model}")
    with col3:
        st.markdown(f"**Messages:** {len(st.session_state.messages)}")
    
    # Formulaire de saisie
    with st.form(key="chat_form", clear_on_submit=True):
        col1, col2 = st.columns([4, 1])
        
        with col1:
            user_input = st.text_input(
                "",
                placeholder="Posez votre question sur les procédures douanières...",
                label_visibility="collapsed"
            )
        
        with col2:
            submitted = st.form_submit_button("📤 Envoyer", use_container_width=True)
    
    return user_input, submitted

def render_action_buttons():
    """Render action buttons"""
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        if st.button("🔄 Nouvelle conversation", use_container_width=True):
            welcome_msg = config.WELCOME_MESSAGE.copy()
            welcome_msg['timestamp'] = datetime.datetime.now().strftime("%H:%M")
            st.session_state.messages = [welcome_msg]
            st.rerun()

    with col2:
        if st.button("📋 Export conversation", use_container_width=True):
            chat_history = ""
            for msg in st.session_state.messages:
                role = "Vous" if msg['role'] == 'user' else f"Assistant ({msg.get('source', 'local')})"
                chat_history += f"[{msg['timestamp']}] {role}: {msg['content']}\n\n"
            
            st.download_button(
                label="💾 Télécharger",
                data=chat_history,
                file_name=f"chat_douane_{datetime.datetime.now().strftime('%Y%m%d_%H%M')}.txt",
                mime="text/plain"
            )

    with col3:
        if st.button("🎯 Suggestions", use_container_width=True):
            suggestions = [
                "Comment calculer les droits de douane ?",
                "Procédure d'importation de véhicules",
                "Documents requis pour exporter du cacao"
            ]
            for sugg in suggestions:
                st.write(f"• {sugg}")

    with col4:
        if st.button("📞 Contact urgence", use_container_width=True):
            st.info("""
            **Contacts d'urgence :**
            ☎️ +225 XX XX XX XX
            📧 urgence@douanes.gouv.ci
            🌐 www.douanes.gouv.ci
            """)

def process_user_message(user_input):
    """Process user message and generate response"""
    # Ajouter le message utilisateur
    st.session_state.messages.append({
        'role': 'user',
        'content': user_input,
        'timestamp': datetime.datetime.now().strftime("%H:%M")
    })
    
    # Simulation du temps de traitement avec indicateur
    with st.spinner('🤖 Analyse de votre question...'):
        time.sleep(1.5)  # Simulation du délai de l'IA
    
    # Générer la réponse (OpenAI, Ollama ou local)
    if st.session_state.ai_client and st.session_state.ai_provider != "local":
        try:
            response_data = st.session_state.chatbot.generate_ai_response(
                user_input, 
                st.session_state.ai_client,
                st.session_state.ai_provider,
                st.session_state.ai_model
            )
            
            # Mettre à jour les stats IA
            if response_data.get('source') in ['openai', 'ollama']:
                st.session_state.stats['ai_responses'] += 1
                
        except Exception as e:
            st.error(f"Erreur {st.session_state.ai_provider.upper()}, utilisation du mode local : {str(e)}")
            response_data = st.session_state.chatbot.find_best_response(user_input)
    else:
        response_data = st.session_state.chatbot.find_best_response(user_input)
    
    st.session_state.messages.append({
        'role': 'assistant',
        'content': response_data['response'],
        'timestamp': datetime.datetime.now().strftime("%H:%M"),
        'links': response_data.get('links', []),
        'source': response_data.get('source', 'local')
    })
    
    # Mettre à jour les statistiques
    st.session_state.stats['total_questions'] += 1
    if len(response_data.get('links', [])) > 0:
        st.session_state.stats['resolved'] += 1

def render_feedback_section():
    """Render feedback section"""
    st.divider()
    col1, col2, col3 = st.columns(3)

    with col1:
        if st.button("👍 Utile", use_container_width=True):
            st.session_state.stats['satisfaction'] = min(100, st.session_state.stats['satisfaction'] + 1)
            st.success("Merci pour votre retour positif !")

    with col2:
        if st.button("👎 Pas utile", use_container_width=True):
            feedback = st.text_area("Dites-nous comment améliorer:", placeholder="Votre suggestion...")
            if feedback:
                st.info("Merci, nous prendrons en compte vos suggestions !")

    with col3:
        if st.button("🐛 Signaler un problème", use_container_width=True):
            st.error("Problème signalé ! Un technicien sera notifié.")

def render_footer():
    """Render footer with documentation"""
    st.divider()
    

def main():
    """Main application function"""
    # Initialize session state
    initialize_session_state()
    
    # Render header
    render_header()
    
    # Render sidebar
    render_sidebar()
    
    # Main chat area
    st.header("💬 Assistant Conversationnel")
    
    # Render chat messages
    render_chat_messages()
    
    # Render chat input
    user_input, submitted = render_chat_input()
    
    # Render action buttons
    render_action_buttons()
    
    # Process user message if submitted
    if submitted and user_input:
        process_user_message(user_input)
        st.rerun()
    
    # Render feedback section
    render_feedback_section()
    
    # Render footer
    render_footer()

if __name__ == "__main__":
    main()