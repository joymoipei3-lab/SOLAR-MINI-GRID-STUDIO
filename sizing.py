"""
sizing.py - Solar mini-grid sizing logic.
The core formulas are the same as the original console program. Extensions:
hourly load profile, duty cycle, motor surge, selectable peak-load method.
"""
import math

DEFAULT_ASSUMPTIONS = {
    "peak_sun_hours": 5.0,
    "pv_derating_factor": 0.75,
    "battery_dod": 0.80,
    "inverter_efficiency": 0.90,
    "autonomy_days": 1,
    "safety_factor": 1.25,
    "panel_rating": 550,
    "system_voltage": 48,
    "peak_method": "all_on",        # 'all_on' (original, conservative) or 'profile'
    "inverter_surge_ratio": 2.0,    # inverter surge capability / continuous rating
}


def validate_appliance(quantity, power, hours, duty=1.0):
    """Same rules as the original code (plus duty cycle)."""
    return quantity > 0 and power > 0 and 0 <= hours <= 24 and 0 < duty <= 1


def _overlap(a0, a1, b0, b1):
    return max(0.0, min(a1, b1) - max(a0, b0))


def build_load_profile(appliances):
    """
    Returns (energy_w, peak_w), each a list of 24 values.
    energy_w[h] : average power in hour h (W)  -> used for energy and simulation
    peak_w[h]   : power if every appliance active in that hour is ON (W) -> used for peak
    An appliance runs from 'start' for 'hours' (wrapping past midnight).
    """
    energy_w, peak_w = [0.0] * 24, [0.0] * 24
    for ap in appliances:
        q, p, hrs = ap["quantity"], ap["power"], ap["hours"]
        duty = ap.get("duty", 1.0)
        start = float(ap.get("start", 0.0)) % 24
        end = start + hrs
        windows = [(start, min(end, 24.0))]
        if end > 24:
            windows.append((0.0, end - 24))
        for h in range(24):
            cov = sum(_overlap(h, h + 1, w0, w1) for w0, w1 in windows)
            energy_w[h] += q * p * duty * cov
            if cov > 1e-9:
                peak_w[h] += q * p
    return energy_w, peak_w


def calculate_system(appliances, assumptions=None):
    """appliances: list of dicts (name, quantity, power, hours, optional start/duty/surge)."""
    a = dict(DEFAULT_ASSUMPTIONS)
    if assumptions:
        a.update(assumptions)

    for item in appliances:
        item["energy"] = item["quantity"] * item["power"] * item["hours"] * item.get("duty", 1.0)

    daily_energy = sum(x["energy"] for x in appliances)
    peak_all_on = sum(x["quantity"] * x["power"] for x in appliances)

    energy_w, peak_w = build_load_profile(appliances)
    peak_profile = max(peak_w) if appliances else 0.0
    peak_load = peak_profile if a["peak_method"] == "profile" else peak_all_on

    # Solar panel sizing
    pv_capacity = daily_energy * a["safety_factor"] / (a["peak_sun_hours"] * a["pv_derating_factor"])
    number_of_panels = math.ceil(pv_capacity / a["panel_rating"])
    actual_pv_capacity = number_of_panels * a["panel_rating"]

    # Battery sizing
    battery_capacity_wh = daily_energy * a["autonomy_days"] / (a["battery_dod"] * a["inverter_efficiency"])
    battery_capacity_ah = battery_capacity_wh / a["system_voltage"]

    # Inverter sizing (continuous) and surge check (one motor starting at a time)
    inverter_cont = peak_load * a["safety_factor"]
    extra_surge = max([(x.get("surge", 1.0) - 1.0) * x["power"] for x in appliances] or [0.0])
    surge_peak = peak_load + extra_surge
    inverter_for_surge = surge_peak / a["inverter_surge_ratio"]
    inverter_capacity = max(inverter_cont, inverter_for_surge)

    # Charge controller sizing
    controller_current = (actual_pv_capacity / a["system_voltage"]) * a["safety_factor"]

    return {
        "daily_energy": daily_energy,
        "peak_load": peak_load,
        "peak_all_on": peak_all_on,
        "peak_profile": peak_profile,
        "surge_peak": surge_peak,
        "surge_governs": inverter_for_surge > inverter_cont,
        "load_profile": energy_w,
        "pv_capacity": pv_capacity,
        "number_of_panels": number_of_panels,
        "actual_pv_capacity": actual_pv_capacity,
        "battery_wh": battery_capacity_wh,
        "battery_ah": battery_capacity_ah,
        "inverter": inverter_capacity,
        "controller": controller_current,
        "voltage": a["system_voltage"],
        "panel_rating": a["panel_rating"],
        "autonomy_days": a["autonomy_days"],
        "peak_method": a["peak_method"],
    }


def explain_results(r):
    """Rule-based explanation (works offline). Returns a list of (title, text)."""
    method = ("every appliance switched on at once (conservative)" if r["peak_method"] == "all_on"
              else "the highest hour of the daily load profile")
    inv_note = (" The inverter size is governed by motor starting surge."
                if r["surge_governs"] else "")
    return [
        ("1. Energy demand",
         f"The community requires {r['daily_energy']:.2f} Wh of energy per day. "
         f"This is the energy the mini-grid must supply daily."),
        ("2. Solar panels",
         f"The estimated PV requirement is {r['pv_capacity']:.2f} W. "
         f"We recommend {r['number_of_panels']} panels rated at {r['panel_rating']} W each "
         f"({r['actual_pv_capacity']} W installed). The extra capacity helps account for "
         f"system losses and design margin."),
        ("3. Battery bank",
         f"The required nominal battery capacity is {r['battery_wh'] / 1000:.2f} kWh "
         f"({r['battery_ah']:.2f} Ah at {r['voltage']} V). This provides approximately "
         f"{r['autonomy_days']} day(s) of autonomy under the stated assumptions."),
        ("4. Inverter",
         f"The peak load is {r['peak_load']:.2f} W, taken as {method}. The recommended minimum "
         f"inverter rating is {r['inverter']:.2f} W. Estimated peak including the largest motor "
         f"start is {r['surge_peak']:.0f} W.{inv_note}"),
        ("5. Charge controller",
         f"The estimated minimum controller current is {r['controller']:.2f} A at "
         f"{r['voltage']} V. The actual controller must also satisfy PV voltage and "
         f"manufacturer specifications."),
    ]
