import streamlit as st
import os
import requests
import json
from vision_api import get_image_description # Asegúrate de que este archivo y la función existen

# --- Configuración y Carga del Modelo de Ollama ---
OLLAMA_MODEL = "llava:latest"  # Usa el modelo que descargaste

def get_ollama_response(prompt, model=OLLAMA_MODEL):
    """
    Función para obtener una respuesta del modelo de Ollama.
    """
    try:
        response = requests.post("http://localhost:11434/api/generate", json={
            "model": model,
            "prompt": prompt,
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

# Mostrar mensajes del historial de chat
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# Obtener entrada del usuario
if prompt := st.chat_input("¿Qué hay en la imagen?"):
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
            full_prompt = f"Descripción de la imagen: '{image_desc}' Pregunta del usuario: '{prompt}'"
            response = get_ollama_response(full_prompt)
        else:
            # Si no hay imagen, solo usa la pregunta del usuario
            response = get_ollama_response(prompt)
            
        with st.chat_message("assistant"):
            st.markdown(response)
    
    st.session_state.messages.append({"role": "assistant", "content": response})

# Cargar imagen en la barra lateral
st.sidebar.header("Sube una imagen")
uploaded_file = st.sidebar.file_uploader("Elige una imagen...", type=["jpg", "jpeg", "png"])

if uploaded_file:
    # Guardar la imagen temporalmente para que la API de Roboflow pueda acceder a ella
    with open("temp_image.jpg", "wb") as f:
        f.write(uploaded_file.getbuffer())
    st.session_state.uploaded_image = "temp_image.jpg"
    st.sidebar.image(uploaded_file, caption="Imagen cargada.", use_container_width=True)
else:
    if "uploaded_image" in st.session_state:
        del st.session_state.uploaded_image