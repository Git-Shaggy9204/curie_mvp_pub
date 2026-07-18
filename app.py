import streamlit as st
import pandas as pd
import numpy as np
import joblib
# pyrefly: ignore [missing-import]
import plotly.express as px
import base64
import os
import logging
import time

# --- CONFIGURACIÓN DEL SISTEMA DE LOGS ---
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger(__name__)

# =====================================================================
# 1. CONFIGURACIÓN DE PÁGINA E INTERFAZ PROFESIONAL
# =====================================================================
st.set_page_config(page_title="Curie | People Analytics IA", layout="wide", page_icon="Curie_Logo_Clean.png")


# ESTILOS GLOBALES AVANZADOS
st.markdown("""
    <style>
        @import url('https://fonts.googleapis.com/css2?family=Material+Symbols+Outlined:opsz,wght,FILL,GRAD@24,400,0,0');
        
        .icon-md {
            font-family: 'Material Symbols Outlined';
            vertical-align: middle;
            margin-right: 6px;
            font-size: 1.15em;
            display: inline-block;
            position: relative;
            top: -2px;
        }

        .stApp {
            background-color: #0f1115 !important;
            background-image: radial-gradient(#22272e 1.5px, transparent 1.5px) !important;
            background-size: 24px 24px !important;
        }
        input[type="password"]::-ms-reveal, input[type="password"]::-ms-clear { display: none !important; }
        [data-testid="stFormSubmitHint"] { display: none !important; }

        div.stButton > button[kind="primary"], div[data-testid="stFormSubmitButton"] > button {
            background-color: #7C3AED !important;
            border-color: #7C3AED !important;
            color: #ffffff !important;
            font-weight: 600 !important;
            border-radius: 8px !important;
            height: 3.2rem !important;
            transition: all 0.2s ease-in-out;
        }
        div.stButton > button[kind="primary"]:hover, div[data-testid="stFormSubmitButton"] > button:hover {
            background-color: #6D28D9 !important;
            border-color: #6D28D9 !important;
            box-shadow: 0 4px 14px rgba(124, 58, 237, 0.4) !important;
        }
        
        div[data-testid="stVerticalBlockBorderWrapper"] > div {
            background-color: #16191f !important;
            border-color: #22272e !important;
            border-radius: 12px !important;
        }
        
        h1, h2, h3, h4, h5, h6, p, label, .stMarkdown { color: #f8fafc !important; }
        
        [data-testid="stMetricLabel"] * {
            white-space: pre-wrap !important;
            word-break: break-word !important;
            overflow: visible !important;
            text-overflow: clip !important;
            line-height: 1.2 !important;
        }
        
        div[data-testid="stMetricValue"] { font-size: 26px; font-weight: 700; color: #a78bfa !important; }
        .stTabs [aria-selected="true"] { color: #a78bfa !important; }
        /* 1. Ajuste para destapar el mensaje de carga superior */
        header[data-testid="stHeader"] { background-color: transparent !important; }
        .block-container { padding-top: 3.5rem; padding-bottom: 1.5rem; }

        /* 2. Ajuste para que las pestañas fluyan y no se recorten */
        .stTabs [data-baseweb="tab-list"] { height: auto !important; }
        .stTabs [data-baseweb="tab"] { 
            font-size: 16px; 
            font-weight: 600; 
            height: auto !important; 
            min-height: 3.5rem;
            padding-top: 0.8rem !important;
            padding-bottom: 0.8rem !important;
            color: #94a3b8 !important; 
        }
    </style>
""", unsafe_allow_html=True)

CARPETA_IA = "."
LOGO_PATH = "Curie_Logo_Clean.png"

MAP_AREAS = {1: "Operaciones", 2: "Ventas", 3: "Tecnología", 4: "RRHH", 5: "Finanzas"}
MAP_CURSOS = {
    1: "Herramientas Ofimáticas Avanzadas", 2: "Analítica de Datos y Programación",
    3: "Técnicas de Ventas y Negociación", 4: "Metodologías Ágiles",
    5: "Liderazgo y Gestión de Equipos", 6: "Comunicación Efectiva y Feedback",
    7: "Gestión Financiera para No Financieros", 8: "Productividad y Gestión del Tiempo"
}

MAPEO_COLUMNAS_ETL = {
    "ID": "id_empleado",
    "Nombre Completo": "nombre",
    "Edad (Años)": "edad",
    "Meses en la Empresa": "antiguedad_meses",
    "Nivel Educativo": "nivel_educativo",
    "Area Actual del Empleado": "area_actual",
    "Jerarquia del Empleado": "jerarquia",
    "Desempeño Actual": "performance_actual",
    "Habilidades de Comunicacion": "soft_comunicacion",
    "Habilidades de Liderazgo": "soft_liderazgo",
    "Habilidades Resolviendo Conflictos": "soft_resolucion_conf",
    "Adaptabilidad": "soft_adaptabilidad",
    "Habilidades Analiticas": "hard_analitica",
    "Habilidades Comerciales": "hard_comercial",
    "Habilidades Tecnologicas": "hard_tecnologica"
}

# =====================================================================
# 2. FUNCIONES AUXILIARES (UI Y MODELOS)
# =====================================================================
def ui_alerta_error(texto):
    st.markdown(f"<div style='background-color: rgba(239, 68, 68, 0.1); border-left: 4px solid #ef4444; padding: 1rem; border-radius: 0.25rem; margin-bottom: 1rem; color: #f8fafc;'><span class='icon-md' style='color:#ef4444;'>error</span> {texto}</div>", unsafe_allow_html=True)

def ui_alerta_warning(texto, icono="warning"):
    st.markdown(f"<div style='background-color: rgba(234, 179, 8, 0.1); border-left: 4px solid #eab308; padding: 1rem; border-radius: 0.25rem; margin-bottom: 1rem; color: #f8fafc;'><span class='icon-md' style='color:#eab308;'>{icono}</span> {texto}</div>", unsafe_allow_html=True)

def ui_alerta_info(texto, icono="info"):
    st.markdown(f"<div style='background-color: rgba(59, 130, 246, 0.1); border-left: 4px solid #3b82f6; padding: 1rem; border-radius: 0.25rem; margin-bottom: 1rem; color: #f8fafc;'><span class='icon-md' style='color:#3b82f6;'>{icono}</span> {texto}</div>", unsafe_allow_html=True)

@st.cache_resource
def cargar_ecosistema_ia():
    scaler_A = joblib.load(f"{CARPETA_IA}/scaler_perfiles.pkl")
    red1_potencial = joblib.load(f"{CARPETA_IA}/red1_potencial_model.pkl")
    red2_area = joblib.load(f"{CARPETA_IA}/red2_area_model.pkl")
    scaler_B = joblib.load(f"{CARPETA_IA}/scaler_capacitaciones.pkl")
    red3_recomendador = joblib.load(f"{CARPETA_IA}/red3_recomendador_model.pkl")
    return scaler_A, red1_potencial, red2_area, scaler_B, red3_recomendador

try:
    scaler_A, red1_potencial, red2_area, scaler_B, red3_recomendador = cargar_ecosistema_ia()
    modelos_listos = True
except Exception as e:
    modelos_listos = False
    error_carga = e

def mostrar_logo_circular(ruta_imagen, tamaño_px):
    try:
        with open(ruta_imagen, "rb") as image_file:
            img_b64 = base64.b64encode(image_file.read()).decode()
        html_logo = f"""
        <div style="display: flex; justify-content: center; align-items: center; 
                    background-color: #959595; border-radius: 50%; 
                    width: {tamaño_px}px; height: {tamaño_px}px; 
                    margin: 0 auto; padding: 0px; overflow: hidden;
                    box-shadow: 0 4px 15px rgba(0,0,0,0.5);">
            <img src="data:image/png;base64,{img_b64}" style="width: 100%; height: 100%; object-fit: cover;">
        </div>
        """
        st.markdown(html_logo, unsafe_allow_html=True)
    except Exception:
        st.markdown(f"<h1 style='text-align: center; font-size: {tamaño_px//2}px; margin-bottom: 0px;'><span class='icon-md' style='font-size: 1.5em;'>science</span></h1>", unsafe_allow_html=True)

# =====================================================================
# 3. CONTROLADOR DE ESTADO DE NAVEGACIÓN
# =====================================================================
if 'paso_actual' not in st.session_state:
    st.session_state['paso_actual'] = 'LOGIN'
if 'df_sistema' not in st.session_state:
    st.session_state['df_sistema'] = None
    st.session_state['matriz_probas'] = None
    st.session_state['matriz_deltas'] = None

def cerrar_sesion():
    st.session_state['paso_actual'] = 'LOGIN'
    st.session_state['df_sistema'] = None
    st.session_state['matriz_probas'] = None
    st.session_state['matriz_deltas'] = None
    st.rerun()

# =====================================================================
# PÁGINA 1: PANTALLA DE LOGIN
# =====================================================================
if st.session_state['paso_actual'] == 'LOGIN':
    _, col_login, _ = st.columns([1, 1.2, 1])
    with col_login:
        st.markdown("<br><br>", unsafe_allow_html=True)
        with st.container():
            if os.path.exists(LOGO_PATH):
                mostrar_logo_circular(LOGO_PATH, tamaño_px=150) 
            else:
                st.markdown("<h1 style='text-align: center; font-size: 60px; margin-bottom: 0px;'><span class='icon-md' style='font-size: 1em;'>biotech</span></h1>", unsafe_allow_html=True)
                
            st.markdown("<h1 style='text-align: center; margin-top: 15px; font-weight: 800; letter-spacing: -1px;'>Curie</h1>", unsafe_allow_html=True)
            st.markdown("<p style='text-align: center; color: #94a3b8; margin-top: -10px; font-size: 15px;'>Plataforma Inteligente de Optimización y Diagnóstico de Talento</p>", unsafe_allow_html=True)
        
        st.markdown("<br>", unsafe_allow_html=True)
        with st.form(key="form_acceso_curie", border=True):
            st.markdown("<h4 style='margin-top: 0px; text-align: center;'><span class='icon-md'>lock</span> Acceso Autorizado</h4><br>", unsafe_allow_html=True)
            password_input = st.text_input("Credencial de Acceso:", type="password", placeholder="••••••••••••")
            st.markdown("<br>", unsafe_allow_html=True)
            submit_login = st.form_submit_button("Ingresar al Sistema Central", use_container_width=True, type="primary")
            if submit_login:
                if password_input == "DemoUCB2026":
                    st.session_state['paso_actual'] = 'CARGA'
                    st.rerun()
                else:
                    ui_alerta_error("<b>Credencial incorrecta.</b> Verifique sus permisos de acceso.")

    _, col_guia, _ = st.columns([0.15, 2.7, 0.15])
    with col_guia:
        st.markdown("<br><br><p style='text-align: center; color: #64748b; font-size: 13px; font-weight: 700; letter-spacing: 1.5px; text-transform: uppercase;'><span class='icon-md'>map</span> Guía Rápida de Operación en 3 Pasos</p>", unsafe_allow_html=True)
        g1, arr1, g2, arr2, g3 = st.columns([1, 0.15, 1, 0.15, 1])
        with g1:
            with st.container(border=True):
                st.markdown("<div style='padding: 0.6rem 0.2rem;'><h3 style='color: #7C3AED; margin-top:0px; margin-bottom:8px; font-size: 20px;'><span class='icon-md'>key</span> 01. Autenticación</h3><p style='color: #94a3b8; font-size: 13.5px; margin-bottom:0px; line-height: 1.45;'>Introduce la clave institucional asignada para desbloquear el motor de inferencia de Curie.</p></div>", unsafe_allow_html=True)
        with arr1:
            st.markdown("<div style='display: flex; justify-content: center; align-items: center; height: 125px;'><span style='color: #475569; font-size: 32px; font-weight: 400;'>→</span></div>", unsafe_allow_html=True)
        with g2:
            with st.container(border=True):
                st.markdown("<div style='padding: 0.6rem 0.2rem;'><h3 style='color: #7C3AED; margin-top:0px; margin-bottom:8px; font-size: 20px;'><span class='icon-md'>upload_file</span> 02. Ingesta CSV</h3><p style='color: #94a3b8; font-size: 13.5px; margin-bottom:0px; line-height: 1.45;'>Sube tu archivo de personal. El validador Anti-GIGO auditará la limpieza de las variables.</p></div>", unsafe_allow_html=True)
        with arr2:
            st.markdown("<div style='display: flex; justify-content: center; align-items: center; height: 125px;'><span style='color: #475569; font-size: 32px; font-weight: 400;'>→</span></div>", unsafe_allow_html=True)
        with g3:
            with st.container(border=True):
                st.markdown("<div style='padding: 0.6rem 0.2rem;'><h3 style='color: #7C3AED; margin-top:0px; margin-bottom:8px; font-size: 20px;'><span class='icon-md'>insights</span> 03. Análisis & Acción</h3><p style='color: #94a3b8; font-size: 13.5px; margin-bottom:0px; line-height: 1.45;'>Explora el dictamen de las redes neuronales, reubica perfiles y simula el impacto en el KPI.</p></div>", unsafe_allow_html=True)
        st.markdown("<br>" * 3, unsafe_allow_html=True)
        ui_alerta_warning("<b>Arquitectura Stateless (Privacy by Design):</b> Esta plataforma opera bajo estrictos protocolos de privacidad. Toda la información de nómina ingresada es procesada exclusivamente en la memoria RAM volátil del servidor.", icono="security")

# =====================================================================
# PÁGINA 2: INGESTA DE DATOS Y FLUJO ETL
# =====================================================================
elif st.session_state['paso_actual'] == 'CARGA':
    
    totales_esperadas_gerente = list(MAPEO_COLUMNAS_ETL.keys())
    columnas_features_ia = ['edad', 'antiguedad_meses', 'nivel_educativo', 'area_actual', 'jerarquia', 'performance_actual', 'soft_comunicacion', 'soft_liderazgo', 'soft_resolucion_conf', 'soft_adaptabilidad', 'hard_analitica', 'hard_comercial', 'hard_tecnologica']
    
    _, col_centro, _ = st.columns([1, 2, 1])
    with col_centro:
        st.markdown("<br>", unsafe_allow_html=True)
        st.markdown("<h2 style='text-align: center;'><span class='icon-md' style='font-size: 1.3em;'>folder_open</span> Ingesta de Datos de Personal</h2>", unsafe_allow_html=True)
        st.markdown("<p style='text-align: center; color: #94a3b8; margin-bottom: 2rem;'>Cargue la matriz de evaluación para iniciar el motor algorítmico.</p>", unsafe_allow_html=True)
        
        with st.container(border=True):
            st.markdown("<h4 style='color: #a78bfa;'><span class='icon-md'>upload</span> Paso 1: Carga de Datos Maestro</h4>", unsafe_allow_html=True)
            archivo_subido = st.file_uploader("Formato soportado estrictamente: .csv (UTF-8)", type=["csv"])

    archivo_valido = False
    error_tipo = None
    df_usuario = None
    columnas_detectadas = []

    if archivo_subido is not None:
        try:
            df_crudo = pd.read_csv(archivo_subido, encoding="utf-8")
            columnas_detectadas = list(df_crudo.columns)
            
            if "Nombre Completo" in df_crudo.columns:
                df_crudo = df_crudo.dropna(subset=['Nombre Completo'])
            
            if not all(col in df_crudo.columns for col in totales_esperadas_gerente): 
                error_tipo = "estructura"
            else:
                df_usuario = df_crudo.rename(columns=MAPEO_COLUMNAS_ETL)
                
                map_educacion = {"Bachiller": 0, "Técnico": 1, "Licenciatura": 2, "Diplomado": 3, "Maestría": 4}
                map_area = {"Operaciones": 1, "Ventas": 2, "Tecnología": 3, "RRHH": 4, "Finanzas": 5}
                map_jerarquia = {"Junior": 1, "Mid": 2, "Senior": 3, "Gerente": 4}
                
                df_usuario['nivel_educativo'] = df_usuario['nivel_educativo'].map(map_educacion)
                df_usuario['area_actual'] = df_usuario['area_actual'].map(map_area)
                df_usuario['jerarquia'] = df_usuario['jerarquia'].map(map_jerarquia)
                
                if df_usuario[columnas_features_ia].isnull().values.any(): 
                    error_tipo = "nulos"
                elif not modelos_listos: 
                    error_tipo = "modelos"
                else: 
                    df_usuario[columnas_features_ia] = df_usuario[columnas_features_ia].astype(int)
                    archivo_valido = True
        except Exception as e:
            error_tipo = f"lectura: {e}"

    with st.sidebar:
        if os.path.exists(LOGO_PATH):
            mostrar_logo_circular(LOGO_PATH, tamaño_px=100) 
        else:
            st.markdown("<h1 style='text-align: center; margin-bottom: 0px;'><span class='icon-md' style='font-size: 1em;'>biotech</span></h1>", unsafe_allow_html=True)
            
        st.markdown("<h3 style='text-align: center; margin-top: 5px; font-weight: 800;'>Curie</h3>", unsafe_allow_html=True)
        st.divider()
        st.markdown("### <span class='icon-md'>track_changes</span> Seguimiento de Proceso", unsafe_allow_html=True)
        
        if archivo_subido is None:
            st.markdown("<span class='icon-md' style='color: #22c55e;'>check_circle</span> **Autenticación:** <span style='color: #22c55e;'>Aprobada</span>", unsafe_allow_html=True)
            st.markdown("<span class='icon-md' style='color: #eab308;'>hourglass_empty</span> **Ingesta de Datos:** <i style='color: #eab308;'>Esperando...</i>", unsafe_allow_html=True)
            st.markdown("<span class='icon-md' style='color: #eab308;'>radio_button_unchecked</span> **Inferencia IA:** <span style='color: #eab308;'>Pendiente</span>", unsafe_allow_html=True)
        elif not archivo_valido:
            st.markdown("<span class='icon-md' style='color: #22c55e;'>check_circle</span> **Autenticación:** <span style='color: #22c55e;'>Aprobada</span>", unsafe_allow_html=True)
            st.markdown("<span class='icon-md' style='color: #ef4444;'>cancel</span> **Ingesta de Datos:** <i style='color: #ef4444;'>Incorrecto</i>", unsafe_allow_html=True)
            st.markdown("<span class='icon-md' style='color: #ef4444;'>block</span> **Inferencia IA:** <span style='color: #ef4444;'>Bloqueada</span>", unsafe_allow_html=True)
        else:
            st.markdown("<span class='icon-md' style='color: #22c55e;'>check_circle</span> **Autenticación:** <span style='color: #22c55e;'>Aprobada</span>", unsafe_allow_html=True)
            st.markdown("<span class='icon-md' style='color: #22c55e;'>check_circle</span> **Ingesta de Datos:** <span style='color: #22c55e;'>Completada</span>", unsafe_allow_html=True)
            st.markdown("<span class='icon-md' style='color: #eab308;'>hourglass_empty</span> **Inferencia IA:** <i style='color: #eab308;'>Listo para ejecutar</i>", unsafe_allow_html=True)
            
        st.divider()
        ui_alerta_info("<b>Nota sobre Curie AI</b><br>Plataforma de apoyo estratégico basada en IA probabilística. Las predicciones no son verdades absolutas. <br><br>La decisión final y las acciones sobre el talento son responsabilidad exclusiva de la gerencia.", icono="info")        
        if st.button("Cancelar y Salir", use_container_width=True):
            cerrar_sesion()

    if archivo_subido is not None:
        with col_centro:
            if not archivo_valido:
                logger.warning(f"🚨 [LOG ALERT] CSV Rechazado por Anti-GIGO. Motivo: {error_tipo}")
                if error_tipo == "estructura":
                    ui_alerta_error("<b>Error Crítico de Estructura:</b> Las columnas de su CSV no coinciden con la plantilla gerencial oficial.")
                    ui_alerta_warning(f"<b>Columnas detectadas en su archivo ({len(columnas_detectadas)}):</b><br><br><code>{', '.join(columnas_detectadas)}</code>", icono="description")
                    ui_alerta_info(f"<b>Columnas estrictamente esperadas ({len(totales_esperadas_gerente)}):</b><br><br><code>{', '.join(totales_esperadas_gerente)}</code> <br><br><i>Por favor, corrija los nombres exactos y vuelva a subir el archivo.</i>", icono="fact_check")
                elif error_tipo == "nulos": 
                    ui_alerta_error("<b>Error de Integridad Categórica:</b> Existen celdas vacías o variables que no pudieron ser traducidas (ej: un área o nivel educativo escrito incorrectamente).")
                elif error_tipo == "modelos": 
                    ui_alerta_error(f"<b>Fallo en Modelos IA:</b> {error_carga}")
                elif "lectura" in error_tipo:
                    ui_alerta_error("<b>Error de Decodificación:</b> Asegúrese de que el archivo es un CSV puro separado por comas.")
            else:
                st.markdown("<br>", unsafe_allow_html=True)
                m1, m2, m3 = st.columns(3)
                m1.metric(label="Estado del Archivo", value="Válido")
                m2.metric(label="Empleados Detectados", value=f"{len(df_usuario)}")
                m3.metric(label="Módulos de IA", value="Listos")
                
                st.markdown("<br>", unsafe_allow_html=True)
                if st.button("Ejecutar Análisis Predictivo Avanzado", use_container_width=True, type="primary"):
                    ui_alerta_info("Inicializando tensores matemáticos en memoria...", icono="memory")
                    
                    # ---> NUEVO: INICIAR CRONÓMETRO <---
                    inicio_inferencia = time.time()
                    
                    X_puro = df_usuario[columnas_features_ia]
                    X_scaled_A = scaler_A.transform(X_puro)
                    
                    preds_potencial = np.clip(red1_potencial.predict(X_scaled_A), 0.00, 1.00)
                    probas_area = red2_area.predict_proba(X_scaled_A)
                    preds_area_num = red2_area.predict(X_scaled_A)
                    
                    n_empleados = len(df_usuario)
                    matriz_deltas = np.zeros((n_empleados, 8))
                    
                    for id_curso in range(1, 9):
                        df_escenario = pd.DataFrame({
                            'jerarquia_momento': df_usuario['jerarquia'],
                            'area_momento': df_usuario['area_actual'],
                            'curso_tomado': id_curso,
                            'performance_pre': df_usuario['performance_actual']
                        })
                        X_scaled_B = scaler_B.transform(df_escenario)
                        matriz_deltas[:, id_curso - 1] = red3_recomendador.predict(X_scaled_B)
                    
                    mejor_curso_idx = np.argmax(matriz_deltas, axis=1) + 1
                    
                    # ---> NUEVO: DETENER CRONÓMETRO Y REGISTRAR LOG <---
                    fin_inferencia = time.time()
                    tiempo_total = round(fin_inferencia - inicio_inferencia, 4)
                    logger.info(f"⏱️ [LOG] Inferencia completada en {tiempo_total} segundos para {n_empleados} empleados.")

                    df_resultados = df_usuario.copy()
                    df_resultados['potencial_score'] = preds_potencial
                    df_resultados['area_ganadora_txt'] = pd.Series(preds_area_num).map(MAP_AREAS)
                    df_resultados['curso_ganador_txt'] = pd.Series(mejor_curso_idx).map(MAP_CURSOS)
                    
                    st.session_state['df_sistema'] = df_resultados
                    st.session_state['matriz_probas'] = probas_area
                    st.session_state['matriz_deltas'] = matriz_deltas
                    st.session_state['paso_actual'] = 'DASHBOARD'
                    st.rerun()

# =====================================================================
# PÁGINA 3: DASHBOARD CENTRAL MULTIPESTAÑA
# =====================================================================
elif st.session_state['paso_actual'] == 'DASHBOARD':
    with st.sidebar:
        if os.path.exists(LOGO_PATH):
            mostrar_logo_circular(LOGO_PATH, tamaño_px=100) 
        else:
            st.markdown("<h1 style='text-align: center; margin-bottom: 0px;'><span class='icon-md' style='font-size: 1em;'>biotech</span></h1>", unsafe_allow_html=True)
            
        st.markdown("<h3 style='text-align: center; margin-top: 5px; font-weight: 800;'>Curie</h3>", unsafe_allow_html=True)
        st.divider()
        st.markdown("### <span class='icon-md'>track_changes</span> Seguimiento de Proceso", unsafe_allow_html=True)
        st.markdown("<span class='icon-md' style='color: #22c55e;'>check_circle</span> **Autenticación:** <span style='color: #22c55e;'>Aprobada</span>", unsafe_allow_html=True)
        st.markdown("<span class='icon-md' style='color: #22c55e;'>check_circle</span> **Ingesta de Datos:** <span style='color: #22c55e;'>Completada</span>", unsafe_allow_html=True)
        st.markdown("<span class='icon-md' style='color: #22c55e;'>check_circle</span> **Inferencia IA:** <span style='color: #22c55e;'>Finalizada</span>", unsafe_allow_html=True)
        st.divider()
        ui_alerta_info("<b>Nota sobre Curie AI</b><br>Plataforma de apoyo estratégico basada en IA probabilística. Las predicciones no son verdades absolutas. <br><br>La decisión final y las acciones sobre el talento son responsabilidad exclusiva de la gerencia.", icono="info")        
        if st.button("Cambiar Planilla", use_container_width=True):
            st.session_state['paso_actual'] = 'CARGA'
            st.session_state['df_sistema'] = None
            st.session_state['matriz_probas'] = None
            st.session_state['matriz_deltas'] = None
            st.rerun()
            
        st.markdown("<br>", unsafe_allow_html=True)
        if st.button("Cerrar Sesión", use_container_width=True):
            cerrar_sesion()

    df_rep = st.session_state['df_sistema']
    m_probas = st.session_state['matriz_probas']
    m_deltas = st.session_state['matriz_deltas']
    
    def theme_plotly(fig):
        fig.update_layout(template="plotly_dark", paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)')
        return fig

    tab_global, tab_individual, tab_cruda = st.tabs([
        "Cuadro de Mando Corporativo", 
        "Consultor y Simulador de Empleado", 
        "Reporte de Datos Consolidado"
    ])
    
    with tab_global:
        st.markdown("<br><h2>Diagnóstico Macrodireccional de la Empresa</h2>", unsafe_allow_html=True)
        
        # --- AJUSTE DE DISEÑO PARA EL TEXTO LARGO DEL ROI ---
        k1, k2 = st.columns(2)
        with k1: 
            st.metric("Índice de Potencial Promedio", f"{(df_rep['potencial_score'].mean()*100):.1f}%")
        with k2: 
            st.metric("Departamento de Máxima Reubicación", df_rep['area_ganadora_txt'].value_counts().index[0])
            
        st.markdown("<br>", unsafe_allow_html=True)
        st.metric("Programa Formativo con Mayor ROI", df_rep['curso_ganador_txt'].value_counts().index[0])
        # ----------------------------------------------------
            
        st.markdown("<hr style='border-color: #22272e;'>", unsafe_allow_html=True)
        
        g1, g2 = st.columns(2)
        with g1:
            st.markdown("#### <span class='icon-md'>account_tree</span> Reubicación Recomendada por Criterio de Idoneidad (IA)", unsafe_allow_html=True)
            df_g1 = df_rep['area_ganadora_txt'].value_counts().reset_index()
            fig_g1 = px.bar(df_g1, x='area_ganadora_txt', y='count', labels={'area_ganadora_txt': 'Área Destino', 'count': 'N° Empleados'}, color_discrete_sequence=["#7C3AED"])
            st.plotly_chart(theme_plotly(fig_g1), use_container_width=True)
            
            # --- NUEVO: ESTILOS CSS PARA EXPANDERS DE LA COLUMNA 1 (Color Púrpura Curie) ---
            st.markdown("""
                <style>
                    div[data-testid="column"]:nth-of-type(1) div[data-testid="stExpander"] {
                        border-left: 4px solid #7C3AED !important;
                        background-color: rgba(124, 58, 237, 0.08) !important;
                        border-radius: 4px !important;
                    }
                    div[data-testid="column"]:nth-of-type(1) div[data-testid="stExpander"] summary * {
                        color: #a78bfa !important; /* Tono lila claro para asegurar buena legibilidad */
                        font-weight: 600 !important;
                    }
                </style>
            """, unsafe_allow_html=True)

            st.markdown("<p style='color: #94a3b8; font-size: 14px; margin-top: -15px;'>Directorio de talento a reubicar por área:</p>", unsafe_allow_html=True)

            # Extraemos las áreas ordenadas de mayor a menor (para que coincida con el orden de las barras en el gráfico)
            areas_ordenadas = df_g1['area_ganadora_txt'].tolist()

            # --- LÓGICA DE DIRECTORIO PAGINADO ---
            for area in areas_ordenadas:
                empleados_en_area = df_rep[df_rep['area_ganadora_txt'] == area]['nombre'].tolist()
                
                with st.expander(f"{area} ({len(empleados_en_area)})"):
                    if empleados_en_area:
                        tamano_bloque = 10
                        # Fragmentamos la lista en bloques de 10
                        chunks = [empleados_en_area[i:i + tamano_bloque] for i in range(0, len(empleados_en_area), tamano_bloque)]
                        labels_pestañas = [f"{i*tamano_bloque + 1} - {min((i+1)*tamano_bloque, len(empleados_en_area))}" for i in range(len(chunks))]
                        
                        # Creamos las sub-pestañas de navegación
                        sub_tabs = st.tabs(labels_pestañas)
                        for idx_chunk, chunk in enumerate(chunks):
                            with sub_tabs[idx_chunk]:
                                for emp in chunk:
                                    st.markdown(f"• {emp}")
                    else:
                        st.markdown("<span style='color: #64748b; font-size: 14.5px;'><i>Ningún colaborador recomendado para esta área.</i></span>", unsafe_allow_html=True)
                        
        with g2:
            st.markdown("#### <span class='icon-md'>donut_large</span> Distribución Organizacional por Niveles de Potencial", unsafe_allow_html=True)
            df_rep['rango'] = pd.cut(df_rep['potencial_score'], bins=[0, 0.4, 0.7, 1.0], labels=['Soporte Académico', 'Liderazgo en Desarrollo', 'Alto Potencial'])
            df_g2 = df_rep['rango'].value_counts().reset_index()
            fig_g2 = px.pie(df_g2, names='rango', values='count', color_discrete_sequence=["#334155", "#8b5cf6", "#c4b5fd"], hole=0.3)
            st.plotly_chart(theme_plotly(fig_g2), use_container_width=True)
            
            # --- CORRECCIÓN INTEGRAL DE COLORES PARA LOS EXPANDERS (Sincronizados con el Gráfico) ---
            st.markdown("""
                <style>
                    /* ==========================================
                       1er Expander: Alto Potencial (Morado)
                       ========================================== */
                    /* Fondo y borde izquierdo del contenedor */
                    div[data-testid="column"]:nth-of-type(2) div[data-testid="element-container"]:nth-of-type(4) div[data-testid="stExpander"] {
                        border-left: 4px solid #8b5cf6 !important;
                        background-color: rgba(139, 92, 246, 0.08) !important;
                        border-radius: 4px !important;
                    }
                    /* Color del texto del encabezado e icono de flecha */
                    div[data-testid="column"]:nth-of-type(2) div[data-testid="element-container"]:nth-of-type(4) div[data-testid="stExpander"] summary * {
                        color: #8b5cf6 !important;
                        font-weight: 600 !important;
                    }

                    /* ==========================================
                       2do Expander: Liderazgo en Desarrollo (Lila)
                       ========================================== */
                    div[data-testid="column"]:nth-of-type(2) div[data-testid="element-container"]:nth-of-type(5) div[data-testid="stExpander"] {
                        border-left: 4px solid #c4b5fd !important;
                        background-color: rgba(196, 181, 253, 0.08) !important;
                        border-radius: 4px !important;
                    }
                    div[data-testid="column"]:nth-of-type(2) div[data-testid="element-container"]:nth-of-type(5) div[data-testid="stExpander"] summary * {
                        color: #c4b5fd !important;
                        font-weight: 600 !important;
                    }

                    /* ==========================================
                       3er Expander: Soporte Académico (Gris)
                       ========================================== */
                    div[data-testid="column"]:nth-of-type(2) div[data-testid="element-container"]:nth-of-type(6) div[data-testid="stExpander"] {
                        border-left: 4px solid #475569 !important;
                        background-color: rgba(71, 85, 105, 0.15) !important;
                        border-radius: 4px !important;
                    }
                    div[data-testid="column"]:nth-of-type(2) div[data-testid="element-container"]:nth-of-type(6) div[data-testid="stExpander"] summary * {
                        color: #94a3b8 !important;
                        font-weight: 600 !important;
                    }
                </style>
            """, unsafe_allow_html=True)

            st.markdown("<p style='color: #94a3b8; font-size: 14px; margin-top: -15px;'>Directorio de colaboradores por nivel:</p>", unsafe_allow_html=True)
            
            # --- NUEVO: LOGICA DE PAGINACIÓN VERTICAL EN BLOQUES DE 10 ---
            niveles_ordenados = ['Alto Potencial', 'Liderazgo en Desarrollo', 'Soporte Académico']
            for nivel in niveles_ordenados:
                empleados_en_nivel = df_rep[df_rep['rango'] == nivel]['nombre'].tolist()
                
                with st.expander(f"{nivel} ({len(empleados_en_nivel)})"):
                    if empleados_en_nivel:
                        tamano_bloque = 10
                        # Fragmentamos la lista en sub-listas de máximo 10 integrantes
                        chunks = [empleados_en_nivel[i:i + tamano_bloque] for i in range(0, len(empleados_en_nivel), tamano_bloque)]
                        labels_pestañas = [f"{i*tamano_bloque + 1} - {min((i+1)*tamano_bloque, len(empleados_en_nivel))}" for i in range(len(chunks))]
                        
                        # Creamos sub-pestañas de navegación interna
                        sub_tabs = st.tabs(labels_pestañas)
                        for idx_chunk, chunk in enumerate(chunks):
                            with sub_tabs[idx_chunk]:
                                # Renderizado en formato de lista vertical pulcra
                                for emp in chunk:
                                    st.markdown(f"• {emp}")
                    else:
                        st.markdown("<span style='color: #64748b; font-size: 14.5px;'><i>Ningún colaborador detectado en este nivel.</i></span>", unsafe_allow_html=True)

    with tab_individual:
        # pyrefly: ignore [missing-import]
        import plotly.graph_objects as go
        
        st.markdown("<br><h2>Diagnóstico Clínico Individual del Colaborador</h2>", unsafe_allow_html=True)
        
        df_rep['selector_txt'] = df_rep['id_empleado'].astype(str) + " - " + df_rep['nombre']
        st.markdown("#### <span class='icon-md'>search</span> Motor de Búsqueda Predictivo", unsafe_allow_html=True)
        busqueda_input = st.text_input("Escriba el nombre o ID del empleado para filtrar la lista:", placeholder="Ej: Juan o EMP-045...")
        
        if busqueda_input:
            opciones_filtradas = df_rep[df_rep['selector_txt'].str.contains(busqueda_input, case=False)]['selector_txt'].tolist()
            if not opciones_filtradas:
                ui_alerta_warning("No se encontraron colaboradores que coincidan con la búsqueda.")
                opciones_filtradas = df_rep['selector_txt'].tolist()
        else:
            opciones_filtradas = df_rep['selector_txt'].tolist()

        colaborador_sel = st.selectbox("Seleccione el colaborador final de la lista filtrada:", opciones_filtradas)
        
        if colaborador_sel:
            idx_empleado = df_rep[df_rep['selector_txt'] == colaborador_sel].index[0]
            row_emp = df_rep.loc[idx_empleado]
            
            st.markdown(f"### <span class='icon-md'>badge</span> Expediente de Rendimiento Técnico: {row_emp['nombre']}", unsafe_allow_html=True)
            
            # --- 1. TARJETAS DE ESTADO ---
            c_info1, c_info2 = st.columns(2)
            with c_info1:
                with st.container(border=True):
                    st.write("**Datos del Puesto Actual**")
                    map_areas_inv = {1: "Operaciones", 2: "Ventas", 3: "Tecnología", 4: "RRHH", 5: "Finanzas"}
                    st.write(f"• Área Operativa Actual: `{map_areas_inv[int(row_emp['area_actual'])]}`")
                    st.write(f"• Nivel Jerárquico Actual: Nivel {int(row_emp['jerarquia'])}")
                    st.write(f"• Desempeño Evaluado: {int(row_emp['performance_actual'])} / 5")
            with c_info2:
                with st.container(border=True):
                    st.write("**Predicciones del Sistema IA**")
                    st.write(f"• Score de Potencial Proyectado: **{int(row_emp['potencial_score']*100)}%**")
                    st.write(f"• Recomendación de Área Óptima: `{row_emp['area_ganadora_txt']}`")
                    st.write(f"• Plan de Máximo Impacto Directo: `{row_emp['curso_ganador_txt']}`")

            st.markdown("<hr style='border-color: #22272e;'>", unsafe_allow_html=True)
            
            # --- 2. GRÁFICOS DE BARRAS BASE ---
            g_ind1, g_ind2 = st.columns(2)
            with g_ind1:
                st.markdown("#### <span class='icon-md'>explore</span> Idoneidad Vocacional del Empleado (%)", unsafe_allow_html=True)
                probas_empleador = m_probas[idx_empleado] * 100
                df_probas_emp = pd.DataFrame({'Área': list(MAP_AREAS.values()), 'Compatibilidad (%)': probas_empleador}).sort_values(by='Compatibilidad (%)', ascending=True)
                fig_proba = px.bar(df_probas_emp, x='Compatibilidad (%)', y='Área', orientation='h', color='Compatibilidad (%)', color_continuous_scale="Purples")
                fig_proba.update_layout(coloraxis_showscale=False, height=280, margin=dict(l=10, r=10, t=10, b=10))
                st.plotly_chart(theme_plotly(fig_proba), use_container_width=True)
                
            with g_ind2:
                st.markdown("#### <span class='icon-md'>trending_up</span> Proyección de Crecimiento por Competencia", unsafe_allow_html=True)
                deltas_empleado = m_deltas[idx_empleado]
                df_deltas_emp = pd.DataFrame({'Competencia Objetivo': list(MAP_CURSOS.values()), 'Incremento KPI Proyectado': deltas_empleado}).sort_values(by='Incremento KPI Proyectado', ascending=True)
                fig_delta = px.bar(df_deltas_emp, x='Incremento KPI Proyectado', y='Competencia Objetivo', orientation='h', color_discrete_sequence=["#7C3AED"])
                fig_delta.update_layout(height=280, margin=dict(l=10, r=10, t=10, b=10))
                st.plotly_chart(theme_plotly(fig_delta), use_container_width=True)

            # --- 3. MOTOR DE ANÁLISIS DE ESCENARIOS (WHAT-IF) ---
            st.markdown("<hr style='border-color: #22272e;'>", unsafe_allow_html=True)
            st.markdown("#### <span class='icon-md'>model_training</span> Motor de Análisis de Escenarios (What-If)", unsafe_allow_html=True)
            st.markdown("<p style='color: #94a3b8;'>Simule el impacto cruzado de una capacitación en el desempeño, las habilidades y la proyección de crecimiento del colaborador:</p>", unsafe_allow_html=True)
            
            # Controles Interactivos
            col_ctrl1, col_ctrl2 = st.columns(2)
            with col_ctrl1:
                curso_seleccionado_txt = st.selectbox("Selecciona una capacitación a simular:", list(MAP_CURSOS.values()))
            with col_ctrl2:
                intensidad_sim = st.slider("Nivel de Intensidad/Esfuerzo", min_value=1, max_value=5, value=3, help="1 = Curso ligero de fin de semana, 5 = Certificación intensiva de 6 meses.")

            # Mapeo de impacto de cursos sobre las variables
            map_skills_curso = {
                1: ['hard_tecnologica', 'hard_analitica'],
                2: ['hard_tecnologica', 'hard_analitica'],
                3: ['hard_comercial', 'soft_comunicacion'],
                4: ['soft_adaptabilidad', 'soft_resolucion_conf'],
                5: ['soft_liderazgo', 'soft_resolucion_conf'],
                6: ['soft_comunicacion'],
                7: ['hard_analitica'],
                8: ['soft_adaptabilidad']
            }

            columnas_features_sim = ['edad', 'antiguedad_meses', 'nivel_educativo', 'area_actual', 'jerarquia', 'performance_actual', 'soft_comunicacion', 'soft_liderazgo', 'soft_resolucion_conf', 'soft_adaptabilidad', 'hard_analitica', 'hard_comercial', 'hard_tecnologica']
            
            # PASO A: Actualizar Skills
            id_curso_sel = [k for k, v in MAP_CURSOS.items() if v == curso_seleccionado_txt][0]
            skills_a_mejorar = map_skills_curso[id_curso_sel]
            
            vector_simulado = row_emp[columnas_features_sim].copy()
            aumento_skill = round(intensidad_sim * 0.4)
            
            for skill in skills_a_mejorar:
                vector_simulado[skill] = min(5.0, vector_simulado[skill] + aumento_skill)

            # PASO B: Calcular Nuevo KPI (Red 3)
            df_escenario_sim = pd.DataFrame({
                'jerarquia_momento': [row_emp['jerarquia']],
                'area_momento': [row_emp['area_actual']],
                'curso_tomado': [id_curso_sel],
                'performance_pre': [row_emp['performance_actual']]
            })
            X_scaled_B_sim = scaler_B.transform(df_escenario_sim)
            delta_kpi_predicho = red3_recomendador.predict(X_scaled_B_sim)[0]
            
            nuevo_kpi = row_emp['performance_actual'] + (delta_kpi_predicho * (intensidad_sim / 3.0))

            # PASO C: Penalización por Burnout
            riesgo_burnout = False
            if row_emp['soft_adaptabilidad'] <= 2.0 and intensidad_sim >= 4:
                nuevo_kpi -= 0.3
                riesgo_burnout = True

            nuevo_kpi = np.clip(nuevo_kpi, 1.0, 5.0)

            # PASO D: Re-Inferencia (El Efecto Dominó en Red 1 y Red 2)
            vector_simulado['performance_actual'] = nuevo_kpi
            
            df_vector_simulado = pd.DataFrame([vector_simulado])
            X_scaled_A_sim = scaler_A.transform(df_vector_simulado)
            
            potencial_simulado = np.clip(red1_potencial.predict(X_scaled_A_sim)[0], 0.0, 1.0)
            area_simulada_num = red2_area.predict(X_scaled_A_sim)[0]
            area_simulada_txt = MAP_AREAS[area_simulada_num]

            # Visualización de Alerta
            st.markdown("<br>", unsafe_allow_html=True)
            if riesgo_burnout:
                ui_alerta_error("<b>⚠️ Riesgo de Burnout:</b> Empleado con baja adaptabilidad sometido a capacitación intensiva. Desempeño proyectado reducido.")

            # Visualización Dinámica (Métricas)
            col_res1, col_res2, col_res3 = st.columns(3)
            
            potencial_actual = row_emp['potencial_score']
            delta_potencial = (potencial_simulado - potencial_actual) * 100
            delta_kpi_final = nuevo_kpi - row_emp['performance_actual']

            with col_res1: 
                st.metric("Potencial Simulado", f"{int(potencial_simulado*100)}%", f"{delta_potencial:+.1f}%")
            with col_res2: 
                cambio_area = "Mantiene Área" if area_simulada_txt == row_emp['area_ganadora_txt'] else f"Reubicado a {area_simulada_txt}"
                st.metric("Área Óptima Simulada", area_simulada_txt, cambio_area, delta_color="off" if area_simulada_txt == row_emp['area_ganadora_txt'] else "normal")
            with col_res3: 
                st.metric("Desempeño (KPI) Simulado", f"{nuevo_kpi:.2f} / 5", f"{delta_kpi_final:+.2f}")

            # Gráfico de Radar (Spider Chart) Comparativo
            st.markdown("<br><p style='color: #f8fafc; font-weight: 600;'>Evolución del Perfil de Competencias (Actual vs. Simulado)</p>", unsafe_allow_html=True)
            
            nombres_radar = ['Comunicación', 'Liderazgo', 'Res. Conflictos', 'Adaptabilidad', 'Hard Analítica', 'Hard Comercial', 'Hard Tecnológica']
            columnas_radar = ['soft_comunicacion', 'soft_liderazgo', 'soft_resolucion_conf', 'soft_adaptabilidad', 'hard_analitica', 'hard_comercial', 'hard_tecnologica']
            
            valores_actuales = row_emp[columnas_radar].tolist()
            valores_simulados = vector_simulado[columnas_radar].tolist()
            
            # Cerrar el polígono del radar repitiendo el primer valor
            nombres_radar += [nombres_radar[0]]
            valores_actuales += [valores_actuales[0]]
            valores_simulados += [valores_simulados[0]]
            
            fig_radar = go.Figure()
            
            fig_radar.add_trace(go.Scatterpolar(
                r=valores_actuales,
                theta=nombres_radar,
                fill='toself',
                name='Perfil Actual',
                line_color='#3b82f6', # Azul
                fillcolor='rgba(59, 130, 246, 0.2)'
            ))
            
            fig_radar.add_trace(go.Scatterpolar(
                r=valores_simulados,
                theta=nombres_radar,
                fill='toself',
                name='Perfil Simulado',
                line_color='#22c55e', # Verde eléctrico
                fillcolor='rgba(34, 197, 94, 0.4)'
            ))
            
            fig_radar.update_layout(
                polar=dict(
                    radialaxis=dict(visible=True, range=[0, 5], gridcolor='rgba(255,255,255,0.1)', tickfont=dict(color='#94a3b8')),
                    angularaxis=dict(gridcolor='rgba(255,255,255,0.1)', tickfont=dict(color='#f8fafc', size=13)),
                    bgcolor='rgba(0,0,0,0)'
                ),
                showlegend=True,
                legend=dict(orientation="h", yanchor="bottom", y=1.1, xanchor="center", x=0.5, font=dict(color='#f8fafc')),
                template="plotly_dark",
                paper_bgcolor='rgba(0,0,0,0)',
                plot_bgcolor='rgba(0,0,0,0)',
                margin=dict(l=40, r=40, t=60, b=40)
            )
            
            st.plotly_chart(fig_radar, use_container_width=True)
    
    with tab_cruda:
        st.markdown("<br><h2>Reporte Consolidado de Salidas para Auditoría</h2>", unsafe_allow_html=True)
        df_exportacion = df_rep[['id_empleado', 'nombre', 'area_actual', 'potencial_score']].copy()
        
        map_areas_inv = {1: "Operaciones", 2: "Ventas", 3: "Tecnología", 4: "RRHH", 5: "Finanzas"}
        df_exportacion['Área Actual'] = df_exportacion['area_actual'].map(map_areas_inv)
        df_exportacion['Área Óptima Asignada'] = df_rep['area_ganadora_txt']
        df_exportacion['Capacitación Clave Recomendada'] = df_rep['curso_ganador_txt']
        mejor_delta_lista = [m_deltas[i, np.argmax(m_deltas[i])] for i in range(len(df_rep))]
        df_exportacion['Crecimiento Máximo Proyectado'] = mejor_delta_lista
        df_exportacion = df_exportacion.drop(columns=['area_actual'])
        df_exportacion = df_exportacion[['id_empleado', 'nombre', 'Área Actual', 'potencial_score', 'Área Óptima Asignada', 'Capacitación Clave Recomendada', 'Crecimiento Máximo Proyectado']]
        
        st.dataframe(
            df_exportacion, 
            use_container_width=True,
            column_config={
                "id_empleado": st.column_config.NumberColumn("ID Empleado", format="%d"),
                "nombre": "Nombre Completo",
                "potencial_score": st.column_config.ProgressColumn("Potencial de Ascenso", min_value=0.0, max_value=1.0, format="%.2f"),
                "Crecimiento Máximo Proyectado": st.column_config.NumberColumn("Crecimiento KPI Estimado", format="+%.2f")
            }
        )
