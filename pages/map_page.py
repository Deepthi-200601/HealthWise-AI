from design import setup, navigation
from security import require_login, private_input
from html import escape
import streamlit as st
import folium
from streamlit_folium import st_folium
from geopy.geocoders import Nominatim
from geopy.exc import GeocoderServiceError, GeocoderTimedOut
from geopy.distance import geodesic
import requests
import pandas as pd

setup(st, "Find Care")
require_login(st)
navigation(st, "Find Care")
st.title("Find Care")
st.write("Find nearby hospitals and pharmacies.")
with st.container(key="search"), st.form("facility_search", border=False):
    left, right = st.columns(2)
    with left:
        location = st.text_input("City or neighborhood", placeholder="HITEC City, Hyderabad", max_chars=100).strip()
    with right:
        radius = st.slider("Search radius (meters)", 1000, 10000, 3000, 500)
    st.caption("Public places only. Nominatim gets your search, Overpass gets the area, and tiles load externally.")
    submitted = st.form_submit_button("Show map", type="primary", icon=":material/search:")


def lookup(lat, lon, radius):
    query = f"""
    [out:json][timeout:20];
    nwr["amenity"~"^(hospital|pharmacy)$"](around:{radius},{lat},{lon});
    out center;
    """
    try:
        response = requests.get(
            "https://overpass-api.de/api/interpreter",
            params={"data": query},
            headers={
                "User-Agent": "HealthWiseAI/1.0 (+https://github.com/Deepthi-200601/HealthWise-AI)",
                "Accept": "application/json",
            },
            timeout=(6, 30), allow_redirects=False,
        )
        if response.status_code in (403, 406):
            return [], f"Overpass rejected the request (HTTP {response.status_code}). Avoid repeated searches."
        if response.status_code == 429:
            return [], "Overpass rate limit reached (HTTP 429). Wait before searching again."
        if response.status_code != 200:
            return [], f"Facility lookup failed (HTTP {response.status_code}). Try again later."
        data = response.json()
        if data.get("remark") or not isinstance(data["elements"], list):
            return [], "The map service returned incomplete results. Try again later."
    except requests.exceptions.Timeout:
        return [], "Facility lookup timed out. Try a smaller radius."
    except ValueError:
        return [], "The map service returned invalid JSON. Try again later."
    except requests.exceptions.RequestException:
        return [], "Could not reach the facility service. Check your connection and retry."
    except (AttributeError, KeyError, TypeError):
        return [], "Unexpected map service response. Try again later."

    rows = []
    skipped = 0
    for item in data["elements"]:
        try:
            point = item.get("center") or item
            coords = (float(point["lat"]), float(point["lon"]))
            if not (-90 <= coords[0] <= 90 and -180 <= coords[1] <= 180):
                raise ValueError
            tags = item["tags"]
            kind = {"hospital": "Hospital", "pharmacy": "Pharmacy"}[tags["amenity"]]
            rows.append({
                "Name": str(tags.get("name") or f"Unnamed {kind.lower()}"),
                "Type": kind,
                "Distance (km)": geodesic((lat, lon), coords).km,
                "coords": coords,
            })
        except (AttributeError, KeyError, TypeError, ValueError, OverflowError):
            skipped += 1
    rows.sort(key=lambda row: row["Distance (km)"])
    return rows, f"Skipped {skipped} invalid facility records." if skipped else None


if submitted and (not location or len(location) > 100 or private_input(location) or not location.isprintable()):
    st.warning("Enter a public place without personal details. Any map below is from the previous search.")
elif submitted:
    lat, lon = 17.385, 78.4867
    address = "Hyderabad (default)"
    warning = None
    try:
        loc = Nominatim(user_agent="health_ai_app", timeout=10).geocode(location)
        if loc:
            lat, lon, address = loc.latitude, loc.longitude, loc.address
        else:
            warning = "Location not found. Showing Hyderabad instead."
    except GeocoderTimedOut:
        warning = "Location search timed out. Showing Hyderabad instead."
    except GeocoderServiceError:
        warning = "Location service failed. Showing Hyderabad instead."

    rows, error = lookup(lat, lon, radius)
    for row in rows:
        row["Distance (km)"] = round(row["Distance (km)"], 2)
    st.session_state.update(map_center=[lat, lon], map_radius=radius, places_list=rows,
                            map_warning=warning, map_error=error,
                            map_caption=f"{address} · {radius} m radius", map_filter=None)

if "map_center" in st.session_state:
    state = st.session_state
    if state.map_warning:
        st.warning(state.map_warning)
    st.text(state.map_caption)
    if state.map_error:
        st.error(state.map_error)
    elif not state.places_list:
        st.info("OpenStreetMap returned no hospitals or pharmacies in this area.")
    choice = st.radio("Facility type", ["All", "Hospitals", "Pharmacies"], horizontal=True)
    kind = {"Hospitals": "Hospital", "Pharmacies": "Pharmacy"}.get(choice)
    visible = [row for row in state.places_list if not kind or row["Type"] == kind]
    if state.map_filter != choice:
        center = state.map_center
        m = folium.Map(location=center, zoom_start=14)
        folium.Marker(center, tooltip="Search center", icon=folium.Icon(color="blue", icon="screenshot")).add_to(m)
        folium.Circle(center, radius=state.map_radius, color="#006B60", weight=2,
                      fill=True, fill_opacity=0.05).add_to(m)
        reach = geodesic(meters=float(state.map_radius))
        m.fit_bounds([list(reach.destination(center, bearing)[:2])
                      for bearing in (0, 90, 180, 270)], padding=(15, 15))
        for row in visible:
            hospital = row["Type"] == "Hospital"
            icon = folium.Icon(color="red" if hospital else "green", prefix="fa",
                               icon="hospital-o" if hospital else "medkit")
            label = escape(row["Name"]).replace(chr(96), "&#96;").replace("$", "&#36;")
            folium.Marker(row["coords"], tooltip=label, icon=icon).add_to(m)
        state.map_obj = m
        state.map_filter = choice
    map_panel, list_panel = st.columns([1.45, 1], gap="medium")
    with map_panel:
        st_folium(state.map_obj, key="facility_map", height=490,
                  use_container_width=True, returned_objects=[])
        st.caption("Red · Hospital     /     Green · Pharmacy     /     Blue · Search center")
    with list_panel, st.container(key="results"):
        st.subheader("Nearby facilities")
        if visible:
            st.caption(f"{len(visible)} results · Straight-line distance from the search center")
            df = pd.DataFrame(visible, columns=["Name", "Type", "Distance (km)"])
            st.dataframe(df, width="stretch", height=370, hide_index=True,
                         column_config={"Distance (km)": st.column_config.NumberColumn("Distance", format="%.2f km")})
        elif state.places_list:
            st.info("No facilities match this filter. Select All to see every result.")
        elif state.map_error:
            st.caption("Facility information is unavailable.")
        else:
            st.caption("Try a wider search radius.")
