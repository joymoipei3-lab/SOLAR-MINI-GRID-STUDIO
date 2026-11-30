# Solar Mini-Grid Sizing Studio

**Created by Joy Malia Moipei**
MSc Electrical and Electronics Engineering, University of Nairobi

Live app: **https://solar-mini-grid-studio-purhuhzvnmt2z3xqsqxxst.streamlit.app/**

## About

Solar Mini-Grid Sizing Studio is a web tool for designing off-grid solar mini-grids. It takes the appliances a community or household uses, pulls real solar data for the chosen site and works out the size and cost of a system that can supply them reliably.

It was built as part of my MSc work in Electrical and Electronics Engineering at the University of Nairobi, with a focus on practical rural electrification in Kenya.

## What it does

- **Photo-based appliance detection:** upload or take a photo of appliances and the AI suggests what they are, with typical power ratings.
- **Real solar data:** monthly irradiance from NASA POWER for the chosen site, covering Kenyan counties (or enter peak sun hours manually).
- **System sizing:** solar panels, battery bank, inverter and charge controller.
- **Hourly reliability simulation:** hour-by-hour energy balance, a cloudy-day stress test and loss-of-power-supply probability.
- **Economics:** capital cost, levelised cost of energy, comparison with diesel and CO2 avoided.
- **AI design explainer:** a plain-language explanation of the design and a question-and-answer assistant.
- **Downloadable report:** an HTML design report.

## Run it locally

    pip install -r requirements.txt
    python -m streamlit run app.py

Optional: set a Gemini API key (as `GEMINI_API_KEY`, or paste it in the sidebar) for photo detection and the AI explainer. Everything else works without it. Internet access is needed for the NASA POWER solar data (you can enter peak sun hours manually if offline).

## Files

    app.py            GUI (Streamlit)
    ui.py             theme, CSS, cards, system schematic, chart styling
    sizing.py         sizing formulas + load profile, duty cycle, surge
    solar_data.py     NASA POWER monthly irradiance for the chosen site
    simulation.py     hour-by-hour energy balance, cloudy-day stress test, LPSP
    economics.py      CAPEX, LCOE, comparison with diesel, CO2 avoided
    vision.py         photo recognition and AI explanation / Q&A (Google Gemini)
    appliance_db.py   typical wattage, hours, start time, surge and duty cycle
    report.py         downloadable HTML design report
    .streamlit/config.toml   colour theme

## Method summary

- Energy: E = sum(Q x P x t x duty)
- PV: P_pv = E x SF / (PSH x derating), panels = ceil(P_pv / panel rating)
- Battery: C = E x days / (DoD x inverter efficiency)
- Inverter: max(peak x SF, surge peak / surge ratio)
- Controller: I = (installed PV / V_system) x SF

## Feedback

I welcome feedback from solar engineers and practitioners. Please open an issue on this repository or contact me:

- GitHub: [@joymoipei3-lab](https://github.com/joymoipei3-lab)
- LinkedIn: [add your link]
- Email: [add your email]

## Author

**Joy Malia Moipei**, MSc Electrical and Electronics Engineering, University of Nairobi.
