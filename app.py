import time
from datetime import datetime

import folium
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from streamlit_folium import st_folium

st.set_page_config(
    page_title="Pravaha-Drishti AI | Prayagraj ICCC",
    page_icon="🕉️",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    .stApp {
        background: radial-gradient(circle at 85% 5%, #1E1B4B 0%, #090D16 48%, #04060B 100%);
        color: #F8FAFC;
    }
    .cmd-banner {
        background: linear-gradient(95deg, rgba(234,88,12,0.25), rgba(14,165,233,0.18), rgba(16,185,129,0.16));
        border: 1px solid rgba(251, 146, 60, 0.5);
        border-radius: 16px;
        padding: 18px 24px;
        margin-bottom: 14px;
        box-shadow: 0 12px 32px rgba(0,0,0,0.55);
    }
    .cmd-title {
        font-size: 2.05rem;
        font-weight: 850;
        background: linear-gradient(90deg, #FB923C, #FACC15, #38BDF8);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        margin: 4px 0 0 0;
    }
    .badge-live {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        background: #DC2626;
        color: #fff;
        font-size: 0.72rem;
        font-weight: 700;
        padding: 3px 11px;
        border-radius: 999px;
        animation: pulse 1.3s infinite;
    }
    @keyframes pulse {
        0%, 100% { opacity: 1; }
        50% { opacity: 0.35; }
    }
    .kpi {
        background: rgba(15, 23, 42, 0.88);
        border: 1px solid rgba(148, 163, 184, 0.25);
        border-radius: 12px;
        padding: 13px;
        text-align: center;
    }
    .kpi-label { font-size: 0.75rem; color: #94A3B8; text-transform: uppercase; letter-spacing: 0.5px; }
    .kpi-val { font-size: 1.5rem; font-weight: 800; margin-top: 2px; }
    .cam-card {
        background: #060A12;
        border: 1px solid rgba(56, 189, 248, 0.3);
        border-radius: 12px;
        padding: 12px;
        position: relative;
        overflow: hidden;
    }
    .cam-top {
        display: flex;
        justify-content: space-between;
        font-family: monospace;
        font-size: 0.78rem;
        color: #38BDF8;
        margin-bottom: 6px;
    }
    .scanline {
        height: 3px;
        width: 100%;
        background: linear-gradient(90deg, transparent, rgba(56,189,248,0.8), transparent);
        margin: 6px 0 8px 0;
    }
    .log-box {
        background: #020617;
        border-left: 4px solid #F97316;
        padding: 12px;
        border-radius: 8px;
        font-family: monospace;
        font-size: 0.82rem;
        line-height: 1.55;
        color: #E2E8F0;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# --- STATE ---
if "tick" not in st.session_state:
    st.session_state.tick = 0
if "logs" not in st.session_state:
    st.session_state.logs = []
if "gates" not in st.session_state:
    st.session_state.gates = {
        "Pontoon Bridge 4 Entry": "OPEN",
        "Jhunsi Holding Gate B": "REGULATED",
        "Akshaya Vat Diversion": "ACTIVE",
        "Sector-2 Green Corridor": "STANDBY",
    }

# --- HEADER ---
st.markdown(
    """
    <div class="cmd-banner">
        <span class="badge-live">● LIVE ICCC FEED • PRAYAGRAJ KUMBH GRID</span>
        <h1 class="cmd-title">Pravaha-Drishti AI — Prayagraj Command &amp; Digital Twin</h1>
        <div style="color:#CBD5E1; font-size:0.95rem;">
            Sangam Sector GIS • Multi-Drone Crowd Wall • Acoustic Panic Shield • Khoya-Paya AI
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

# --- SIDEBAR ---
with st.sidebar:
    st.markdown("## ICCC Control Room")
    scenario = st.radio(
        "Ground Situation",
        [
            "Normal Morning Snan (Smooth Flow)",
            "Mauni Amavasya Shahi Snan Rush",
            "Pontoon Bridge 4 Bottleneck (Critical)",
            "Medical Emergency at Triveni Ghat",
        ],
    )
    map_mode = st.selectbox("GIS Layer", ["Satellite (Esri Imagery)", "Command Dark (CartoDB)"])
    show_heatmap = st.checkbox("Show Density Heatmap Layer", value=True)
    live_stream = st.toggle("Auto-Tick Telemetry", value=False)
    refresh_sec = st.slider("Tick Interval (sec)", 2, 12, 4, disabled=not live_stream)

    st.divider()
    st.markdown("### Manual Barricade Overrides")
    for gate_name, state in list(st.session_state.gates.items()):
        st.session_state.gates[gate_name] = st.selectbox(
            gate_name,
            ["OPEN", "REGULATED", "ACTIVE", "LOCKED", "STANDBY"],
            index=["OPEN", "REGULATED", "ACTIVE", "LOCKED", "STANDBY"].index(state),
            key=f"gate_{gate_name}",
        )

# --- SCENARIO TELEMETRY ---
rng = np.random.default_rng(st.session_state.tick if live_stream else 42)
jitter = float(rng.uniform(-0.18, 0.18)) if live_stream else 0.0

presets = {
    "Normal Morning Snan (Smooth Flow)": (
        {"Sangam Nose": 2.4, "Triveni Ghat": 2.1, "Pontoon Bridge 4": 2.8, "Jhunsi Holding": 1.5, "Akshaya Vat Marg": 1.9},
        1.35, False, False, "None (Balanced)",
        "सभी घाटों पर स्नान शांतिपूर्ण चल रहा है। संगम नोज़ और पांटून ब्रिज पर आवागमन सामान्य है।",
    ),
    "Mauni Amavasya Shahi Snan Rush": (
        {"Sangam Nose": 5.6, "Triveni Ghat": 4.8, "Pontoon Bridge 4": 4.9, "Jhunsi Holding": 3.2, "Akshaya Vat Marg": 4.1},
        0.65, False, False, "Sangam Nose (Heavy Surge)",
        "चेतावनी: शाही स्नान के कारण संगम नोज़ पर दबाव बढ़ रहा है। झूसी होल्डिंग के गेट खोलें और भीड़ अक्षयवट मार्ग से भेजें।",
    ),
    "Pontoon Bridge 4 Bottleneck (Critical)": (
        {"Sangam Nose": 5.9, "Triveni Ghat": 4.5, "Pontoon Bridge 4": 7.4, "Jhunsi Holding": 3.8, "Akshaya Vat Marg": 2.9},
        0.22, True, True, "Pontoon Bridge 4 (Critical Chokepoint)",
        "अत्यावश्यक अलर्ट: पांटून ब्रिज 4 पर भीड़ रुक गई है! प्रवेश बंद करें, लाउडस्पीकर से शांति बनाए रखें और Green Corridor खोलें।",
    ),
    "Medical Emergency at Triveni Ghat": (
        {"Sangam Nose": 3.9, "Triveni Ghat": 5.2, "Pontoon Bridge 4": 3.4, "Jhunsi Holding": 2.0, "Akshaya Vat Marg": 2.2},
        0.95, False, True, "Triveni Ghat (Medical Evacuation)",
        "मेडिकल इमरजेंसी: त्रिवेणी घाट से Sector-2 अस्पताल तक Green Corridor सक्रिय है। बैरिकेड 3 खाली कराएं।",
    ),
}

base_d, base_v, panic_detected, amb_active, hotspot, hindi_msg = presets[scenario]
densities = {k: round(max(0.2, v + jitter), 2) for k, v in base_d.items()}
flow_vel = round(max(0.1, base_v + (abs(jitter) / 3 if panic_detected else jitter / 2)), 2)
max_d = max(densities.values())
surge_idx = min(99, int((max_d / 7.8) * 70 + ((1.5 - min(1.5, flow_vel)) / 1.5) * 30))
total_crowd = int(sum(densities.values()) * 42500)

if surge_idx >= 75:
    st.session_state.gates["Pontoon Bridge 4 Entry"] = "LOCKED"
    st.session_state.gates["Sector-2 Green Corridor"] = "ACTIVE"

# --- KPI ROW ---
k1, k2, k3, k4, k5 = st.columns(5)
grid_col = "#EF4444" if surge_idx >= 75 else ("#F59E0B" if surge_idx >= 45 else "#10B981")
grid_txt = "CRITICAL" if surge_idx >= 75 else ("HIGH" if surge_idx >= 45 else "NORMAL")

for col, lbl, val, clr in [
    (k1, "Grid Status", grid_txt, grid_col),
    (k2, "Surge Index", f"{surge_idx}/100", grid_col),
    (k3, "Est. Crowd", f"{total_crowd:,}", "#38BDF8"),
    (k4, "Peak Density", f"{max_d} p/m²", "#FACC15"),
    (k5, "Audio Guard", "106 dB PANIC" if panic_detected else "64 dB OK", "#EF4444" if panic_detected else "#10B981"),
]:
    col.markdown(
        f'<div class="kpi"><div class="kpi-label">{lbl}</div><div class="kpi-val" style="color:{clr};">{val}</div></div>',
        unsafe_allow_html=True,
    )

st.write("")

# --- TABS ---
tab_gis, tab_cams, tab_sim, tab_audio, tab_kp = st.tabs(
    [
        "🗺️ Sangam GIS & Corridor",
        "📹 Drone & CCTV Wall",
        "🌊 Crowd Flow Twin",
        "🔊 Bhagdad-Kavach Audio",
        "🧭 Khoya-Paya AI",
    ]
)

nodes = [
    ("Sangam Nose", 25.4285, 81.8878),
    ("Triveni Ghat", 25.4322, 81.8842),
    ("Pontoon Bridge 4", 25.4265, 81.8915),
    ("Jhunsi Holding", 25.4310, 81.8965),
    ("Akshaya Vat Marg", 25.4348, 81.8820),
]

with tab_gis:
    left, right = st.columns([2.25, 1])
    with left:
        tiles = None
        attr = None
        if map_mode.startswith("Satellite"):
            tiles = "https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}"
            attr = "Esri World Imagery"
        m = folium.Map(
            location=[25.4305, 81.8880],
            zoom_start=15,
            tiles=tiles or "CartoDB dark_matter",
            attr=attr,
        )

        # Sangam / Mela Sector Polygon
        folium.Polygon(
            locations=[
                [25.4358, 81.8795],
                [25.4362, 81.8985],
                [25.4245, 81.8975],
                [25.4240, 81.8810],
            ],
            color="#FB923C",
            weight=2,
            fill=True,
            fill_color="#F97316",
            fill_opacity=0.07,
            tooltip="Prayagraj Mela Sector 1-12 Perimeter",
        ).add_to(m)

        for name, lat, lon in nodes:
            d = densities[name]
            color = "#EF4444" if d >= 5.5 else ("#F59E0B" if d >= 3.8 else "#10B981")
            if show_heatmap:
                folium.Circle(
                    location=[lat, lon],
                    radius=170 + d * 25,
                    color=color,
                    weight=1.5,
                    fill=True,
                    fill_color=color,
                    fill_opacity=0.38,
                    popup=f"<b>{name}</b><br>Density: {d} p/m²<br>Flow: {flow_vel} m/s",
                ).add_to(m)
            folium.Marker(
                location=[lat, lon],
                tooltip=f"{name}: {d} p/m²",
                icon=folium.Icon(color="red" if d >= 5.5 else ("orange" if d >= 3.8 else "green"), icon="info-sign"),
            ).add_to(m)

        if surge_idx >= 45 or amb_active or st.session_state.gates["Sector-2 Green Corridor"] == "ACTIVE":
            folium.PolyLine(
                locations=[[25.4285, 81.8878], [25.4322, 81.8842], [25.4348, 81.8820], [25.4385, 81.8760]],
                color="#00FF88",
                weight=7,
                opacity=0.92,
                tooltip="AI Safe Diversion & Ambulance Green Corridor",
            ).add_to(m)

        try:
            st_folium(m, use_container_width=True, height=460, returned_objects=[])
        except TypeError:
            st_folium(m, width=780, height=460)

    with right:
        st.markdown("#### ICCC Wireless & PA Dispatch")
        now_str = datetime.now().strftime("%H:%M:%S")
        st.markdown(
            f"""
            <div class="log-box">
                [{now_str}] HOTSPOT: {hotspot}<br>
                [{now_str}] BRIDGE-4: {st.session_state.gates["Pontoon Bridge 4 Entry"]}<br>
                [{now_str}] CORRIDOR: {st.session_state.gates["Sector-2 Green Corridor"]}<br>
                [{now_str}] VELOCITY: {flow_vel} m/s
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.write("")
        pa_msg = st.text_area("Hindi PA Broadcast", hindi_msg, height=110)
        if st.button("📢 Broadcast to 65 Ghat Towers", use_container_width=True):
            st.session_state.logs.insert(0, {"time": now_str, "scenario": scenario, "surge": surge_idx, "msg": pa_msg})
            st.toast("Broadcast logged for Prayagraj PA Grid.")

        if st.session_state.logs:
            df_logs = pd.DataFrame(st.session_state.logs)
            st.download_button(
                "⬇️ Export Incident CSV",
                df_logs.to_csv(index=False).encode("utf-8"),
                file_name="pravaha_drishti_incidents.csv",
                mime="text/csv",
                use_container_width=True,
            )

with tab_cams:
    st.markdown("#### Multi-Angle Drone & Pole Camera Wall (Demo Upload Supported)")
    demo_clip = st.file_uploader("Optional: Apni crowd video/photo upload karo (live demo ke liye)", type=["mp4", "jpg", "jpeg", "png"])
    cam_cols = st.columns(3)
    for idx, (name, lat, lon) in enumerate(nodes[:3]):
        d = densities[name]
        tag = "CRITICAL" if d >= 5.5 else ("WATCH" if d >= 3.8 else "CLEAR")
        with cam_cols[idx]:
            st.markdown(
                f"""
                <div class="cam-card">
                    <div class="cam-top"><span>CAM-PRY-0{idx+1} • {name}</span><span>{tag}</span></div>
                    <div class="scanline"></div>
                    <div style="font-size:0.85rem; color:#CBD5E1;">
                        Coords: {lat:.4f}, {lon:.4f}<br>
                        Density: <b>{d} p/m²</b> • FPS: 29.8
                    </div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            if demo_clip is not None and idx == 0:
                if demo_clip.type.startswith("video"):
                    st.video(demo_clip)
                else:
                    st.image(demo_clip, use_container_width=True)

with tab_sim:
    st.markdown("#### Spatial Crowd Flow & Bottleneck Twin")
    n_pts = max(80, int(max_d * 70))
    if "Pontoon Bridge 4" in scenario:
        n_hot = int(n_pts * 0.7)
        x = np.concatenate([rng.normal(65, 6, n_hot), rng.uniform(10, 95, n_pts - n_hot)])
        y = np.concatenate([rng.normal(50, 5, n_hot), rng.uniform(10, 90, n_pts - n_hot)])
        z = ["Chokepoint (Pontoon 4)"] * n_hot + ["Diverted (Akshaya Vat)"] * (n_pts - n_hot)
    elif "Mauni Amavasya" in scenario:
        n_hot = int(n_pts * 0.6)
        x = np.concatenate([rng.normal(30, 12, n_hot), rng.uniform(10, 95, n_pts - n_hot)])
        y = np.concatenate([rng.normal(40, 12, n_hot), rng.uniform(10, 90, n_pts - n_hot)])
        z = ["Surge (Sangam Nose)"] * n_hot + ["Normal Flow"] * (n_pts - n_hot)
    else:
        x = rng.uniform(10, 95, n_pts)
        y = rng.uniform(10, 90, n_pts)
        z = ["Smooth Flow"] * n_pts

    df_pts = pd.DataFrame({"X": x, "Y": y, "Zone": z})
    fig = px.scatter(
        df_pts,
        x="X",
        y="Y",
        color="Zone",
        color_discrete_map={
            "Chokepoint (Pontoon 4)": "#EF4444",
            "Surge (Sangam Nose)": "#F59E0B",
            "Diverted (Akshaya Vat)": "#38BDF8",
            "Normal Flow": "#10B981",
            "Smooth Flow": "#10B981",
        },
        title=f"Overhead Crowd Distribution (~{n_pts * 150:,} Pilgrims)",
    )
    fig.update_layout(template="plotly_dark", height=430)
    st.plotly_chart(fig, use_container_width=True)

with tab_audio:
    st.markdown("#### Bhagdad-Kavach — Acoustic Panic Spectrum")
    audio_file = st.file_uploader("Optional: Pole mic audio (.wav/.mp3) test ke liye", type=["wav", "mp3"])
    if audio_file is not None:
        st.audio(audio_file)

    freq = np.linspace(100, 4000, 240)
    if panic_detected:
        amp = np.exp(-((freq - 2450) ** 2) / (2 * 320**2)) * 98 + rng.normal(14, 3, 240)
        st.error("Distress scream / barricade impact signature (106 dB) at Pontoon Bridge 4.")
    else:
        amp = np.exp(-((freq - 550) ** 2) / (2 * 480**2)) * 42 + rng.normal(9, 2, 240)
        st.success("Ambient temple bells & chanting normal (64 dB).")

    fig_a = go.Figure(go.Scatter(x=freq, y=amp, fill="tozeroy", line=dict(color="#EF4444" if panic_detected else "#FB923C")))
    fig_a.update_layout(template="plotly_dark", xaxis_title="Hz", yaxis_title="dB", height=340)
    st.plotly_chart(fig_a, use_container_width=True)

with tab_kp:
    st.markdown("#### Khoya-Paya AI — Privacy-First Attribute Match")
    c_in, c_out = st.columns([1.2, 1.3])
    with c_in:
        name = st.text_input("Name & Age", "Savitri Devi (64 yrs)")
        city = st.text_input("District", "Varanasi, UP")
        attire = st.selectbox("Attire", ["Yellow Saree + Red Shawl", "Saffron Kurta + Dhoti", "Blue Sweater + Cap"])
        last_seen = st.selectbox("Last Seen", [n[0] for n in nodes])
        run_scan = st.button("Scan 250 Pole Cameras", type="primary", use_container_width=True)
    with c_out:
        if run_scan:
            st.success(f"Match 93.2%: **{name}** ({city}) near **Akshaya Vat Marg #PRY-CAM-88**")
            st.write(f"Last seen: {last_seen} • Outfit: {attire} • Volunteer alert dispatched.")
        else:
            st.info("Clothing attributes enter karke demo camera scan chalao.")

if live_stream:
    time.sleep(refresh_sec)
    st.session_state.tick += 1
    st.rerun()
