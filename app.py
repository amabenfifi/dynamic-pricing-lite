import streamlit as st
import pandas as pd
import requests
from datetime import datetime, timedelta
import folium
from streamlit_folium import st_folium

# --- CONFIGURATION ---
st.set_page_config(page_title="Dynamic Pricing Lite", page_icon="⛳", layout="wide")

# --- BACKEND LOGIC ---
def get_weather_data(lat, lon, date_str):
    """
    Fetches real weather forecast from Open-Meteo API (Free).
    """
    try:
        url = f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}&daily=precipitation_sum,temperature_2m_max&timezone=auto&start_date={date_str}&end_date={date_str}"
        response = requests.get(url).json()
        
        if "daily" in response:
            rain = response['daily']['precipitation_sum'][0]
            temp = response['daily']['temperature_2m_max'][0]
            return rain, temp
        return 0, 20 # Fallback
    except Exception:
        return 0, 20

def calculate_price(base_price, date_obj, hour, rain, temp):
    multiplier = 1.0
    reasoning = []

    # 1. TIME FACTORS
    is_weekend = date_obj.weekday() >= 5
    if is_weekend:
        if 8 <= hour <= 11:
            multiplier += 0.25
            reasoning.append("High Demand (Weekend Morning)")
        else:
            multiplier += 0.10
            reasoning.append("Weekend Rate")
    else:
        if hour < 8 or hour > 15:
            multiplier -= 0.15
            reasoning.append("Off-Peak Hours")

    # 2. WEATHER FACTORS
    if rain > 2.0:
        multiplier -= 0.20
        reasoning.append(f"Rain Forecast ({rain}mm)")
    
    if temp < 10.0:
        multiplier -= 0.10
        reasoning.append(f"Cold Weather ({temp}°C)")
    elif temp > 35.0:
        multiplier -= 0.15
        reasoning.append(f"High Heat ({temp}°C)")

    final_price = round(base_price * multiplier, 2)
    return final_price, multiplier, ", ".join(reasoning)

# --- FRONTEND UI ---

st.title("⛳ Dynamic Pricing Lite")
st.markdown("Click on the map to select a Golf Course, then check the price.")

# --- SECTION 1: THE MAP ---
col_map, col_settings = st.columns([2, 1])

with col_map:
    st.subheader("1. Select Location")
    # Default Map Center (Batna)
    m = folium.Map(location=[35.55, 6.17], zoom_start=6)
    
    # Add click functionality
    m.add_child(folium.LatLngPopup())
    
    # Render the map
    map_data = st_folium(m, height=400, width=700)

# Logic to handle map click
if map_data and map_data['last_clicked']:
    clicked_lat = map_data['last_clicked']['lat']
    clicked_lon = map_data['last_clicked']['lng']
    st.success(f"Selected Location: {clicked_lat:.4f}, {clicked_lon:.4f}")
else:
    clicked_lat = 35.55
    clicked_lon = 6.17

with col_settings:
    st.subheader("2. Course Settings")
    # Use the clicked coordinates
    lat = st.number_input("Latitude", value=clicked_lat, format="%.4f")
    lon = st.number_input("Longitude", value=clicked_lon, format="%.4f")
    base_price = st.number_input("Standard Green Fee (€)", value=50.0)

st.divider()

# --- SECTION 2: THE PRICING ENGINE ---
st.subheader("3. Check Pricing")

check_date = st.date_input("Select Date", datetime.now() + timedelta(days=1))
check_time = st.slider("Select Hour", 6, 19, 9)

if st.button("Analyze Price"):
    # 1. Get Weather for the coordinates from the map
    rain, temp = get_weather_data(lat, lon, str(check_date))
    
    # 2. Calculate Price
    final_p, mult, reasons = calculate_price(base_price, check_date, check_time, rain, temp)
    
    # 3. Display
    c1, c2, c3 = st.columns(3)
    c1.metric("Weather Forecast", f"{temp}°C", f"{rain}mm Rain", delta_color="inverse")
    c2.metric("Price Multiplier", f"{int(mult*100)}%", "Adjustment")
    c3.metric("Recommended Price", f"€{final_p}", f"{final_p - base_price:+.2f}")
    
    st.info(f"**Strategy Applied:** {reasons}")