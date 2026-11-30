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
        "Kwale":          (-4.1737, 39.4521),
    "Kilifi":         (-3.6305, 39.8499),
    "Tana River":     (-1.5000, 40.0333),   # Hola
    "Taita Taveta":   (-3.3960, 38.5560),   # Voi
    "Wajir":          (1.7471, 40.0573),
    "Mandera":        (3.9366, 41.8670),
    "Meru":           (0.0470, 37.6559),
    "Tharaka-Nithi":  (-0.3333, 37.6500),   # Chuka
    "Embu":           (-0.5389, 37.4596),
    "Kitui":          (-1.3667, 38.0106),
    "Machakos":       (-1.5177, 37.2634),
    "Makueni":        (-1.7833, 37.6333),   # Wote
    "Nyandarua":      (-0.2667, 36.3833),   # Ol Kalou
    "Kirinyaga":      (-0.5000, 37.2833),   # Kerugoya
    "Murang'a":       (-0.7210, 37.1526),
    "Kiambu":         (-1.1714, 36.8356),
    "West Pokot":     (1.2389, 35.1119),    # Kapenguria
    "Samburu":        (1.0969, 36.6989),    # Maralal
    "Trans Nzoia":    (1.0191, 35.0020),    # Kitale
    "Elgeyo-Marakwet": (0.6703, 35.5081),   # Iten
    "Nandi":          (0.2046, 35.1052),    # Kapsabet
    "Baringo":        (0.4919, 35.7430),    # Kabarnet
    "Laikipia":       (0.0067, 37.0722),    # Nanyuki
    "Narok":          (-1.0783, 35.8600),
    "Kajiado":        (-1.8524, 36.7820),
    "Kericho":        (-0.3689, 35.2863),
    "Bomet":          (-0.7813, 35.3416),
    "Vihiga":         (0.0833, 34.7167),    # Mbale
    "Bungoma":        (0.5635, 34.5606),
    "Busia":          (0.4608, 34.1115),
    "Siaya":          (0.0607, 34.2881),
    "Homa Bay":       (-0.5273, 34.4571),
    "Migori":         (-1.0634, 34.4731),
    "Kisii":          (-0.6773, 34.7796),
    "Nyamira":        (-0.5633, 34.9358),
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
