import streamlit as st
import os
import requests
import json
from vision_api import get_image_description # Asegúrate de que este archivo y la función existen

# --- Configuración y Carga del Modelo de Ollama ---
OLLAMA_MODEL = "llava:latest"  # Usa el modelo que descargaste

# Instrucciones del sistema para el idioma
SYSTEM_INSTRUCTIONS = """Eres un asistente de IA especializado en análisis de imágenes y conversaciones. 
IMPORTANTE: Debes responder SIEMPRE en español, sin excepción. 
Mantén un tono amigable y profesional en todas tus respuestas."""

def get_ollama_response(prompt, model=OLLAMA_MODEL, conversation_history=None):
    """
    Función para obtener una respuesta del modelo de Ollama con contexto de conversación.
    
    Args:
        prompt (str): El prompt actual del usuario
        model (str): El modelo de Ollama a usar
        conversation_history (list): Historial de la conversación
    """
    try:
        # Construir el contexto completo con el historial
        full_context = f"{SYSTEM_INSTRUCTIONS}\n\n"
        
        if conversation_history:
            # Agregar historial previo (últimos 10 mensajes para no sobrecargar)
            recent_history = conversation_history[-10:] if len(conversation_history) > 10 else conversation_history
            for msg in recent_history:
                role = "Usuario" if msg["role"] == "user" else "Asistente"
                full_context += f"{role}: {msg['content']}\n"
        
        # Agregar el prompt actual con recordatorio de idioma
        full_context += f"Usuario: {prompt}\nAsistente (responde SIEMPRE en español):"
        
        response = requests.post("http://localhost:11434/api/generate", json={
            "model": model,
            "prompt": full_context,
            "stream": False
        })
        response.raise_for_status() # Lanza un error para códigos de estado HTTP incorrectos
        
        # El cuerpo de la respuesta contiene la respuesta del modelo
        data = response.json()
        return data["response"]
    except requests.exceptions.RequestException as e:
        st.error(f"Error al conectar con Ollama. Asegúrate de que el servidor está corriendo. {e}")
        return "Lo siento, no puedo conectar con el modelo de IA en este momento."

# --- Interfaz de Streamlit ---
st.title("Chatbot Multimodal con Ollama y Roboflow")
st.caption("🚀 Un chatbot que procesa imágenes y responde tus preguntas.")

# Inicializar historial de chat
if "messages" not in st.session_state:
    st.session_state.messages = []

# Botón para limpiar historial
col1, col2 = st.columns([1, 4])
with col1:
    if st.button("🗑️ Limpiar Chat"):
        st.session_state.messages = []
        if "uploaded_image" in st.session_state:
            # Mantener la imagen pero limpiar el historial
            pass
        st.rerun()

# Mostrar mensajes del historial de chat
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# Obtener entrada del usuario
if prompt := st.chat_input("Escribe tu pregunta aquí... (Ej: ¿Qué hay en la imagen?)"):
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    # Procesar la entrada
    with st.spinner("Procesando..."):
        # 1. Analizar imagen con Roboflow (si hay una cargada)
        if "uploaded_image" in st.session_state:
            image_path = st.session_state.uploaded_image
            image_desc = get_image_description(image_path)
            
            # Combinar la descripción de la imagen con la pregunta del usuario
            full_prompt = f"Descripción de la imagen: '{image_desc}' Pregunta del usuario: '{prompt}'. Responde SIEMPRE en español."
            response = get_ollama_response(full_prompt, conversation_history=st.session_state.messages)
            
            # Indicar que se usó contexto de imagen
            response_with_context = f"🖼️ *[Respuesta basada en imagen: {st.session_state.get('image_name', 'imagen cargada')}]*\n\n{response}"
        else:
            # Si no hay imagen, solo usa la pregunta del usuario con el historial
            response = get_ollama_response(prompt, conversation_history=st.session_state.messages)
            response_with_context = response
        
        # Mostrar la respuesta
        with st.chat_message("assistant"):
            st.markdown(response_with_context)
        
        # Agregar la respuesta al historial (sin el indicador visual)
        st.session_state.messages.append({"role": "assistant", "content": response})

# Cargar imagen en la barra lateral
st.sidebar.header("📸 Sube una imagen")
uploaded_file = st.sidebar.file_uploader("Elige una imagen...", type=["jpg", "jpeg", "png"])

if uploaded_file:
    # Guardar la imagen temporalmente para que la API de Roboflow pueda acceder a ella
    with open("temp_image.jpg", "wb") as f:
        f.write(uploaded_file.getbuffer())
    st.session_state.uploaded_image = "temp_image.jpg"
    st.session_state.image_name = uploaded_file.name
    st.sidebar.image(uploaded_file, caption=f"Imagen cargada: {uploaded_file.name}", use_container_width=True)
    
    # Mensaje informativo sobre el contexto de imagen
    if st.session_state.messages:
        st.sidebar.info("💡 La imagen actual se usará como contexto para todas las preguntas.")
else:
    if "uploaded_image" in st.session_state:
        del st.session_state.uploaded_image
    if "image_name" in st.session_state:
        del st.session_state.image_name

# Mostrar información del contexto actual
if "uploaded_image" in st.session_state:
    st.sidebar.success(f"🖼️ Contexto activo: {st.session_state.get('image_name', 'Imagen cargada')}")
    if st.sidebar.button("🗑️ Remover imagen"):
        if "uploaded_image" in st.session_state:
            del st.session_state.uploaded_image
        if "image_name" in st.session_state:
            del st.session_state.image_name
        st.rerun()