"""
appliance_db.py - Typical ratings, used when a photo does not show a nameplate.
Values are typical figures; the user can always edit them in the GUI.

keyword -> (watts, hours/day, usual start hour, surge multiplier, duty cycle)
 - surge : starting current / running current (motors and compressors)
 - duty  : fraction of the time the appliance really draws its rated power
           (e.g. a fridge compressor runs about 40 % of the time)
"""
TYPICAL = {
    "led bulb":         (9,    6,   18, 1.0, 1.0),
    "bulb":             (9,    6,   18, 1.0, 1.0),
    "tube light":       (18,   6,   18, 1.0, 1.0),
    "fluorescent":      (36,   6,   18, 1.0, 1.0),
    "ceiling fan":      (70,   8,   10, 1.5, 1.0),
    "table fan":        (45,   6,   12, 1.5, 1.0),
    "fan":              (60,   8,   10, 1.5, 1.0),
    "television":       (80,   5,   18, 1.0, 1.0),
    "tv":               (80,   5,   18, 1.0, 1.0),
    "radio":            (10,   6,   6,  1.0, 1.0),
    "phone charger":    (10,   3,   18, 1.0, 1.0),
    "laptop":           (60,   5,   9,  1.0, 1.0),
    "desktop computer": (150,  5,   9,  1.0, 1.0),
    "refrigerator":     (150,  24,  0,  3.0, 0.4),
    "fridge":           (150,  24,  0,  3.0, 0.4),
    "deep freezer":     (200,  24,  0,  3.0, 0.5),
    "freezer":          (200,  24,  0,  3.0, 0.5),
    "water dispenser":  (100,  8,   8,  1.0, 0.5),
    "microwave":        (1000, 0.5, 12, 1.0, 1.0),
    "electric kettle":  (1500, 0.5, 6,  1.0, 1.0),
    "kettle":           (1500, 0.5, 6,  1.0, 1.0),
    "electric iron":    (1000, 0.5, 19, 1.0, 1.0),
    "iron":             (1000, 0.5, 19, 1.0, 1.0),
    "washing machine":  (500,  1,   10, 3.0, 1.0),
    "water pump":       (750,  2,   9,  3.0, 1.0),
    "blender":          (350,  0.3, 7,  2.0, 1.0),
    "sound system":     (100,  4,   18, 1.0, 1.0),
    "decoder":          (25,   5,   18, 1.0, 1.0),
    "router":           (12,   24,  0,  1.0, 1.0),
    "welding machine":  (3000, 2,   10, 2.0, 1.0),
    "maize mill":       (3700, 4,   9,  5.0, 1.0),
    "hair clipper":     (15,   2,   10, 1.0, 1.0),
    "printer":          (50,   1,   10, 1.5, 1.0),
}


def lookup(name):
    """Return a dict of typical values for the best keyword match, or None."""
    n = str(name).lower()
    for key in sorted(TYPICAL, key=len, reverse=True):   # 'ceiling fan' before 'fan'
        if key in n:
            w, h, s, sg, d = TYPICAL[key]
            return {"power": float(w), "hours": float(h), "start": float(s),
                    "surge": float(sg), "duty": float(d)}
    return None


def default_start(name, hours):
    """Best guess for the hour of day an appliance starts."""
    t = lookup(name)
    if t:
        return t["start"]
    return 0.0 if hours >= 24 else 18.0


def make_row(name, quantity=1):
    """A ready-to-edit table row built from the typical-values table."""
    t = lookup(name)
    if t:
        return {"name": name, "quantity": float(quantity), "power": t["power"],
                "hours": t["hours"], "start": t["start"], "duty": t["duty"],
                "surge": t["surge"], "source": "Typical value", "confidence": "-"}
    return {"name": name, "quantity": float(quantity), "power": 0.0, "hours": 0.0,
            "start": 18.0, "duty": 1.0, "surge": 1.0,
            "source": "Unknown - enter manually", "confidence": "-"}


SAMPLE_COMMUNITY = [("LED bulb", 40), ("Ceiling fan", 6), ("Television", 4),
                    ("Refrigerator", 3), ("Phone charger", 20), ("Water pump", 1),
                    ("Router", 1), ("Maize mill", 1)]
