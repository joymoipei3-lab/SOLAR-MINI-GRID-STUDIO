"""
economics.py - Cost, LCOE and comparison with a diesel generator.
All unit costs are editable assumptions (USD) and should be replaced
with local quotations.
"""

BATTERY_TYPES = {
    "Custom (original assumptions)":     {"dod": 0.80, "life": 8,  "cost_kwh": 250},
    "LiFePO4 (lithium iron phosphate)":  {"dod": 0.90, "life": 10, "cost_kwh": 320},
    "Lead-acid (gel / OPzS)":            {"dod": 0.50, "life": 6,  "cost_kwh": 180},
}

DEFAULT_COSTS = {
    "pv_per_wp": 0.35,
    "inverter_per_w": 0.25,
    "controller_per_a": 6.0,
    "bos_fraction": 0.25,        # cables, mounting, protection, installation (of equipment cost)
    "om_fraction": 0.015,        # annual O&M as a fraction of CAPEX
    "project_life": 20,
    "inverter_life": 10,
    "discount_rate": 0.08,
    "diesel_price_l": 1.30,      # USD per litre
    "gen_sfc": 0.40,             # litres per kWh
    "gen_cost_per_kw": 350.0,
    "gen_om_per_kwh": 0.04,
    "gen_life": 10,
    "co2_per_litre": 2.68,       # kg CO2 per litre diesel
}


def _pv(cost, year, rate):
    return cost / (1 + rate) ** year


def compute_economics(r, costs, battery):
    c = dict(DEFAULT_COSTS)
    c.update(costs or {})
    N, rate = int(c["project_life"]), c["discount_rate"]
    annual_kwh = r["daily_energy"] * 365 / 1000.0

    # ---------- solar system ----------
    cap_pv = r["actual_pv_capacity"] * c["pv_per_wp"]
    cap_batt = r["battery_wh"] / 1000.0 * battery["cost_kwh"]
    cap_inv = r["inverter"] * c["inverter_per_w"]
    cap_ctrl = r["controller"] * c["controller_per_a"]
    equipment = cap_pv + cap_batt + cap_inv + cap_ctrl
    cap_bos = equipment * c["bos_fraction"]
    capex = equipment + cap_bos
    om = capex * c["om_fraction"]

    repl = {}   # year -> cost
    y = battery["life"]
    while y < N:
        repl[y] = repl.get(y, 0) + cap_batt
        y += battery["life"]
    y = c["inverter_life"]
    while y < N:
        repl[y] = repl.get(y, 0) + cap_inv
        y += c["inverter_life"]

    solar_cost_pv = capex + sum(_pv(om, t, rate) for t in range(1, N + 1)) \
        + sum(_pv(v, t, rate) for t, v in repl.items())
    energy_pv = sum(_pv(annual_kwh, t, rate) for t in range(1, N + 1))
    lcoe_solar = solar_cost_pv / energy_pv if energy_pv > 0 else 0.0

    # ---------- diesel alternative ----------
    gen_kw = r["peak_load"] * 1.25 / 1000.0
    cap_gen = gen_kw * c["gen_cost_per_kw"]
    litres = annual_kwh * c["gen_sfc"]
    fuel = litres * c["diesel_price_l"]
    gen_om = annual_kwh * c["gen_om_per_kwh"]
    gen_repl = {}
    y = c["gen_life"]
    while y < N:
        gen_repl[y] = cap_gen
        y += c["gen_life"]
    diesel_cost_pv = cap_gen + sum(_pv(fuel + gen_om, t, rate) for t in range(1, N + 1)) \
        + sum(_pv(v, t, rate) for t, v in gen_repl.items())
    lcoe_diesel = diesel_cost_pv / energy_pv if energy_pv > 0 else 0.0

    # ---------- cumulative (undiscounted) cash flow ----------
    years = list(range(0, N + 1))
    cum_s, cum_d = [], []
    s_tot, d_tot = 0.0, 0.0
    for t in years:
        if t == 0:
            s_tot, d_tot = capex, cap_gen
        else:
            s_tot += om + repl.get(t, 0.0)
            d_tot += fuel + gen_om + gen_repl.get(t, 0.0)
        cum_s.append(s_tot); cum_d.append(d_tot)
    crossover = next((t for t in years if cum_s[t] <= cum_d[t]), None)

    return {
        "capex": capex, "equipment": equipment,
        "breakdown": {"PV modules": cap_pv, "Battery": cap_batt, "Inverter": cap_inv,
                      "Charge controller": cap_ctrl, "Installation & BOS": cap_bos},
        "annual_om": om, "annual_kwh": annual_kwh,
        "lcoe_solar": lcoe_solar, "lcoe_diesel": lcoe_diesel,
        "diesel_capex": cap_gen, "diesel_fuel_year": fuel, "diesel_litres": litres,
        "co2_avoided_t": litres * c["co2_per_litre"] / 1000.0,
        "years": years, "cum_solar": cum_s, "cum_diesel": cum_d, "crossover": crossover,
        "life": N,
    }
