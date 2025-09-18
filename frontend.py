

import streamlit as st
import requests
import json
import pandas as pd
from io import BytesIO
import time
from datetime import datetime, timedelta
import os
from openai import OpenAI
import re
from dotenv import load_dotenv
import hashlib
from difflib import SequenceMatcher
import numpy as np

# Load environment variables from .env file
load_dotenv()

# Configure Streamlit page
st.set_page_config(
    page_title="Gestion intelligente des sinistres ",
    page_icon="📄",
    layout="wide",
    initial_sidebar_state="expanded"
)

# API Configuration
# API_BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8000")
API_BASE_URL = os.getenv("API_BASE_URL", "https://j80wc97f-8000.asse.devtunnels.ms/")
SUPPORTED_EXTENSIONS = [".pdf", ".docx", ".doc", ".pptx", ".ppt", ".html", ".htm", ".txt", ".md"]

# Initialize AI clients with multiple options
@st.cache_resource
def get_ai_clients():
    """Get available AI clients (OpenAI and/or Ollama)"""
    clients = {"openai": None, "ollama": None}
    
    # 1. Try OpenAI first
    api_key = None
    
    # Environment variable
    api_key = os.getenv("OPENAI_API_KEY")
    
    # Streamlit secrets (fallback)
    if not api_key:
        try:
            api_key = st.secrets.get("OPENAI_API_KEY")
        except:
            pass
    
    if api_key:
        try:
            clients["openai"] = OpenAI(api_key=api_key)
            st.sidebar.success("✅ OpenAI: Available")
        except Exception as e:
            st.sidebar.error(f"❌ OpenAI error: {str(e)}")
    
    # 2. Try Ollama server
    ollama_url = os.getenv("OLLAMA_URL", "http://localhost:11434")
    try:
        ollama_url = st.secrets.get("OLLAMA_URL", ollama_url)
    except:
        pass
    
    try:
        # Test Ollama server connectivity
        response = requests.get(f"{ollama_url}/api/tags", timeout=5)
        if response.status_code == 200:
            # Check if we have any models available
            models = response.json().get("models", [])
            if models:
                clients["ollama"] = {
                    "url": ollama_url,
                    "models": [model["name"] for model in models]
                }
                st.sidebar.success(f"✅ Ollama: Available ({len(models)} models)")
            else:
                st.sidebar.warning("⚠️ Ollama: No models available")
        else:
            st.sidebar.warning("⚠️ Ollama: Not responding")
    except requests.exceptions.RequestException:
        st.sidebar.warning("⚠️ Ollama: Offline")
    
    return clients

def check_ollama_health(ollama_url):
    """Check if Ollama server is healthy"""
    try:
        response = requests.get(f"{ollama_url}/api/tags", timeout=5)
        return response.status_code == 200
    except:
        return False

def query_ollama(prompt, ollama_config, model="llama3.2", max_tokens=1500, temperature=0.1):
    """Query Ollama server with specified model"""
    try:
        payload = {
            "model": model,
            "prompt": prompt,
            "options": {
                "num_predict": max_tokens,
                "temperature": temperature,
                "stop": ["<|eot_id|>", "</s>"]
            },
            "stream": False
        }
        
        response = requests.post(
            f"{ollama_config['url']}/api/generate",
            json=payload,
            headers={"Content-Type": "application/json"},
            timeout=120
        )
        
        if response.status_code == 200:
            result = response.json()
            return True, result.get("response", "")
        else:
            return False, f"HTTP {response.status_code}: {response.text}"
    
    except Exception as e:
        return False, str(e)

def check_api_health():
    """Check if the FastAPI service is running"""
    try:
        response = requests.get(f"{API_BASE_URL}/health", timeout=5)
        return response.status_code == 200
    except requests.exceptions.RequestException:
        return False

def upload_file_to_api(file, output_format="markdown"):
    """Upload file to FastAPI endpoint"""
    try:
        files = {"file": (file.name, file.getvalue(), file.type)}
        data = {"output_format": output_format}
        
        response = requests.post(
            f"{API_BASE_URL}/upload",
            files=files,
            data=data,
            timeout=60
        )
        
        if response.status_code == 200:
            return True, response.json()
        else:
            return False, response.json() if response.content else {"detail": "Unknown error"}
    
    except requests.exceptions.Timeout:
        return False, {"detail": "Request timeout. File might be too large or processing is taking too long."}
    except requests.exceptions.RequestException as e:
        return False, {"detail": f"Connection error: {str(e)}"}

def detect_fraud_patterns(analysis_result, all_results):
    """Detect potential fraud patterns and anomalies"""
    fraud_indicators = []
    risk_score = 0
    
    # 1. Check for duplicates based on content similarity
    current_content = f"{analysis_result.get('resume_incident', '')} {analysis_result.get('assure_nom', '')} {analysis_result.get('montant', '')}"
    
    for prev_result in all_results:
        prev_content = f"{prev_result.get('resume_incident', '')} {prev_result.get('assure_nom', '')} {prev_result.get('montant', '')}"
        similarity = SequenceMatcher(None, current_content.lower(), prev_content.lower()).ratio()
        
        if similarity > 0.8:
            fraud_indicators.append("⚠️ Déclaration très similaire à un dossier existant")
            risk_score += 30
    
    # 2. Check for suspicious amounts
    montant_str = analysis_result.get('montant', '0')
    montant_numbers = re.findall(r'[\d\s]+', montant_str.replace(',', '').replace('.', ''))
    
    if montant_numbers:
        try:
            montant = float(''.join(montant_numbers[0].split()))
            
            # Suspicious round numbers
            if montant > 0 and montant % 100000 == 0 and montant >= 500000:
                fraud_indicators.append("⚠️ Montant rond suspect (multiple de 100,000)")
                risk_score += 15
            
            # Unusually high amounts for certain claim types
            type_sinistre = analysis_result.get('type_sinistre', '').lower()
            if 'vol' in type_sinistre and montant > 2000000:
                fraud_indicators.append("⚠️ Montant anormalement élevé pour un vol")
                risk_score += 20
            elif 'dégât' in type_sinistre and montant > 1500000:
                fraud_indicators.append("⚠️ Montant élevé pour des dégâts matériels")
                risk_score += 15
        except:
            pass
    
    # 3. Check for missing critical documents
    pieces_manquantes = analysis_result.get('pieces_jointes_manquantes', [])
    critical_missing = ['rapport de police', 'constat', 'devis', 'facture']
    
    missing_critical = [doc for doc in pieces_manquantes 
                        if any(critical in doc.lower() for critical in critical_missing)]
    
    if len(missing_critical) >= 3:
        fraud_indicators.append("⚠️ Nombreuses pièces critiques manquantes")
        risk_score += 25
    
    # 4. Check for timing anomalies
    date_sinistre = analysis_result.get('date_sinistre', '')
    if date_sinistre and date_sinistre != 'Non trouvée':
        try:
            # Simple date pattern check
            if 'week-end' in date_sinistre.lower() or 'dimanche' in date_sinistre.lower():
                fraud_indicators.append("ℹ️ Sinistre déclaré un week-end")
                risk_score += 5
        except:
            pass
    
    # 5. Check for inconsistencies in the report
    resume = analysis_result.get('resume_incident', '').lower()
    if resume:
        # Look for contradictory information
        if ('grave' in resume or 'important' in resume) and analysis_result.get('classification') == 'simple':
            fraud_indicators.append("⚠️ Incohérence entre gravité décrite et classification")
            risk_score += 20
    
    # 6. Check for frequent claimant
    assure_nom = analysis_result.get('assure_nom', '')
    if assure_nom and assure_nom != 'Non trouvé':
        same_claimant_count = sum(1 for result in all_results 
                                  if result.get('assure_nom', '') == assure_nom)
        if same_claimant_count >= 2:
            fraud_indicators.append(f"⚠️ Assuré avec {same_claimant_count + 1} déclarations")
            risk_score += 15 * same_claimant_count
    
    # Determine overall fraud risk level
    if risk_score >= 60:
        fraud_level = "ÉLEVÉ"
    elif risk_score >= 30:
        fraud_level = "MOYEN"
    elif risk_score >= 15:
        fraud_level = "FAIBLE"
    else:
        fraud_level = "MINIMAL"
    
    return {
        "indicators": fraud_indicators,
        "risk_score": risk_score,
        "fraud_level": fraud_level
    }

def estimate_processing_cost_and_time(analysis_result):
    """Generate preliminary cost and time estimates"""
    
    # Base processing costs (in FCFA)
    base_cost = 25000  # Base administrative cost
    
    # Base processing time (in days)
    base_time = 5
    
    # Get claim amount for calculations
    montant_str = analysis_result.get('montant', '0')
    montant_numbers = re.findall(r'[\d\s]+', montant_str.replace(',', '').replace('.', ''))
    claim_amount = 0
    
    if montant_numbers:
        try:
            claim_amount = float(''.join(montant_numbers[0].split()))
        except:
            pass
    
    # Adjust based on classification
    classification = analysis_result.get('classification', 'simple').lower()
    
    if classification == 'simple':
        cost_multiplier = 1.0
        time_multiplier = 1.0
    elif classification == 'complexe':
        cost_multiplier = 1.8
        time_multiplier = 2.0
    else:  # suspicieux
        cost_multiplier = 2.5
        time_multiplier = 3.0
    
    # Adjust based on claim amount
    if claim_amount > 1000000:
        cost_multiplier *= 1.5
        time_multiplier *= 1.5
    elif claim_amount > 500000:
        cost_multiplier *= 1.3
        time_multiplier *= 1.3
    
    # Adjust based on missing documents
    pieces_manquantes = analysis_result.get('pieces_jointes_manquantes', [])
    missing_count = len([p for p in pieces_manquantes if p.strip()])
    
    if missing_count > 3:
        cost_multiplier *= 1.4
        time_multiplier *= 1.6
    elif missing_count > 1:
        cost_multiplier *= 1.2
        time_multiplier *= 1.3
    
    # Calculate final estimates
    estimated_cost = int(base_cost * cost_multiplier)
    estimated_days = int(base_time * time_multiplier)
    
    # Add expert/investigation costs for suspicious cases
    if classification == 'suspicieux':
        estimated_cost += 75000  # Expert investigation
        estimated_days += 10     # Additional investigation time
    
    return {
        "estimated_processing_cost": estimated_cost,
        "estimated_processing_days": estimated_days,
        "cost_breakdown": {
            "base_administrative": base_cost,
            "complexity_adjustment": int(base_cost * (cost_multiplier - 1.0)),
            "investigation_cost": 75000 if classification == 'suspicieux' else 0
        }
    }

def analyze_with_ai(content, clients, model_preference="auto", selected_ollama_model="llama3.2"):
    """Enhanced AI analysis with support for both OpenAI and Ollama"""
    
    # Base prompt for both models
    base_prompt = """Analysez ce document d'assurance en tant qu'expert en détection de fraude et extraction d'informations.

Document à analyser:
{content}

Extrayez les informations au format JSON en étant particulièrement attentif aux signaux d'alerte:

{{
    "numero_dossier": "numéro du dossier si trouvé, sinon 'Non trouvé'",
    "montant": "montant exact avec devise si trouvé, sinon 'Non trouvé'",
    "type_sinistre": "type précis (collision, vol, incendie, dégâts des eaux, etc.)",
    "pieces_jointes_manquantes": [
        "liste exacte des pièces mentionnées comme manquantes"
    ],
    "pieces_jointes_fournies": [
        "liste des pièces mentionnées comme fournies"
    ],
    "classification": "simple|complexe|suspicieux",
    "raison_classification": "explication détaillée avec signaux d'alerte éventuels",
    "date_sinistre": "date exacte du sinistre si trouvée",
    "date_declaration": "date de déclaration si différente",
    "assure_nom": "nom complet de l'assuré",
    "courtier_agent": "nom du courtier/agent si mentionné",
    "numero_police": "numéro de police d'assurance",
    "lieu_sinistre": "lieu exact du sinistre",
    "resume_incident": "résumé factuel de l'incident",
    "temoins_mentionnes": "témoins mentionnés ou 'Aucun'",
    "vehicule_implique": "détails véhicule si applicable",
    "signaux_alerte": [
        "liste des éléments suspects ou incohérents détectés"
    ]
}}

Critères de classification renforcés:
- SIMPLE: Documentation complète, montant cohérent, circonstances claires, pas d'anomalies
- COMPLEXE: Montant élevé, multiples parties, documentation importante, circonstances particulières, enquête nécessaire
- SUSPICIEUX: Incohérences temporelles/factuelles, montants inhabituels, documentation insuffisante, timing suspect, contradictions, signaux de fraude potentielle

Soyez particulièrement vigilant aux:
- Montants ronds suspects
- Dates incohérentes
- Descriptions vagues ou contradictoires
- Manque de pièces justificatives critiques
- Similitudes avec des schémas de fraude connus

Répondez uniquement avec le JSON structuré."""

    # Try models based on preference and availability
    models_to_try = []
    
    if model_preference == "openai" and clients["openai"]:
        models_to_try = ["openai"]
    elif model_preference == "ollama" and clients["ollama"]:
        models_to_try = ["ollama"]
    elif model_preference == "auto":
        # Auto: prefer OpenAI, fallback to Ollama
        if clients["openai"]:
            models_to_try.append("openai")
        if clients["ollama"]:
            models_to_try.append("ollama")
    
    if not models_to_try:
        return False, {"error": "No AI models available"}
    
    # Try each available model
    for model_type in models_to_try:
        try:
            if model_type == "openai":
                return analyze_with_openai_direct(content, clients["openai"], base_prompt)
            elif model_type == "ollama":
                return analyze_with_ollama(content, clients["ollama"], base_prompt, selected_ollama_model)
        except Exception as e:
            st.warning(f"Failed to use {model_type}: {str(e)}")
            continue
    
    return False, {"error": "All AI models failed"}

def analyze_with_openai_direct(content, client, base_prompt):
    """Direct OpenAI analysis"""
    try:
        prompt = base_prompt.format(content=content)
        
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": "Vous êtes un expert en analyse de documents d'assurance et détection de fraude. Analysez avec précision et méfiance professionnelle."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.1,
            max_tokens=1500
        )
        
        response_text = response.choices[0].message.content.strip()
        return parse_ai_response(response_text, "OpenAI GPT-4o-mini")
    
    except Exception as e:
        return False, {"error": f"OpenAI error: {str(e)}"}

def analyze_with_ollama(content, ollama_config, base_prompt, model="llama3.2"):
    """Ollama analysis with proper prompt formatting"""
    try:
        # Format prompt for Ollama
        ollama_prompt = f"""Vous êtes un expert en analyse de documents d'assurance et détection de fraude. Analysez avec précision et méfiance professionnelle. Répondez uniquement avec du JSON valide, sans texte supplémentaire.

{base_prompt.format(content=content)}"""
        
        success, response_text = query_ollama(ollama_prompt, ollama_config, model, max_tokens=1500, temperature=0.1)
        
        if not success:
            return False, {"error": f"Ollama error: {response_text}"}
        
        return parse_ai_response(response_text, f"Ollama {model}")
    
    except Exception as e:
        return False, {"error": f"Ollama error: {str(e)}"}

def parse_ai_response(response_text, model_name):
    """Parse AI response and extract JSON"""
    try:
        # Clean the response
        response_text = response_text.strip()
        
        # Remove code block markers if present
        if response_text.startswith("```"):
            response_text = re.sub(r'^```(?:json)?\n?', '', response_text)
            response_text = re.sub(r'\n?```$', '', response_text)
        
        # For Ollama, might need additional cleaning
        if "Ollama" in model_name:
            # Remove any trailing text after the JSON
            json_end = response_text.rfind('}')
            if json_end != -1:
                response_text = response_text[:json_end + 1]
            
            # Find the start of JSON
            json_start = response_text.find('{')
            if json_start != -1:
                response_text = response_text[json_start:]
        
        analysis_result = json.loads(response_text)
        analysis_result["model_used"] = model_name
        return True, analysis_result
        
    except json.JSONDecodeError as e:
        return False, {
            "error": f"Failed to parse {model_name} response as JSON", 
            "raw_response": response_text,
            "json_error": str(e)
        }

def save_to_excel(analysis_results, filename="insurance_analysis.xlsx"):
    """Save enhanced analysis results to Excel file"""
    try:
        # Prepare data for Excel
        excel_data = []
        for result in analysis_results:
            row = {
                "Timestamp": result.get("timestamp"),
                "Filename": result.get("filename"),
                "Numéro Dossier": result.get("numero_dossier"),
                "Montant": result.get("montant"),
                "Type Sinistre": result.get("type_sinistre"),
                "Classification": result.get("classification"),
                "Assuré": result.get("assure_nom"),
                "Date Sinistre": result.get("date_sinistre"),
                "Lieu": result.get("lieu_sinistre"),
                "Pièces Manquantes": "; ".join(result.get("pieces_jointes_manquantes", [])),
                "Niveau Fraude": result.get("fraud_analysis", {}).get("fraud_level"),
                "Score Risque": result.get("fraud_analysis", {}).get("risk_score"),
                "Coût Estimé (FCFA)": result.get("cost_time_estimate", {}).get("estimated_processing_cost"),
                "Délai Estimé (jours)": result.get("cost_time_estimate", {}).get("estimated_processing_days"),
                "Signaux Alerte": "; ".join(result.get("signaux_alerte", [])),
                "Résumé": result.get("resume_incident")
            }
            excel_data.append(row)
        
        # Convert to DataFrame
        df = pd.DataFrame(excel_data)
        
        # Create Excel file in memory
        output = BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            df.to_excel(writer, sheet_name='Analyse Complète', index=False)
            
            # Create summary sheet
            summary_data = {
                "Métrique": [
                    "Total Dossiers",
                    "Cas Simples",
                    "Cas Complexes", 
                    "Cas Suspicieux",
                    "Risque Fraude Élevé",
                    "Coût Total Estimé (FCFA)",
                    "Délai Moyen (jours)"
                ],
                "Valeur": [
                    len(analysis_results),
                    sum(1 for r in analysis_results if r.get('classification', '').lower() == 'simple'),
                    sum(1 for r in analysis_results if r.get('classification', '').lower() == 'complexe'),
                    sum(1 for r in analysis_results if r.get('classification', '').lower() == 'suspicieux'),
                    sum(1 for r in analysis_results if r.get('fraud_analysis', {}).get('fraud_level') == 'ÉLEVÉ'),
                    sum(r.get('cost_time_estimate', {}).get('estimated_processing_cost', 0) for r in analysis_results),
                    np.mean([r.get('cost_time_estimate', {}).get('estimated_processing_days', 0) for r in analysis_results]) if analysis_results else 0
                ]
            }
            pd.DataFrame(summary_data).to_excel(writer, sheet_name='Résumé', index=False)
            
            # Auto-adjust column widths for both sheets
            for sheet_name in writer.sheets:
                worksheet = writer.sheets[sheet_name]
                for column in worksheet.columns:
                    max_length = 0
                    column_letter = column[0].column_letter
                    for cell in column:
                        try:
                            if len(str(cell.value)) > max_length:
                                max_length = len(str(cell.value))
                        except:
                            pass
                    adjusted_width = min(max_length + 2, 50)
                    worksheet.column_dimensions[column_letter].width = adjusted_width
        
        output.seek(0)
        return output.getvalue()
    
    except Exception as e:
        st.error(f"Error creating Excel file: {str(e)}")
        return None

def display_analysis_results(analysis):
    """Display enhanced analysis results"""
    # Main information
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("📋 Informations Principales")
        st.write(f"**Numéro de dossier:** {analysis.get('numero_dossier', 'N/A')}")
        st.write(f"**Numéro de police:** {analysis.get('numero_police', 'N/A')}")
        st.write(f"**Montant:** {analysis.get('montant', 'N/A')}")
        st.write(f"**Type de sinistre:** {analysis.get('type_sinistre', 'N/A')}")
        st.write(f"**Date du sinistre:** {analysis.get('date_sinistre', 'N/A')}")
        st.write(f"**Lieu:** {analysis.get('lieu_sinistre', 'N/A')}")
        st.write(f"**Assuré:** {analysis.get('assure_nom', 'N/A')}")
        st.write(f"**Courtier/Agent:** {analysis.get('courtier_agent', 'N/A')}")
    
    with col2:
        st.subheader("🔍 Classification & Risques")
        classification = analysis.get('classification', 'Non déterminé')
        
        # Color code the classification
        if classification.lower() == 'simple':
            st.success(f"**Classification:** {classification.upper()}")
        elif classification.lower() == 'complexe':
            st.warning(f"**Classification:** {classification.upper()}")
        elif classification.lower() == 'suspicieux':
            st.error(f"**Classification:** {classification.upper()}")
        else:
            st.info(f"**Classification:** {classification}")
        
        st.write(f"**Raison:** {analysis.get('raison_classification', 'N/A')}")
        
        # Display fraud analysis if available
        fraud_analysis = analysis.get('fraud_analysis', {})
        if fraud_analysis:
            fraud_level = fraud_analysis.get('fraud_level', 'MINIMAL')
            risk_score = fraud_analysis.get('risk_score', 0)
            
            if fraud_level == 'ÉLEVÉ':
                st.error(f"🚨 **Risque Fraude:** {fraud_level} ({risk_score} points)")
            elif fraud_level == 'MOYEN':
                st.warning(f"⚠️ **Risque Fraude:** {fraud_level} ({risk_score} points)")
            else:
                st.success(f"✅ **Risque Fraude:** {fraud_level} ({risk_score} points)")
    
    # Documents section
    col3, col4 = st.columns(2)
    
    with col3:
        st.subheader("📎 Pièces Fournies")
        pieces_fournies = analysis.get('pieces_jointes_fournies', [])
        if pieces_fournies and pieces_fournies != ['']:
            for doc in pieces_fournies:
                if doc.strip():
                    st.write(f"✅ {doc}")
        else:
            st.write("Aucune mentionnée")
    
    with col4:
        st.subheader("❌ Pièces Manquantes")
        pieces_manquantes = analysis.get('pieces_jointes_manquantes', [])
        if pieces_manquantes and pieces_manquantes != ['']:
            for doc in pieces_manquantes:
                if doc.strip():
                    st.write(f"❌ {doc}")
        else:
            st.write("Aucune mentionnée")
    
    # Fraud indicators
    fraud_analysis = analysis.get('fraud_analysis', {})
    if fraud_analysis.get('indicators'):
        st.subheader("🚨 Signaux d'Alerte Détectés")
        for indicator in fraud_analysis['indicators']:
            st.warning(indicator)
    
    # Cost and time estimates
    cost_estimate = analysis.get('cost_time_estimate', {})
    if cost_estimate:
        st.subheader("💰 Estimation des Coûts et Délais")
        col5, col6 = st.columns(2)
        
        with col5:
            cost = cost_estimate.get('estimated_processing_cost', 0)
            st.metric("Coût de Traitement Estimé", f"{cost:,} FCFA")
            
            breakdown = cost_estimate.get('cost_breakdown', {})
            if breakdown:
                st.write("**Détail des coûts:**")
                st.write(f"• Base administrative: {breakdown.get('base_administrative', 0):,} FCFA")
                st.write(f"• Ajustement complexité: {breakdown.get('complexity_adjustment', 0):,} FCFA")
                if breakdown.get('investigation_cost', 0) > 0:
                    st.write(f"• Enquête spécialisée: {breakdown.get('investigation_cost', 0):,} FCFA")
        
        with col6:
            days = cost_estimate.get('estimated_processing_days', 0)
            st.metric("Délai de Traitement Estimé", f"{days} jours")
            
            # Show expected completion date
            if days > 0:
                completion_date = datetime.now() + timedelta(days=days)
                st.write(f"**Date prévisionnelle:** {completion_date.strftime('%d/%m/%Y')}")
    
    # Summary
    st.subheader("📝 Résumé de l'incident")
    st.write(analysis.get('resume_incident', 'Non disponible'))
    
    # Additional signals
    signaux_alerte = analysis.get('signaux_alerte', [])
    if signaux_alerte and signaux_alerte != ['']:
        st.subheader("⚡ Signaux d'Alerte AI")
        for signal in signaux_alerte:
            if signal.strip():
                st.info(signal)

# Initialize session state
if 'analysis_results' not in st.session_state:
    st.session_state.analysis_results = []

def main():
    st.title("📄 Gestion intelligente des sinistres")
    st.markdown("**Analyse avancée avec détection de fraude et estimation des coûts**")
    
    # Show environment info
    with st.expander("🔧 Environment Info", expanded=False):
        st.write(f"**FastAPI URL:** {API_BASE_URL}")
        st.write(f"**Python Version:** {os.sys.version}")
        st.write(f"**Working Directory:** {os.getcwd()}")
    
    # Sidebar configuration
    with st.sidebar:
        st.header("🔧 Configuration")
        
        # API Status
        api_status = check_api_health()
        if api_status:
            st.success("✅ FastAPI: Online")
        else:
            st.error("❌ FastAPI: Offline")
            st.write(f"Trying to connect to: {API_BASE_URL}")
        
        # AI Status
        clients = get_ai_clients()
        
        # AI Model Selection
        st.subheader("🤖 AI Model Selection")
        
        available_models = []
        selected_ollama_model = "llama3.2"  # Default Ollama model
        
        if clients["openai"]:
            available_models.append("OpenAI GPT-4o-mini")
        if clients["ollama"]:
            available_models.append("Ollama")
        
        if available_models:
            if len(available_models) > 1:
                model_choice = st.selectbox(
                    "Choose AI Model",
                    ["Auto (Prefer OpenAI)", "OpenAI GPT-4o-mini", "Ollama"],
                    index=0,
                    help="Auto will try OpenAI first, then fallback to Ollama"
                )
                
                # Map selection to preference
                if "OpenAI" in model_choice and "Auto" not in model_choice:
                    model_preference = "openai"
                elif "Ollama" in model_choice:
                    model_preference = "ollama"
                else:
                    model_preference = "auto"
            else:
                model_choice = available_models[0]
                model_preference = "openai" if "OpenAI" in model_choice else "ollama"
                st.info(f"Using: {model_choice}")
            
            # Show Ollama model selection if Ollama is available
            if clients["ollama"] and (model_preference == "ollama" or model_preference == "auto"):
                st.subheader("🦙 Ollama Model Selection")
                ollama_models = clients["ollama"]["models"]
                if ollama_models:
                    selected_ollama_model = st.selectbox(
                        "Select Ollama Model",
                        ollama_models,
                        index=0 if "llama3.2" not in ollama_models else ollama_models.index("llama3.2"),
                        help="Choose which Ollama model to use for analysis"
                    )
                else:
                    st.warning("No Ollama models available")
        else:
            st.error("❌ No AI models available!")
            st.markdown("""
            **Setup Options:**
            1. **OpenAI**: Set `OPENAI_API_KEY` environment variable
            2. **Ollama**: Set `OLLAMA_URL` environment variable (default: http://localhost:11434)
            
            **Ollama Setup:**
            ```bash
            # Install Ollama
            curl -fsSL https://ollama.ai/install.sh | sh
            
            # Pull a model (e.g., Llama 3.2)
            ollama pull llama3.2
            
            # Start Ollama server
            ollama serve
            ```
            """)
            model_preference = None
            selected_ollama_model = "llama3.2"
        
        # Output format
        output_format = st.selectbox(
            "Output Format",
            ["text", "markdown"],
            index=0,
            help="Text format works better for AI analysis"
        )
        
        # Analysis options
        st.subheader("🔍 Analysis Options")
        enable_ai_analysis = st.checkbox("Enable AI Analysis", value=True, disabled=not available_models)
        enable_fraud_detection = st.checkbox("Enable Fraud Detection", value=True, disabled=not available_models)
        enable_cost_estimation = st.checkbox("Enable Cost/Time Estimation", value=True, disabled=not available_models)
        
        if enable_ai_analysis and available_models:
            model_display = model_choice if available_models else 'No model'
            if model_preference == "ollama" or (model_preference == "auto" and clients["ollama"]):
                model_display += f" ({selected_ollama_model})" if "Ollama" in model_display else f" -> Ollama ({selected_ollama_model})"
            st.info(f"🔍 Analysis enabled with:\n• {model_display}\n• Fraud detection\n• Cost estimation")
        
        # Statistics
        if st.session_state.analysis_results:
            st.subheader("📊 Statistiques")
            total = len(st.session_state.analysis_results)
            suspicious = sum(1 for r in st.session_state.analysis_results 
                             if r.get('classification', '').lower() == 'suspicieux')
            high_risk = sum(1 for r in st.session_state.analysis_results 
                            if r.get('fraud_analysis', {}).get('fraud_level') == 'ÉLEVÉ')
            
            st.metric("Total Dossiers", total)
            st.metric("Cas Suspicieux", suspicious)
            st.metric("Risque Élevé", high_risk)
        
        # Download Excel
        if st.session_state.analysis_results:
            st.subheader("📊 Export Results")
            excel_data = save_to_excel(st.session_state.analysis_results)
            if excel_data:
                st.download_button(
                    label="📥 Télécharger Rapport Complet",
                    data=excel_data,
                    file_name=f"analyse_assurance_complete_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
                )
        
        # Clear results
        if st.button("🗑️ Clear All Results"):
            st.session_state.analysis_results = []
            st.rerun()
    
    # Main content
    st.header("📁 Uploader le Document")
    
    uploaded_file = st.file_uploader(
        "Choisissez un document d'assurance à analyser",
        type=[ext.replace(".", "") for ext in SUPPORTED_EXTENSIONS],
        help="Upload insurance claims, policies, or related documents"
    )
    
    if uploaded_file is not None:
        # File info
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("File Name", uploaded_file.name)
        with col2:
            st.metric("File Size", f"{len(uploaded_file.getvalue()) / 1024:.1f} KB")
        with col3:
            st.metric("File Type", uploaded_file.type)
        
        # Process button
        if st.button("🚀 Analyser le Document", type="primary"):
            if not api_status:
                st.error("❌ Service FastAPI non disponible.")
                return
            
            # Step 1: Extract content with Docling
            with st.spinner("Étape 1/3: Extraction du contenu..."):
                success, result = upload_file_to_api(uploaded_file, output_format)
            
            if not success:
                st.error(f"❌ Erreur d'extraction: {result.get('detail', 'Erreur inconnue')}")
                return
            
            st.success("✅ Contenu extrait avec succès!")
            
            # Display extracted content
            with st.expander("📝 Contenu Extrait", expanded=False):
                content = result.get("content", "")
                if output_format == "markdown":
                    st.markdown(content)
                else:
                    st.text_area("Texte Extrait", content, height=300, disabled=True)
            
            # Step 2: AI Analysis
            if enable_ai_analysis and available_models:
                with st.spinner("Étape 2/3: Analyse IA en cours..."):
                    content = result.get("content", "")
                    ai_success, analysis = analyze_with_ai(content, clients, model_preference, selected_ollama_model)
                
                if ai_success:
                    model_used = analysis.get("model_used", "Unknown")
                    st.success(f"✅ Analyse IA terminée! (Modèle: {model_used})")
                    
                    # Step 3: Enhanced analysis (fraud detection, cost estimation)
                    with st.spinner("Étape 3/3: Détection de fraude et estimation..."):
                        # Fraud detection
                        if enable_fraud_detection:
                            fraud_analysis = detect_fraud_patterns(analysis, st.session_state.analysis_results)
                            analysis['fraud_analysis'] = fraud_analysis
                        
                        # Cost and time estimation
                        if enable_cost_estimation:
                            cost_time_estimate = estimate_processing_cost_and_time(analysis)
                            analysis['cost_time_estimate'] = cost_time_estimate
                    
                    st.success("✅ Analyse complète terminée!")
                    
                    # Display results
                    st.header("🤖 Résultats de l'Analyse Complète")
                    display_analysis_results(analysis)
                    
                    # Add to session state
                    analysis_record = {
                        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                        "filename": uploaded_file.name,
                        "file_size_kb": f"{len(uploaded_file.getvalue()) / 1024:.1f}",
                        **analysis
                    }
                    st.session_state.analysis_results.append(analysis_record)
                    
                    # Show success message with summary
                    col1, col2, col3 = st.columns(3)
                    with col1:
                        st.info(f"📊 Total analysés: {len(st.session_state.analysis_results)}")
                    with col2:
                        classification = analysis.get('classification', 'simple')
                        if classification.lower() == 'suspicieux':
                            st.warning(f"⚠️ Classification: {classification.upper()}")
                        else:
                            st.info(f"📋 Classification: {classification.upper()}")
                    with col3:
                        fraud_level = analysis.get('fraud_analysis', {}).get('fraud_level', 'MINIMAL')
                        if fraud_level in ['ÉLEVÉ', 'MOYEN']:
                            st.error(f"🚨 Risque: {fraud_level}")
                        else:
                            st.success(f"✅ Risque: {fraud_level}")
                
                else:
                    st.error(f"❌ Échec de l'analyse IA: {analysis.get('error', 'Erreur inconnue')}")
                    if 'raw_response' in analysis:
                        with st.expander("Réponse IA Brute"):
                            st.text(analysis['raw_response'])
                    if 'json_error' in analysis:
                        with st.expander("Erreur JSON"):
                            st.text(analysis['json_error'])
            else:
                st.warning("ℹ️ Analyse IA désactivée - aucun modèle disponible")
    
    # Display previous results with enhanced view
    if st.session_state.analysis_results:
        st.header("📊 Historique des Analyses")
        
        # Summary cards
        col1, col2, col3, col4, col5 = st.columns(5)
        
        total_docs = len(st.session_state.analysis_results)
        simple_count = sum(1 for r in st.session_state.analysis_results 
                           if r.get('classification', '').lower() == 'simple')
        complex_count = sum(1 for r in st.session_state.analysis_results 
                            if r.get('classification', '').lower() == 'complexe')
        suspicious_count = sum(1 for r in st.session_state.analysis_results 
                               if r.get('classification', '').lower() == 'suspicieux')
        high_risk_count = sum(1 for r in st.session_state.analysis_results 
                              if r.get('fraud_analysis', {}).get('fraud_level') == 'ÉLEVÉ')
        
        with col1:
            st.metric("Total Documents", total_docs)
        with col2:
            st.metric("Cas Simples", simple_count, delta=f"{simple_count/total_docs*100:.1f}%" if total_docs > 0 else "0.0%")
        with col3:
            st.metric("Cas Complexes", complex_count, delta=f"{complex_count/total_docs*100:.1f}%" if total_docs > 0 else "0.0%")
        with col4:
            st.metric("Cas Suspicieux", suspicious_count, delta=f"{suspicious_count/total_docs*100:.1f}%" if total_docs > 0 else "0.0%")
        with col5:
            st.metric("Risque Élevé", high_risk_count, delta=f"{high_risk_count/total_docs*100:.1f}%" if total_docs > 0 else "0.0%")
        
        # Filters
        st.subheader("🔍 Filtres")
        filter_col1, filter_col2, filter_col3 = st.columns(3)
        
        with filter_col1:
            classification_filter = st.selectbox(
                "Classification",
                ["Toutes", "Simple", "Complexe", "Suspicieux"],
                index=0
            )
        
        with filter_col2:
            risk_filter = st.selectbox(
                "Niveau de Risque",
                ["Tous", "MINIMAL", "FAIBLE", "MOYEN", "ÉLEVÉ"],
                index=0
            )
        
        with filter_col3:
            amount_filter = st.selectbox(
                "Montant",
                ["Tous", "< 500k FCFA", "500k - 1M FCFA", "> 1M FCFA"],
                index=0
            )
        
        # Filter results
        filtered_results = st.session_state.analysis_results.copy()
        
        if classification_filter != "Toutes":
            filtered_results = [r for r in filtered_results 
                                if r.get('classification', '').lower() == classification_filter.lower()]
        
        if risk_filter != "Tous":
            filtered_results = [r for r in filtered_results 
                                if r.get('fraud_analysis', {}).get('fraud_level') == risk_filter]
        
        if amount_filter != "Tous":
            for result in filtered_results.copy():
                montant_str = result.get('montant', '0')
                montant_numbers = re.findall(r'[\d\s]+', montant_str.replace(',', '').replace('.', ''))
                try:
                    montant = float(''.join(montant_numbers[0].split())) if montant_numbers else 0
                    if amount_filter == "< 500k FCFA" and montant >= 500000:
                        filtered_results.remove(result)
                    elif amount_filter == "500k - 1M FCFA" and (montant < 500000 or montant > 1000000):
                        filtered_results.remove(result)
                    elif amount_filter == "> 1M FCFA" and montant <= 1000000:
                        filtered_results.remove(result)
                except:
                    pass
        
        # Display filtered results
        if filtered_results:
            st.write(f"**{len(filtered_results)} résultat(s) trouvé(s)**")
            
            # Create display DataFrame
            display_data = []
            for result in filtered_results:
                fraud_analysis = result.get('fraud_analysis', {})
                cost_estimate = result.get('cost_time_estimate', {})
                
                row = {
                    "Timestamp": result.get("timestamp"),
                    "Fichier": result.get("filename"),
                    "N° Dossier": result.get("numero_dossier"),
                    "Assuré": result.get("assure_nom"),
                    "Montant": result.get("montant"),
                    "Type": result.get("type_sinistre"),
                    "Classification": result.get("classification"),
                    "Risque Fraude": fraud_analysis.get("fraud_level", "N/A"),
                    "Score Risque": fraud_analysis.get("risk_score", 0),
                    "Coût Estimé": f"{cost_estimate.get('estimated_processing_cost', 0):,} FCFA" if cost_estimate else "N/A",
                    "Délai": f"{cost_estimate.get('estimated_processing_days', 0)} j" if cost_estimate else "N/A"
                }
                display_data.append(row)
            
            df_display = pd.DataFrame(display_data)
            
            # Style the dataframe
            def highlight_risk(row):
                colors = [''] * len(row)
                if row['Classification'] == "suspicieux":
                    colors[row.index.get_loc("Classification")] = "background-color: #ffebee"
                elif row['Classification'] == "complexe":
                    colors[row.index.get_loc("Classification")] = "background-color: #fff3e0"
                else:
                    colors[row.index.get_loc("Classification")] = "background-color: #e8f5e8"
                    
                if row['Risque Fraude'] == "ÉLEVÉ":
                    colors[row.index.get_loc("Risque Fraude")] = "background-color: #ffcdd2"
                elif row['Risque Fraude'] == "MOYEN":
                    colors[row.index.get_loc("Risque Fraude")] = "background-color: #ffe0b2"
                else:
                    colors[row.index.get_loc("Risque Fraude")] = "background-color: #c8e6c9"
                return colors
            
            st.dataframe(
                df_display.style.apply(highlight_risk, axis=1),
                use_container_width=True,
                hide_index=True
            )
            
            # Detailed view selector
            st.subheader("🔍 Vue Détaillée")
            selected_file = st.selectbox(
                "Sélectionner un dossier pour voir les détails",
                options=["Aucun"] + [r.get("filename", f"Dossier {i}") for i, r in enumerate(filtered_results)],
                index=0
            )
            
            if selected_file != "Aucun":
                selected_result = next((r for r in filtered_results if r.get("filename") == selected_file), None)
                if selected_result:
                    st.markdown("---")
                    display_analysis_results(selected_result)
        else:
            st.warning("Aucun résultat ne correspond aux filtres sélectionnés.")
        
        # Total cost and time summary
        if st.session_state.analysis_results:
            st.subheader("💰 Résumé Financier")
            total_estimated_cost = sum(r.get('cost_time_estimate', {}).get('estimated_processing_cost', 0) 
                                       for r in st.session_state.analysis_results)
            
            processing_days = [r.get('cost_time_estimate', {}).get('estimated_processing_days', 0) 
                               for r in st.session_state.analysis_results if r.get('cost_time_estimate')]
            avg_processing_days = np.mean(processing_days) if processing_days else 0

            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Coût Total Estimé", f"{total_estimated_cost:,} FCFA")
            with col2:
                st.metric("Délai Moyen", f"{avg_processing_days:.1f} jours")
            with col3:
                workload_capacity = max(1, total_docs * avg_processing_days / 30) if avg_processing_days > 0 else 0
                st.metric("Charge de Travail", f"{workload_capacity:.1f} mois")

if __name__ == "__main__":
    main()