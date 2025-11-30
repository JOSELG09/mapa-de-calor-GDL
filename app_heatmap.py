import streamlit as st
import pandas as pd
import pydeck as pdk
import time
import chardet

# Configuración para deployment
st.set_page_config(
    layout="wide", 
    page_title="Mapa de Calor de Tráfico - Guadalajara",
    page_icon="🗺️"
)

# Título y descripción
st.title("🗺️ Mapa de Calor de Tráfico - Guadalajara")
st.markdown("""
Visualización en tiempo real del tráfico basada en datos de sensores y lógica difusa.
**¡La aplicación se actualiza automáticamente cada hora!**
""")

# Cache para mejor performance en deployment
@st.cache_data(ttl=3600)  # Cache por 1 hora
def load_data():
    """Carga y procesa los datos"""
    try:
        # Detectar encoding
        with open("dataset2024.csv", "rb") as f:
            result = chardet.detect(f.read(100000))
        
        # Cargar datos
        df = pd.read_csv("dataset2024.csv", encoding=result['encoding'], low_memory=False)
        
        # Limpiar coordenadas
        df["Coordx"] = pd.to_numeric(df["Coordx"], errors="coerce")
        df["Coordy"] = pd.to_numeric(df["Coordy"], errors="coerce")
        df = df.dropna(subset=["Coordx", "Coordy", "diffuse_logic_traffic", "timestamp"])
        
        # Procesar tiempo
        df['timestamp'] = pd.to_datetime(df['timestamp'], errors='coerce')
        df = df.dropna(subset=['timestamp'])
        df = df.sort_values('timestamp')
        
        # Mapear valores de tráfico
        traffic_mapping = {'B': 1, 'MA': 2, 'A': 3, 'MB': 4}
        df['traffic_value'] = df['diffuse_logic_traffic'].map(traffic_mapping).fillna(0)
        
        # Agrupar por hora
        df['time_group'] = df['timestamp'].dt.floor('h')
        
        return df
        
    except Exception as e:
        st.error(f"❌ Error cargando datos: {e}")
        return pd.DataFrame()

# Cargar datos
df = load_data()

if df.empty:
    st.stop()

# Sidebar con controles
st.sidebar.title("🎮 Controles")
speed = st.sidebar.slider("Velocidad (segundos/frame)", 0.5, 3.0, 1.0)
auto_play = st.sidebar.checkbox("Reproducción automática", True)

# Información en sidebar
st.sidebar.markdown("---")
st.sidebar.subheader("📊 Estadísticas")
st.sidebar.write(f"📅 Período: {df['timestamp'].min().strftime('%Y-%m-%d')} a {df['timestamp'].max().strftime('%Y-%m-%d')}")
st.sidebar.write(f"📍 Datos: {len(df):,} registros")
st.sidebar.write(f"⏰ Horas únicas: {df['time_group'].nunique()}")

# Configuración del mapa para Guadalajara
center_lat, center_lon = 20.6668, -103.3918
unique_times = sorted(df['time_group'].unique())

# Contenedores para la animación
map_placeholder = st.empty()
time_display = st.empty()
progress_bar = st.progress(0)

# Animación principal
if auto_play and unique_times:
    total_frames = len(unique_times)
    
    for i, time_group in enumerate(unique_times):
        # Actualizar progreso
        progress_bar.progress((i + 1) / total_frames)
        
        # Filtrar datos para esta hora
        df_frame = df[df['time_group'] == time_group]
        
        if not df_frame.empty:
            # Mostrar hora actual
            time_display.subheader(f"⏰ {time_group.strftime('%Y-%m-%d %H:%M')}")
            
            # Capa de heatmap
            layer = pdk.Layer(
                "HeatmapLayer",
                data=df_frame,
                get_position=["Coordx", "Coordy"],
                get_weight="traffic_value",
                radius_pixels=80,
                intensity=2,
                threshold=0.05,
                color_range=[
                    [0, 0, 255, 100],    # Azul
                    [0, 255, 0, 150],    # Verde
                    [255, 255, 0, 200],  # Amarillo
                    [255, 165, 0, 250],  # Naranja
                    [255, 0, 0, 255]     # Rojo
                ],
            )
            
            # Vista del mapa
            view_state = pdk.ViewState(
                latitude=center_lat,
                longitude=center_lon,
                zoom=11,
                pitch=0,
                bearing=0
            )
            
            # Renderizar mapa
            map_placeholder.pydeck_chart(pdk.Deck(
                layers=[layer],
                initial_view_state=view_state,
                tooltip={"text": "Nivel de tráfico: {traffic_value}"},
                map_style='light',  # Estilo simple que funciona sin API key
            ))
            
            time.sleep(speed)

    # Mensaje final
    st.balloons()
    st.success("✅ Animación completada - Ciclo completo de datos")
    
else:
    st.info("⏸️ Use los controles en la barra lateral para iniciar la animación")

# Footer
st.markdown("---")
st.markdown("*Desarrollado con Streamlit • Datos de tráfico de Guadalajara 2024*")