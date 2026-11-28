"""report.py - Self-contained HTML design report (open in a browser, print to PDF)."""
from datetime import date
from html import escape


def _table(rows, header):
    h = "".join(f"<th>{escape(str(x))}</th>" for x in header)
    b = "".join("<tr>" + "".join(f"<td>{escape(str(x))}</td>" for x in r) + "</tr>" for r in rows)
    return f"<table><tr>{h}</tr>{b}</table>"


def build_report(appliances, a, r, econ, sim, site, psh_label):
    css = ("body{font-family:Georgia,serif;max-width:860px;margin:2rem auto;color:#1F2937;line-height:1.5}"
           "h1{color:#0B1F3A;border-bottom:4px solid #F5A524;padding-bottom:.3rem}h2{color:#0B1F3A;margin-top:2rem}"
           "table{border-collapse:collapse;width:100%;margin:.6rem 0}th,td{border:1px solid #D1D5DB;padding:.4rem .6rem;text-align:left}"
           "th{background:#0B1F3A;color:#fff}.small{color:#6B7280;font-size:.85rem}")
    app_rows = [(x["name"], int(x["quantity"]), f"{x['power']:.0f}", f"{x['hours']:.1f}",
                 f"{x.get('duty', 1):.2f}", f"{x['energy']:.0f}") for x in appliances]
    res_rows = [
        ("Daily energy demand", f"{r['daily_energy'] / 1000:.2f} kWh"),
        ("Peak load", f"{r['peak_load']:.0f} W"),
        ("PV array", f"{r['number_of_panels']} x {r['panel_rating']} W = {r['actual_pv_capacity']} W"),
        ("Battery bank", f"{r['battery_wh'] / 1000:.2f} kWh ({r['battery_ah']:.0f} Ah at {r['voltage']} V)"),
        ("Inverter (minimum)", f"{r['inverter']:.0f} W"),
        ("Charge controller (minimum)", f"{r['controller']:.1f} A"),
    ]
    ass_rows = [(k.replace("_", " "), v) for k, v in a.items()]
    eco_rows = [
        ("Capital cost", f"USD {econ['capex']:,.0f}"),
        ("LCOE - solar mini-grid", f"USD {econ['lcoe_solar']:.3f} / kWh"),
        ("LCOE - diesel generator", f"USD {econ['lcoe_diesel']:.3f} / kWh"),
        ("CO2 avoided per year", f"{econ['co2_avoided_t']:.1f} tonnes"),
    ]
    sim_txt = (f"Stress test ({sim['days']} days): unmet load {sim['lpsp'] * 100:.1f} %, "
               f"minimum state of charge {sim['min_soc']:.0f} %.")
    return (f"<html><head><meta charset='utf-8'><title>Solar Mini-Grid Design Report</title>"
            f"<style>{css}</style></head><body>"
            f"<h1>Solar Mini-Grid Design Report</h1>"
            f"<p class='small'>Generated {date.today().isoformat()} | Site: {escape(site)} | Solar resource: {escape(psh_label)}</p>"
            f"<h2>1. Appliance load</h2>"
            + _table(app_rows, ["Appliance", "Qty", "Power (W)", "Hours/day", "Duty", "Energy (Wh/day)"])
            + "<h2>2. Sizing results</h2>" + _table(res_rows, ["Item", "Value"])
            + "<h2>3. Design assumptions</h2>" + _table(ass_rows, ["Parameter", "Value"])
            + f"<h2>4. Reliability</h2><p>{escape(sim_txt)}</p>"
            + "<h2>5. Economics</h2>" + _table(eco_rows, ["Item", "Value"])
            + "<p class='small'>Preliminary design estimates. Verify motor starting surge, PV string voltage "
              "limits and manufacturer specifications; replace unit costs with local quotations.</p>"
            + "</body></html>")
