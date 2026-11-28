"""
solar_data.py - Solar resource for the chosen site.

Uses the free NASA POWER climatology service (no API key needed).
ALLSKY_SFC_SW_DWN is in kWh/m2/day, which is numerically equal to
peak sun hours (PSH) on a horizontal surface.
"""
import requests

MONTHS = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN",
          "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"]

PRESETS = {
    "Kisumu":   (-0.0917, 34.7680),
    "Nairobi":  (-1.2921, 36.8219),
    "Mombasa":  (-4.0435, 39.6682),
    "Nakuru":   (-0.3031, 36.0800),
    "Eldoret":  (0.5143, 35.2698),
    "Kakamega": (0.2827, 34.7519),
    "Nyeri":    (-0.4201, 36.9476),
    "Garissa":  (-0.4569, 39.6583),
    "Isiolo":   (0.3546, 37.5822),
    "Lodwar":   (3.1191, 35.5973),
    "Marsabit": (2.3284, 37.9899),
    "Lamu":     (-2.2717, 40.9020),
}

URL = "https://power.larc.nasa.gov/api/temporal/climatology/point"


def parse_power_response(payload):
    """Extract {JAN..DEC, ANN} from the NASA POWER JSON."""
    data = payload["properties"]["parameter"]["ALLSKY_SFC_SW_DWN"]
    out = {m: float(data[m]) for m in MONTHS}
    out["ANN"] = float(data["ANN"])
    return out


def fetch_monthly_psh(lat, lon, timeout=20):
    params = {"parameters": "ALLSKY_SFC_SW_DWN", "community": "RE",
              "longitude": round(lon, 4), "latitude": round(lat, 4), "format": "JSON"}
    resp = requests.get(URL, params=params, timeout=timeout)
    resp.raise_for_status()
    return parse_power_response(resp.json())


def design_psh(monthly, basis):
    """basis: 'worst' -> lowest month, 'annual' -> yearly average."""
    if basis == "annual":
        return monthly["ANN"]
    return min(monthly[m] for m in MONTHS)
