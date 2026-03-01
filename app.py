import streamlit as st
import streamlit.components.v1 as components
import folium
from streamlit_folium import st_folium
from loop_groceries import find_loop_groceries
import random
import base64

st.set_page_config(layout="wide")

# Base 64
def get_base64_image(image_path):
    with open(image_path, "rb") as img_file:
        return base64.b64encode(img_file.read()).decode()

logo_base64 = get_base64_image("splitcart_logo.png")


# Style
st.markdown("""
<style>
.block-container { padding-top: 0rem; }

.stApp {
    background: linear-gradient(135deg, #FFF8DC, #FFD54F);
}

h2, h3 {
    color: #222;
}

.stButton > button {
    background-color: #FBC02D;
    color: black;
    font-weight: 600;
    border-radius: 12px;
    padding: 12px 20px;
    border: none;
}
</style>
""", unsafe_allow_html=True)


# Css
components.html(f"""
<style>
.wrapper {{
    display: flex;
    justify-content: center;
    padding: 40px 0 30px 0;
}}

.hero {{
    position: relative;
    width: 85%;
    max-width: 1100px;
    background: linear-gradient(135deg, #FFE082, #FBC02D);
    padding: 30px 40px;
    border-radius: 30px;
    overflow: hidden;
    box-shadow: 0 25px 60px rgba(0,0,0,0.15);

    display: flex;
    align-items: center;
    justify-content: space-between;

    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
}}

.hero-text {{
    max-width: 60%;
}}

.hero-title {{
    font-size: 48px;
    font-weight: 700;
    color: #111;
    line-height: 1.15;
}}

.hero-subtitle {{
    font-size: 16px;
    margin-top: 18px;
    color: rgba(0,0,0,0.75);
}}

.hero-logo img {{
    width: 300px;
}}

.banana {{
    position: absolute;
    font-size: 28px;
    animation: float 6s ease-in-out infinite;
    opacity: 0.5;
}}

.banana:nth-child(1) {{ top: 15%; right: 25%; }}
.banana:nth-child(2) {{ bottom: 15%; right: 15%; }}
.banana:nth-child(3) {{ top: 10%; left: 10%; }}

@keyframes float {{
    0% {{ transform: translateY(0px); }}
    50% {{ transform: translateY(-14px); }}
    100% {{ transform: translateY(0px); }}
}}
</style>

<div class="wrapper">
  <div class="hero">

    <div class="banana">🍌</div>
    <div class="banana">🍌</div>
    <div class="banana">🍌</div>

    <div class="hero-text">
        <div class="hero-title">
            Split the costs,<br>
            feel the deal.
        </div>

        <div class="hero-subtitle">
            Easy way for any college student to get all the groceries they need while getting the best deals.
            <b>For college students by college students.</b>
        </div>
    </div>

    <div class="hero-logo">
        <img src="data:image/png;base64,{logo_base64}">
    </div>

  </div>
</div>
""", height=280)

# Mapping
if "map_obj" not in st.session_state:
    st.session_state.map_obj = None

if "results" not in st.session_state:
    st.session_state.results = None

# Question Input
st.markdown("## Chicago Loop Only")

with st.form("search_form"):
    address = st.text_input("Address", placeholder="1 E Jackson Blvd")
    radius_km = st.slider("Radius (km)", min_value=0.1, max_value=2.0, value=0.5, step=0.1)
    product_query = st.text_input("Items (comma separated)", placeholder="milk, bread")
    submitted = st.form_submit_button("Finding the cheapest options near you", use_container_width=True)

# Ifs and Mapping Interaction
if submitted:

    st.session_state.map_obj = None
    st.session_state.results = None

    if not address.strip():
        st.warning("Please enter an address.")
        st.stop()

    if not product_query.strip():
        st.warning("Please enter at least one item.")
        st.stop()

    result = find_loop_groceries(address, radius_km)

    if not result["ok"]:
        st.error(result["error"])
        st.stop()

    center = result["center"]
    stores = result["stores"]

    filtered_stores = []

    for s in stores:
        name = s["name"].lower()
        if (
            "target" in name
            or "whole foods" in name
            or "trader joe" in name
        ):
            filtered_stores.append(s)

    st.success(f"There are {len(filtered_stores)} grocery stores within this radius.")

    if not filtered_stores:
        st.warning("No Target, Whole Foods, or Trader Joe’s found in this radius.")
        st.stop()

    items = [i.strip() for i in product_query.split(",") if i.strip()]
    store_results = []

    for s in filtered_stores:

        total = 0
        product_data = []

        for item in items:

            if "target" in s["name"].lower():
                base_price = 2.99
            elif "whole foods" in s["name"].lower():
                base_price = 3.49
            elif "trader joe" in s["name"].lower():
                base_price = 2.79
            else:
                continue

            price = round(base_price + random.uniform(-0.5, 0.75), 2)
            total += price

            product_data.append({
                "item": item,
                "price": price
            })

        store_results.append({
            "store": s,
            "total": round(total, 2),
            "products": product_data
        })

    store_results.sort(key=lambda x: (x["total"], x["store"]["distance_m"]))
    st.session_state.results = store_results

    m = folium.Map(
        location=[center["lat"], center["lon"]],
        zoom_start=15
    )

    folium.Marker(
        [center["lat"], center["lon"]],
        popup=result.get("geocoded_address"),
        icon=folium.Icon(color="blue", icon="star")
    ).add_to(m)

    folium.Circle(
        location=[center["lat"], center["lon"]],
        radius=radius_km * 1000,
        color="blue",
        fill=True,
        fill_opacity=0.15
    ).add_to(m)

    for entry in store_results:
        s = entry["store"]
        is_cheapest = entry == store_results[0]
        color = "green" if is_cheapest else "red"

        folium.Marker(
            [s["lat"], s["lon"]],
            popup=f"{s['name']} — ${entry['total']}",
            icon=folium.Icon(color=color)
        ).add_to(m)

    st.session_state.map_obj = m

# Screen Display
if st.session_state.map_obj:
    st.markdown("## Your Loop Bubble")
    st_folium(
        st.session_state.map_obj,
        use_container_width=True,
        height=520,
        key="loop_map",
        returned_objects=[]
    )

if st.session_state.results:

    st.markdown("## Cheapest Nearby Options")

    results = st.session_state.results
    cheapest = results[0]

    for entry in results:
        s = entry["store"]
        is_cheapest = entry == cheapest

        if is_cheapest:
            st.success(f"{s['name']} — ${entry['total']} (Cheapest)")
        else:
            st.markdown(f"### {s['name']} — ${entry['total']}")

        st.markdown(f"Address: {s.get('address', 'Address not available')}")
        st.markdown(f"Distance: {s['distance_m']} m")

        for product in entry["products"]:
            st.markdown(
                f"- **{product['item']}** — ${product['price']}"
            )

        st.markdown("---")