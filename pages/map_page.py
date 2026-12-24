from html import escape
import streamlit as st
import folium
from streamlit_folium import st_folium
from geopy.geocoders import Nominatim
from geopy.distance import geodesic
import requests
import pandas as pd

st.set_page_config(page_title="Map", page_icon="🗺️", initial_sidebar_state="collapsed")
st.markdown("<style> section[data-testid='stSidebar'] {display: none;} </style>", unsafe_allow_html=True)

# ---- Check Login State ----
if 'logged_in' not in st.session_state or not st.session_state.logged_in:
    st.warning("⚠️ Please login first from the Home page!")
    st.stop()

# ---- Back to Dashboard ----
if st.button("⬅ Back to Dashboard"):
    st.query_params.update({"page": "dashboard"})
    st.switch_page("pages/dashboard.py")

st.title("🗺️ Nearest Hospitals & Pharmacies")

location = st.text_input("Enter your location (City/Address)")
radius = st.slider("Search radius (meters)", 1000, 10000, 3000, 500)

if st.button("Show Map"):
    try:
        geolocator = Nominatim(user_agent="health_ai_app", timeout=10)
        loc = geolocator.geocode(location)

        if loc:
            st.success(f"📍 Location found: {loc.address}")
            lat, lon = loc.latitude, loc.longitude
        else:
            st.error("❌ Location not found. Showing default Hyderabad.")
            lat, lon = 17.3850, 78.4867  # fallback

    except Exception:
        st.error("⚠️ Error fetching location. Showing default Hyderabad.")

        lat, lon = 17.3850, 78.4867

    # ---- Build map ----
    m = folium.Map(location=[lat, lon], zoom_start=14)
    folium.Marker([lat, lon], tooltip="📍 Your Location", icon=folium.Icon(color="blue")).add_to(m)

    # ---- Overpass API ----
    overpass_url = "https://overpass-api.de/api/interpreter"
    query = f"""
    [out:json];
    (
      node["amenity"="hospital"](around:{radius},{lat},{lon});
      node["amenity"="pharmacy"](around:{radius},{lat},{lon});
    );
    out;
    """
    places_list = []
    try:
        response = requests.get(overpass_url, params={'data': query}, timeout=20)

        if response.status_code == 200:
            data = response.json()
            st.write("📊 Nearby places found:", len(data.get("elements", [])))

            for place in data.get("elements", []):
                name = place["tags"].get("name", "Unknown")
                plat, plon = place["lat"], place["lon"]
                amenity = place["tags"].get("amenity")
                distance = round(geodesic((lat, lon), (plat, plon)).km, 2)

                # Add marker on map
                if amenity == "hospital":
                    folium.Marker([plat, plon], tooltip=f"🏥 {escape(name)}", icon=folium.Icon(color="red")).add_to(m)
                elif amenity == "pharmacy":
                    folium.Marker([plat, plon], tooltip=f"💊 {escape(name)}", icon=folium.Icon(color="green")).add_to(m)

                # Save for list view
                places_list.append({
                    "Name": name,
                    "Type": "Hospital" if amenity == "hospital" else "Pharmacy",
                    "Distance (km)": distance
                })
        else:
            st.error("⚠️ Overpass API error. Showing only your location.")

    except Exception:
        st.error("❌ Overpass API failed. Showing only your location.")


    # ---- Save map in session so it persists ----
    st.session_state["map_obj"] = m
    st.session_state["places_list"] = places_list

# ---- Display map if exists ----
if "map_obj" in st.session_state:
    st_folium(st.session_state["map_obj"], width=700, height=500)

    # ---- Show List View ----
    if "places_list" in st.session_state and st.session_state["places_list"]:
        st.markdown("### 📋 Nearby Hospitals & Pharmacies")
        df = pd.DataFrame(st.session_state["places_list"])
        st.dataframe(df, use_container_width=True)
    else:
        st.info("ℹ️ No hospitals or pharmacies found in this area.")
