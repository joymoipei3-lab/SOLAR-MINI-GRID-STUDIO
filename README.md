# Solar Mini-Grid Sizing Studio

AI-assisted solar mini-grid design tool: photo-based appliance detection, real solar data,
hourly reliability simulation, economics and an AI design explainer.

## Run
    pip install -r requirements.txt
    python -m streamlit run app.py

Optional: set ANTHROPIC_API_KEY (or paste it in the sidebar) for photo detection and the
AI explainer. Everything else works without it. Internet is needed for the NASA POWER
solar data (you can enter peak sun hours manually if offline).

## Files
- app.py           GUI (Streamlit)
- ui.py            theme, CSS, cards, system schematic, chart styling
- sizing.py        sizing formulas (original) + load profile, duty cycle, surge
- solar_data.py    NASA POWER monthly irradiance for the chosen site
- simulation.py    hour-by-hour energy balance, cloudy-day stress test, LPSP
- economics.py     CAPEX, LCOE, comparison with diesel, CO2 avoided
- vision.py        photo recognition and AI explanation / Q&A (Claude API)
- appliance_db.py  typical wattage, hours, start time, surge and duty cycle
- report.py        downloadable HTML design report
- .streamlit/config.toml   colour theme

## Method summary (for the write-up)
- Energy: E = sum(Q x P x t x duty)
- PV: P_pv = E x SF / (PSH x derating), panels = ceil(P_pv / panel rating)
- Battery: C = E x days / (DoD x inverter efficiency)
- Inverter: max(peak x SF, surge peak / surge ratio)
- Controller: I = (installed PV / V_system) x SF
- Reliability: hourly balance with half-sine irradiance, 90 % round-trip efficiency,
  LPSP = unmet energy / total load energy
- Economics: LCOE = discounted lifetime cost / discounted lifetime energy
