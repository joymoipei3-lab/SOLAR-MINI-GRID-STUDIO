"""
app.py - Solar Mini-Grid Sizing Studio (GUI)
Run with:  python -m streamlit run app.py
"""
import hashlib
import inspect
import json
import math
import os

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import appliance_db
import economics
import report
import simulation
import sizing
import solar_data
import ui
import vision

st.set_page_config(page_title="Solar Mini-Grid Sizing Studio", page_icon="☀️", layout="wide")
st.markdown(ui.CSS, unsafe_allow_html=True)
st.markdown("""
<style>
@keyframes spin {from {transform: rotate(0deg);} to {transform: rotate(360deg);}}
@keyframes flow {from {stroke-dashoffset: 24;} to {stroke-dashoffset: 0;}}
@keyframes fadeUp {from {opacity: 0; transform: translateY(12px);} to {opacity: 1; transform: none;}}
@keyframes pulse {0%,100% {opacity: .6;} 50% {opacity: 1;}}
.sun-rays {transform-origin: 60px 70px; animation: spin 20s linear infinite;}
.flow {stroke-dasharray: 6 6; animation: flow 1s linear infinite;}
.glow {animation: pulse 2.5s ease-in-out infinite;}
div[data-testid="stMetric"] {animation: fadeUp .6s ease both;}
</style>
<svg viewBox="0 0 640 140" width="100%" height="140" xmlns="http://www.w3.org/2000/svg">
<g class="sun-rays" stroke="#f5a623" stroke-width="3" stroke-linecap="round">
<line x1="60" y1="30" x2="60" y2="40"/>
<line x1="60" y1="30" x2="60" y2="40" transform="rotate(45 60 70)"/>
<line x1="60" y1="30" x2="60" y2="40" transform="rotate(90 60 70)"/>
<line x1="60" y1="30" x2="60" y2="40" transform="rotate(135 60 70)"/>
<line x1="60" y1="30" x2="60" y2="40" transform="rotate(180 60 70)"/>
<line x1="60" y1="30" x2="60" y2="40" transform="rotate(225 60 70)"/>
<line x1="60" y1="30" x2="60" y2="40" transform="rotate(270 60 70)"/>
<line x1="60" y1="30" x2="60" y2="40" transform="rotate(315 60 70)"/>
</g>
<circle class="glow" cx="60" cy="70" r="18" fill="#f5a623"/>
<line class="flow" x1="95" y1="70" x2="185" y2="70" stroke="#f5a623" stroke-width="3"/>
<rect x="190" y="45" width="80" height="50" rx="4" fill="#2b6cb0"/>
<line class="flow" x1="275" y1="70" x2="325" y2="70" stroke="#f5a623" stroke-width="3"/>
<rect x="330" y="50" width="70" height="40" rx="4" fill="#2f9e44"/>
<rect x="400" y="62" width="6" height="16" fill="#2f9e44"/>
<line class="flow" x1="410" y1="70" x2="470" y2="70" stroke="#f5a623" stroke-width="3"/>
<polygon points="475,70 515,38 555,70" fill="#e8590c"/>
<rect x="485" y="70" width="60" height="32" fill="#e8590c"/>
<g font-size="11" fill="#888" text-anchor="middle">
<text x="60" y="125">Sun</text><text x="230" y="125">PV panels</text><text x="365" y="125">Battery</text><text x="515" y="125">Load</text>
</g>
</svg>
""", unsafe_allow_html=True)


def show(fn, *args, **kwargs):
    """Call a Streamlit element full-width, whichever API name this version uses."""
    try:
        params = inspect.signature(fn).parameters
    except (TypeError, ValueError):
        params = {}
    if "width" in params:
        kwargs["width"] = "stretch"
    elif "use_container_width" in params:
        kwargs["use_container_width"] = True
    return fn(*args, **kwargs)


@st.cache_data(ttl=86400, show_spinner=False)
def get_solar(lat, lon):
    return solar_data.fetch_monthly_psh(lat, lon)     # errors are raised, so they are not cached


COLS = ["name", "quantity", "power", "hours", "start", "duty", "surge", "source", "confidence"]
EMPTY = pd.DataFrame({
    "name": pd.Series(dtype="str"), "quantity": pd.Series(dtype="float64"),
    "power": pd.Series(dtype="float64"), "hours": pd.Series(dtype="float64"),
    "start": pd.Series(dtype="float64"), "duty": pd.Series(dtype="float64"),
    "surge": pd.Series(dtype="float64"), "source": pd.Series(dtype="str"),
    "confidence": pd.Series(dtype="str"),
})
if "appliances" not in st.session_state:
    st.session_state.appliances = EMPTY.copy()


def current_table():
    """Latest table including the user's edits."""
    return st.session_state.get("current", st.session_state.appliances)


def set_table(df):
    st.session_state.appliances = df.reset_index(drop=True)
    st.session_state.pop("editor", None)       # reset editor state for the new data
    st.session_state.pop("current", None)


def clean_table(df):
    apps, problems = [], []
    for _, row in df.iterrows():
        name = str(row.get("name", "")).strip()
        if not name or name.lower() in ("nan", "none"):
            continue
        try:
            qty = int(round(float(row["quantity"])))
            power, hours = float(row["power"]), float(row["hours"])
            if any(math.isnan(x) for x in (qty, power, hours)):
                raise ValueError
        except (ValueError, TypeError):
            problems.append(f"'{name}': quantity, power and hours must be filled in.")
            continue
        t = appliance_db.lookup(name) or {}

        def val(key, fallback):
            v = row.get(key)
            return fallback if v is None or pd.isna(v) else float(v)

        start = val("start", appliance_db.default_start(name, hours))
        duty = val("duty", t.get("duty", 1.0))
        surge = val("surge", t.get("surge", 1.0))
        if not sizing.validate_appliance(qty, power, hours, duty):
            problems.append(f"'{name}': quantity and power must be above 0, hours 0-24, duty cycle 0-1.")
            continue
        apps.append({"name": name, "quantity": qty, "power": power, "hours": hours,
                     "start": start, "duty": duty, "surge": max(1.0, surge)})
    return apps, problems


# =========================== HERO ===========================
st.markdown(ui.hero(), unsafe_allow_html=True)

# =========================== SIDEBAR ===========================
with st.sidebar:
    st.header("⚙️ Settings")
    import vision
    api_key = st.text_input("Gemini API key (optional)", type="password",
                            help="Leave empty to use the app's built-in key.")
    if not api_key and vision.server_key_available():
        api_key = "server"
    st.subheader("Technical assumptions")
    d = sizing.DEFAULT_ASSUMPTIONS
    batt_name = st.selectbox("Battery chemistry", list(economics.BATTERY_TYPES))
    batt = dict(economics.BATTERY_TYPES[batt_name])
    if batt_name.startswith("Custom"):
        dod = st.number_input("Battery depth of discharge", 0.3, 1.0, d["battery_dod"], 0.05)
    else:
        dod = batt["dod"]
        st.caption(f"Depth of discharge fixed at {dod:.0%} for this chemistry.")
    derating = st.number_input("PV derating factor", 0.4, 1.0, d["pv_derating_factor"], 0.01)
    inv_eff = st.number_input("Inverter efficiency", 0.7, 1.0, d["inverter_efficiency"], 0.01)
    autonomy = st.number_input("Days of autonomy", 1, 5, d["autonomy_days"], 1)
    safety = st.number_input("Safety factor", 1.0, 2.0, d["safety_factor"], 0.05)
    panel = st.number_input("Panel rating (W)", 100, 800, d["panel_rating"], 10)
    voltage = st.selectbox("System voltage (V)", [12, 24, 48, 96], index=2)
    peak_label = st.radio("Peak load method",
                          ["All appliances on (conservative, original)", "From hourly load profile"])
    with st.expander("💰 Cost assumptions (USD)"):
        costs = {
            "pv_per_wp": st.number_input("PV modules ($/Wp)", 0.1, 2.0, 0.35, 0.05),
            "inverter_per_w": st.number_input("Inverter ($/W)", 0.05, 1.0, 0.25, 0.05),
            "controller_per_a": st.number_input("Charge controller ($/A)", 1.0, 20.0, 6.0, 0.5),
            "bos_fraction": st.number_input("Installation & BOS (fraction of equipment)", 0.0, 1.0, 0.25, 0.05),
            "discount_rate": st.number_input("Discount rate", 0.01, 0.30, 0.08, 0.01),
            "project_life": st.number_input("Project life (years)", 5, 30, 20, 1),
            "diesel_price_l": st.number_input("Diesel price ($/litre)", 0.5, 4.0, 1.30, 0.05),
        }
        batt["cost_kwh"] = st.number_input("Battery ($/kWh)", 50.0, 1000.0, float(batt["cost_kwh"]), 10.0,
                                           key=f"bc_{batt_name}")
        batt["life"] = st.number_input("Battery life (years)", 2, 20, int(batt["life"]), 1, key=f"bl_{batt_name}")

# =========================== 1. SITE ===========================
st.markdown(ui.section(1, "Site & solar resource",
                       "Real irradiance data for the location (NASA POWER) sets the peak sun hours."),
            unsafe_allow_html=True)
c_left, c_right = st.columns([1, 1.5])
monthly, site_name = None, "Manual entry"
with c_left:
    site_choice = st.selectbox("Location", list(solar_data.PRESETS) + ["Custom coordinates"])
    if site_choice == "Custom coordinates":
        lat = st.number_input("Latitude", -90.0, 90.0, -0.09, 0.01, format="%.4f")
        lon = st.number_input("Longitude", -180.0, 180.0, 34.77, 0.01, format="%.4f")
        site_name = f"{lat:.3f}, {lon:.3f}"
    else:
        lat, lon = solar_data.PRESETS[site_choice]
        site_name = site_choice
    basis = st.radio("Design basis", ["Worst month (conservative)", "Annual average", "Enter manually"])
    if basis != "Enter manually":
        try:
            with st.spinner("Fetching solar data..."):
                monthly = get_solar(lat, lon)
        except Exception as e:
            st.warning(f"Could not reach the solar data service ({e}). Enter peak sun hours manually.")
    if monthly and basis != "Enter manually":
        psh = solar_data.design_psh(monthly, "annual" if basis == "Annual average" else "worst")
        psh_label = f"{basis}: {psh:.2f} kWh/m2/day (NASA POWER)"
    else:
        psh = st.number_input("Peak sun hours (h/day)", 1.0, 9.0, 5.0, 0.1)
        psh_label = f"Manual: {psh:.2f} h/day"
    st.markdown(ui.card("☀️", "Design peak sun hours", f"{psh:.2f} h/day", psh_label, "orange"),
                unsafe_allow_html=True)
with c_right:
    if monthly:
        vals = [monthly[m] for m in solar_data.MONTHS]
        low = min(vals)
        colors = [ui.ORANGE if v == low else ui.AMBER for v in vals]
        fig = go.Figure(go.Bar(x=[m.title() for m in solar_data.MONTHS], y=vals, marker_color=colors,
                               text=[f"{v:.1f}" for v in vals], textposition="outside"))
        fig.update_layout(title=f"Monthly solar resource: {site_name} (kWh/m²/day)",
                          yaxis=dict(range=[0, max(vals) * 1.2]))
        show(st.plotly_chart, ui.style_fig(fig, 300, False), key="monthly_chart")
    else:
        st.markdown(ui.note("Monthly solar data will appear here once a location is selected and the "
                            "data service is reachable."), unsafe_allow_html=True)

assumptions = {
    "peak_sun_hours": psh, "pv_derating_factor": derating, "battery_dod": dod,
    "inverter_efficiency": inv_eff, "autonomy_days": autonomy, "safety_factor": safety,
    "panel_rating": panel, "system_voltage": voltage,
    "peak_method": "all_on" if peak_label.startswith("All") else "profile",
    "inverter_surge_ratio": d["inverter_surge_ratio"],
}

# =========================== 2. PHOTOS ===========================
st.markdown(ui.section(2, "Photograph the appliances",
                       "Upload photos or use the camera. The AI identifies each appliance and reads nameplates."),
            unsafe_allow_html=True)
tab_up, tab_cam = st.tabs(["📁 Upload photos", "📷 Take a photo"])
images = []
with tab_up:
    files = st.file_uploader("Choose one or more photos", type=["jpg", "jpeg", "png", "webp"],
                             accept_multiple_files=True)
    for f in files or []:
        images.append(f.getvalue())
with tab_cam:
    shot = st.camera_input("Take a picture of an appliance")
    if shot is not None:
        images.append(shot.getvalue())

if images:
    cols = st.columns(min(len(images), 5))
    for i, raw in enumerate(images):
        show(cols[i % len(cols)].image, raw, caption=f"Photo {i + 1}")

b1, b2, b3, _ = st.columns([1.3, 1.3, 1, 2])
if b1.button("🔍 Identify appliances", type="primary", disabled=not images):
    if not api_key:
        st.error("Enter your Anthropic API key in the sidebar, or add appliances manually below.")
    else:
        with st.spinner("Analysing photos..."):
            try:
                found = vision.identify_appliances(images, api_key)
                if not found:
                    st.warning("No appliances were detected. Try clearer photos or add them manually.")
                else:
                    set_table(pd.concat([current_table(), pd.DataFrame(found)[COLS]], ignore_index=True))
                    st.success(f"Detected {len(found)} appliance type(s). Please check them below.")
            except Exception as e:
                st.error(f"Could not analyse the photos: {e}")
if b2.button("📋 Load sample community"):
    sample = pd.DataFrame([appliance_db.make_row(n, q) for n, q in appliance_db.SAMPLE_COMMUNITY])[COLS]
    set_table(sample)
if b3.button("🗑️ Clear list"):
    set_table(EMPTY.copy())

# =========================== 3. TABLE ===========================
st.markdown(ui.section(3, "Check and edit the load",
                       "Confirm quantity, power, hours of use and when each appliance runs."),
            unsafe_allow_html=True)
st.markdown(ui.note(
    "<b>Photos cannot show how long an appliance runs</b>, so please check <b>hours per day</b> and "
    "<b>start hour</b>. <b>Duty cycle</b> is the fraction of time the appliance really draws its rated power "
    "(a fridge compressor is about 0.4). <b>Surge</b> is the motor starting multiplier. "
    "Rows marked 'Typical value' are estimates; replace them with nameplate values when known."),
    unsafe_allow_html=True)
edited = show(st.data_editor, st.session_state.appliances, num_rows="dynamic", key="editor",
              column_config={
                  "name": st.column_config.TextColumn("Appliance"),
                  "quantity": st.column_config.NumberColumn("Qty", min_value=1, step=1, default=1),
                  "power": st.column_config.NumberColumn("Power each (W)", min_value=0.0),
                  "hours": st.column_config.NumberColumn("Hours/day", min_value=0.0, max_value=24.0),
                  "start": st.column_config.NumberColumn("Start hour (0-23)", min_value=0, max_value=23, step=1),
                  "duty": st.column_config.NumberColumn("Duty cycle", min_value=0.05, max_value=1.0, step=0.05),
                  "surge": st.column_config.NumberColumn("Surge x", min_value=1.0, max_value=10.0, step=0.5),
                  "source": st.column_config.TextColumn("Rating source", disabled=True),
                  "confidence": st.column_config.TextColumn("Confidence", disabled=True),
              })
st.session_state["current"] = edited

# =========================== 4. RESULTS ===========================
st.markdown(ui.section(4, "Design results",
                       "Sizing, load profile, reliability stress test, economics and explanation."),
            unsafe_allow_html=True)
if st.button("⚡ Calculate system design", type="primary"):
    st.session_state.calculated = True

if st.session_state.get("calculated"):
    appliances, problems = clean_table(edited)
    for p in problems:
        st.warning(p)
    if not appliances:
        st.error("No valid appliance data entered. Add appliances in Step 2 or 3.")
        st.stop()

    r = sizing.calculate_system(appliances, assumptions)
    tabs = st.tabs(["📊 Overview", "🕒 Load profile", "🧪 Reliability test",
                    "💰 Economics", "📈 Sensitivity", "🤖 Explainer", "📥 Export"])

    # ---- cloudy-day scenario controls live in the reliability tab, needed by export too ----
    with tabs[2]:
        k1, k2 = st.columns(2)
        cloudy_days = k1.slider("Consecutive cloudy days", 0, 4, 2)
        cloudy_pct = k2.slider("Sunshine on cloudy days (% of normal)", 10, 80, 30, 5)
    factors = [1.0] + [cloudy_pct / 100.0] * cloudy_days + [1.0]
    sim = simulation.simulate_system(r, assumptions, psh, factors)
    econ = economics.compute_economics(r, costs, batt)

    # ---------------- Overview ----------------
    with tabs[0]:
        method_txt = "all appliances on" if r["peak_method"] == "all_on" else "from load profile"
        row1 = st.columns(3)
        row1[0].markdown(ui.card("☀️", "Solar array", f"{r['number_of_panels']} x {r['panel_rating']} W",
                                 f"{r['actual_pv_capacity'] / 1000:.2f} kWp installed"), unsafe_allow_html=True)
        row1[1].markdown(ui.card("🔋", "Battery bank", f"{r['battery_wh'] / 1000:.2f} kWh",
                                 f"{r['battery_ah']:.0f} Ah at {r['voltage']} V", "navy"), unsafe_allow_html=True)
        row1[2].markdown(ui.card("🔌", "Inverter (min.)", f"{r['inverter'] / 1000:.2f} kW",
                                 "governed by motor surge" if r["surge_governs"] else "continuous rating",
                                 "orange"), unsafe_allow_html=True)
        row2 = st.columns(3)
        row2[0].markdown(ui.card("🎛️", "Charge controller (min.)", f"{r['controller']:.0f} A",
                                 f"at {r['voltage']} V", "teal"), unsafe_allow_html=True)
        row2[1].markdown(ui.card("⚡", "Daily energy", f"{r['daily_energy'] / 1000:.2f} kWh", "per day"),
                         unsafe_allow_html=True)
        row2[2].markdown(ui.card("📈", "Peak load", f"{r['peak_load'] / 1000:.2f} kW", method_txt, "navy"),
                         unsafe_allow_html=True)
        st.markdown("##### System architecture")
        st.markdown(ui.schematic(r), unsafe_allow_html=True)
        df = pd.DataFrame(appliances)
        df["energy"] = df["quantity"] * df["power"] * df["hours"] * df["duty"]
        fig = go.Figure(go.Pie(labels=df["name"], values=df["energy"], hole=0.55,
                               marker=dict(colors=ui.PALETTE), textinfo="label+percent"))
        fig.update_layout(title="Share of daily energy by appliance")
        show(st.plotly_chart, ui.style_fig(fig, 380, False), key="donut")

    # ---------------- Load profile ----------------
    with tabs[1]:
        wp = r["actual_pv_capacity"] * derating
        pv_curve = [wp * x for x in simulation.solar_shape(psh)]
        hrs = [f"{h:02d}:00" for h in range(24)]
        fig = go.Figure()
        fig.add_bar(x=hrs, y=r["load_profile"], name="Load (W)", marker_color=ui.NAVY)
        fig.add_scatter(x=hrs, y=pv_curve, name="PV output, design day (W)", mode="lines",
                        line=dict(color=ui.AMBER, width=3), fill="tozeroy", fillcolor="rgba(245,165,36,.18)")
        fig.update_layout(title="24-hour load profile vs PV output", yaxis_title="Power (W)")
        show(st.plotly_chart, ui.style_fig(fig, 400), key="profile")
        q1, q2, q3 = st.columns(3)
        q1.markdown(ui.card("🔌", "Peak, all appliances on", f"{r['peak_all_on'] / 1000:.2f} kW",
                            "original conservative method"), unsafe_allow_html=True)
        q2.markdown(ui.card("🕒", "Peak from load profile", f"{r['peak_profile'] / 1000:.2f} kW",
                            "accounts for when appliances run", "teal"), unsafe_allow_html=True)
        q3.markdown(ui.card("🚀", "Peak with largest motor start", f"{r['surge_peak'] / 1000:.2f} kW",
                            "used for the inverter surge check", "orange"), unsafe_allow_html=True)
        st.markdown(ui.note("Using the load profile instead of 'all appliances on' avoids oversizing the "
                            "inverter, because appliances that never run at the same time do not add up. "
                            "Select the method in the sidebar."), unsafe_allow_html=True)

    # ---------------- Reliability ----------------
    with tabs[2]:
        ok = sim["lpsp"] <= 0.01
        msg = (f"The design supplies {100 - sim['lpsp'] * 100:.1f}% of the load through this "
               f"{sim['days']}-day scenario. Minimum battery charge reached {sim['min_soc']:.0f}%."
               if ok else
               f"Unmet load is {sim['lpsp'] * 100:.1f}% over this {sim['days']}-day scenario "
               f"({sim['unmet_hours']} hours with shortfall). Consider more autonomy days, a larger "
               f"battery or more PV.")
        st.markdown(ui.verdict(ok, ("✅ " if ok else "⚠️ ") + msg), unsafe_allow_html=True)
        n = len(sim["pv"])
        ticks = list(range(0, n, 12))
        ttxt = [f"Day {i // 24 + 1} {i % 24:02d}:00" for i in ticks]
        fig = go.Figure()
        fig.add_scatter(x=list(range(n)), y=sim["pv"], name="PV (W)", mode="lines",
                        line=dict(color=ui.AMBER, width=2), fill="tozeroy", fillcolor="rgba(245,165,36,.2)")
        fig.add_scatter(x=list(range(n)), y=sim["load"], name="Load (W)", mode="lines",
                        line=dict(color=ui.NAVY, width=2))
        fig.add_scatter(x=list(range(n)), y=sim["soc"], name="Battery charge (%)", yaxis="y2",
                        mode="lines", line=dict(color=ui.TEAL, width=3))
        fig.update_layout(title="Hourly energy balance", yaxis_title="Power (W)",
                          yaxis2=dict(overlaying="y", side="right", range=[0, 105], title="Battery charge (%)",
                                      showgrid=False),
                          xaxis=dict(tickmode="array", tickvals=ticks, ticktext=ttxt, tickangle=-35))
        fig.add_hline(y=sim["soc_floor"], yref="y2", line_dash="dot", line_color=ui.ORANGE,
                      annotation_text="Minimum allowed charge")
        show(st.plotly_chart, ui.style_fig(fig, 430), key="sim")
        m1, m2, m3 = st.columns(3)
        m1.markdown(ui.card("📉", "Unmet load (LPSP)", f"{sim['lpsp'] * 100:.1f} %", "loss of power supply probability",
                            "orange"), unsafe_allow_html=True)
        m2.markdown(ui.card("🔋", "Lowest battery charge", f"{sim['min_soc']:.0f} %",
                            f"floor is {sim['soc_floor']:.0f} %", "teal"), unsafe_allow_html=True)
        m3.markdown(ui.card("⏱️", "Hours with shortfall", f"{sim['unmet_hours']}", f"of {n} simulated hours"),
                    unsafe_allow_html=True)

    # ---------------- Economics ----------------
    with tabs[3]:
        e1, e2, e3, e4 = st.columns(4)
        e1.markdown(ui.card("🏗️", "Capital cost", f"${econ['capex']:,.0f}", "equipment + installation"),
                    unsafe_allow_html=True)
        e2.markdown(ui.card("⚡", "LCOE: solar mini-grid", f"${econ['lcoe_solar']:.3f}/kWh",
                            f"over {econ['life']} years", "teal"), unsafe_allow_html=True)
        e3.markdown(ui.card("⛽", "LCOE: diesel generator", f"${econ['lcoe_diesel']:.3f}/kWh",
                            "same load, same period", "orange"), unsafe_allow_html=True)
        e4.markdown(ui.card("🌍", "CO₂ avoided", f"{econ['co2_avoided_t']:.1f} t/yr",
                            f"{econ['diesel_litres']:,.0f} litres diesel saved", "navy"), unsafe_allow_html=True)
        cc1, cc2 = st.columns(2)
        with cc1:
            fig = go.Figure(go.Pie(labels=list(econ["breakdown"]), values=list(econ["breakdown"].values()),
                                   hole=0.55, marker=dict(colors=ui.PALETTE), textinfo="label+percent"))
            fig.update_layout(title="Capital cost breakdown")
            show(st.plotly_chart, ui.style_fig(fig, 360, False), key="capex")
        with cc2:
            fig = go.Figure()
            fig.add_scatter(x=econ["years"], y=econ["cum_solar"], name="Solar mini-grid", mode="lines",
                            line=dict(color=ui.TEAL, width=3))
            fig.add_scatter(x=econ["years"], y=econ["cum_diesel"], name="Diesel generator", mode="lines",
                            line=dict(color=ui.ORANGE, width=3))
            fig.update_layout(title="Cumulative cost (USD, undiscounted)", xaxis_title="Year")
            show(st.plotly_chart, ui.style_fig(fig, 360), key="cumcost")
        if econ["crossover"] is not None and econ["crossover"] > 0:
            st.markdown(ui.verdict(True, f"✅ The solar system becomes cheaper than diesel from year "
                                         f"{econ['crossover']}."), unsafe_allow_html=True)
        elif econ["crossover"] == 0:
            st.markdown(ui.verdict(True, "✅ Solar is cheaper than diesel from the start."),
                        unsafe_allow_html=True)
        else:
            st.markdown(ui.verdict(False, "⚠️ Over this project life the diesel option stays cheaper "
                                          "under these cost assumptions."), unsafe_allow_html=True)
        st.caption("Unit costs are editable assumptions in the sidebar. Replace them with local quotations.")

    # ---------------- Sensitivity ----------------
    with tabs[4]:
        sc1, sc2 = st.columns(2)
        sweep = [3.0 + 0.5 * i for i in range(9)]
        pvs = [sizing.calculate_system(appliances, {**assumptions, "peak_sun_hours": s})["actual_pv_capacity"] / 1000
               for s in sweep]
        with sc1:
            fig = go.Figure(go.Scatter(x=sweep, y=pvs, mode="lines+markers",
                                       line=dict(color=ui.ORANGE, width=3)))
            fig.add_vline(x=psh, line_dash="dot", line_color=ui.NAVY, annotation_text="design value")
            fig.update_layout(title="PV array size vs peak sun hours", xaxis_title="Peak sun hours (h/day)",
                              yaxis_title="Installed PV (kWp)")
            show(st.plotly_chart, ui.style_fig(fig, 360, False), key="sens_psh")
        with sc2:
            days = [1, 2, 3, 4]
            kwh = [sizing.calculate_system(appliances, {**assumptions, "autonomy_days": x})["battery_wh"] / 1000
                   for x in days]
            fig = go.Figure(go.Bar(x=[f"{x} day(s)" for x in days], y=kwh, marker_color=ui.NAVY,
                                   text=[f"{v:.1f}" for v in kwh], textposition="outside"))
            fig.update_layout(title="Battery size vs days of autonomy", yaxis_title="Battery (kWh)",
                              yaxis=dict(range=[0, max(kwh) * 1.2]))
            show(st.plotly_chart, ui.style_fig(fig, 360, False), key="sens_aut")
        st.markdown(ui.note("A low solar month or extra cloudy days change the design noticeably. This is why the "
                            "worst-month design basis and the reliability test are included."),
                    unsafe_allow_html=True)

    # ---------------- Explainer ----------------
    sig = hashlib.md5(json.dumps([appliances, assumptions, psh], default=str, sort_keys=True).encode()).hexdigest()
    context = {
        "site": site_name, "solar_resource": psh_label, "appliances": appliances,
        "assumptions": assumptions,
        "results": {k: v for k, v in r.items() if k != "load_profile"},
        "reliability_test": {"cloudy_days": cloudy_days, "sunshine_on_cloudy_days_pct": cloudy_pct,
                             "unmet_load_pct": round(sim["lpsp"] * 100, 2), "lowest_battery_pct": round(sim["min_soc"], 1)},
        "economics": {"capex_usd": round(econ["capex"]), "lcoe_solar": round(econ["lcoe_solar"], 3),
                      "lcoe_diesel": round(econ["lcoe_diesel"], 3), "co2_avoided_t_per_year": round(econ["co2_avoided_t"], 1)},
    }
    with tabs[5]:
        mode = st.radio("Explanation type", ["Standard (offline)", "AI-written (plain language)"], horizontal=True)
        if mode == "Standard (offline)":
            for title, text in sizing.explain_results(r):
                st.markdown(f"**{title}**")
                st.write(text)
        else:
            if not api_key:
                st.error("Enter your Anthropic API key in the sidebar to use the AI explanation.")
            else:
                if st.session_state.get("ai_sig") != sig:
                    with st.spinner("Writing explanation..."):
                        try:
                            st.session_state.ai_text = vision.ai_explanation(
                                {k: v for k, v in r.items() if k != "load_profile"}, assumptions, appliances,
                                api_key, extra={k: context[k] for k in ("site", "solar_resource", "reliability_test", "economics")})
                            st.session_state.ai_sig = sig
                        except Exception as e:
                            st.error(f"Could not generate the explanation: {e}")
                if st.session_state.get("ai_sig") == sig:
                    st.write(st.session_state.ai_text)
        st.divider()
        st.markdown("##### Ask a question about this design")
        q = st.text_input("e.g. Why is the inverter so large? What happens if we add a second fridge?")
        if q:
            if not api_key:
                st.error("Enter your Anthropic API key in the sidebar to ask questions.")
            else:
                with st.spinner("Thinking..."):
                    try:
                        st.write(vision.ai_ask(q, context, api_key))
                    except Exception as e:
                        st.error(f"Could not answer: {e}")

    # ---------------- Export ----------------
    with tabs[6]:
        html = report.build_report(appliances, assumptions, r, econ, sim, site_name, psh_label)
        st.download_button("📄 Download design report (HTML, print to PDF)", html,
                           file_name="solar_minigrid_design_report.html", mime="text/html")
        st.download_button("📊 Download appliance table (CSV)",
                           pd.DataFrame(appliances).to_csv(index=False),
                           file_name="appliances.csv", mime="text/csv")
        flat = {k: v for k, v in r.items() if k != "load_profile"}
        st.download_button("🧮 Download results (CSV)",
                           pd.DataFrame([flat]).T.rename(columns={0: "value"}).to_csv(),
                           file_name="results.csv", mime="text/csv")
        st.caption("Open the HTML report in your browser and use Print > Save as PDF for a document to submit.")

    st.caption("Preliminary design estimates. Check motor starting surge, PV voltage limits and manufacturer "
               "specifications before purchasing equipment.")

st.markdown('<div class="footer">Solar Mini-Grid Sizing Studio · MSc Electrical &amp; Electronics Engineering</div>',
            unsafe_allow_html=True)
st.markdown("---")
st.caption("Solar Mini-Grid Sizing Studio · Created by Joy Malia Moipei · 2026")
