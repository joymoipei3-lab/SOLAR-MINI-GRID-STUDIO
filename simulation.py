"""
simulation.py - Hour-by-hour energy balance of the designed system.
Checks the design against cloudy-day stress, not just an average day.
"""
import math


def solar_shape(psh):
    """Hourly irradiance (kW/m2) as a half-sine from 06:00 to 18:00, summing to psh."""
    g = []
    for h in range(24):
        mid = h + 0.5
        g.append(math.sin(math.pi * (mid - 6) / 12) if 6 <= mid <= 18 else 0.0)
    s = sum(g)
    return [x * psh / s for x in g]


def simulate_system(r, a, psh, day_factors, rt_eff=0.90, soc0=1.0):
    """
    r: results from sizing.calculate_system, a: assumptions dict.
    day_factors: irradiance multiplier for each simulated day, e.g. [1, 0.3, 0.3, 1].
    """
    cap = r["battery_wh"]
    soc_min = 1.0 - a["battery_dod"]
    eta = math.sqrt(rt_eff)
    inv_eff = a["inverter_efficiency"]
    shape = solar_shape(psh)
    wp = r["actual_pv_capacity"] * a["pv_derating_factor"]
    load_ac = r["load_profile"]

    soc = soc0
    pv_l, load_l, soc_l, unmet_l = [], [], [], []
    total_load = total_unmet = 0.0

    for f in day_factors:
        for h in range(24):
            pv = wp * shape[h] * f
            load_dc = load_ac[h] / inv_eff
            if pv >= load_dc:
                surplus = pv - load_dc
                charge = min(surplus * eta, (1.0 - soc) * cap)
                soc += charge / cap
                unmet_dc = 0.0
            else:
                deficit = load_dc - pv
                available = max(0.0, (soc - soc_min) * cap)
                supply = min(deficit, available * eta)
                soc -= (supply / eta) / cap
                unmet_dc = deficit - supply
            unmet_ac = unmet_dc * inv_eff
            pv_l.append(pv); load_l.append(load_ac[h]); soc_l.append(soc * 100)
            unmet_l.append(unmet_ac)
            total_load += load_ac[h]; total_unmet += unmet_ac

    return {
        "pv": pv_l, "load": load_l, "soc": soc_l, "unmet": unmet_l,
        "lpsp": (total_unmet / total_load) if total_load > 0 else 0.0,
        "min_soc": min(soc_l) if soc_l else 0.0,
        "unmet_hours": sum(1 for u in unmet_l if u > 1e-6),
        "days": len(day_factors),
        "soc_floor": soc_min * 100,
    }
