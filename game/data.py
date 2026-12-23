RESOURCES = ["H+", "OH-", "S", "F", "G", "W", "M", "C", "I"]

COUNTRIES = {
    "D-01": {"ar": "اتحاد الساحل البارد", "tr": "Soğuk Kıyı Birliği", "resource": "W", "neighbors": ["D-02", "D-10", "D-03", "D-09"], "reactors": ["C-1", "C-2", "C-3"]},
    "D-02": {"ar": "المرتفعات الصلبة", "tr": "Katı Yayla Cumhuriyeti", "resource": "M", "neighbors": ["D-01", "D-03", "D-04"], "reactors": ["C-1", "C-2", "C-4"]},
    "D-03": {"ar": "إقليم الفوهة الحراري", "tr": "Krater Bölgesi", "resource": "F", "neighbors": ["D-02", "D-04", "D-01", "D-05"], "reactors": ["C-1", "C-3", "C-4"]},
    "D-04": {"ar": "فيدرالية الضغط", "tr": "Basınç Federasyonu", "resource": "G", "neighbors": ["D-03", "D-05", "D-02", "D-06"], "reactors": ["C-2", "C-3", "C-4"]},
    "D-05": {"ar": "دولة الملح والرواسب", "tr": "Tuz ve Çökelti Devleti", "resource": "S", "neighbors": ["D-04", "D-06", "D-03", "D-07"], "reactors": ["C-1", "C-2", "C-3"]},
    "D-06": {"ar": "أرخبيل الكبريت", "tr": "Kükürt Adaları", "resource": "H+", "neighbors": ["D-05", "D-07", "D-04", "D-08"], "reactors": ["C-1", "C-2", "C-4"]},
    "D-07": {"ar": "اتحاد القلويات", "tr": "Alkali Birliği", "resource": "OH-", "neighbors": ["D-06", "D-08", "D-05", "D-09"], "reactors": ["C-2", "C-3", "C-4"]},
    "D-08": {"ar": "مفوضية الحفّازات", "tr": "Katalizör Komisyonu", "resource": "C", "neighbors": ["D-07", "D-09", "D-06", "D-10"], "reactors": ["C-1", "C-3", "C-4"]},
    "D-09": {"ar": "الأكسدة والصدأ", "tr": "Oksitlenme Bölgesi", "resource": "M", "neighbors": ["D-08", "D-10", "D-07", "D-01"], "reactors": ["C-1", "C-2", "C-4"]},
    "D-10": {"ar": "محمية النظائر", "tr": "İzotop Bölgesi", "resource": "I", "neighbors": ["D-09", "D-01", "D-08"], "reactors": ["C-2", "C-3", "C-4"]},
}

REACTORS = {f"C-{i}": {"hp": 6} for i in range(1, 5)}

STARTING_COUNTRIES = {
    2: ["D-06", "D-07"],
    3: ["D-06", "D-07", "D-03"],
    4: ["D-06", "D-07", "D-03", "D-02"],
}

BASIC_REACTIONS = {
    "neutralization": {
        "level": 1,
        "inputs": {"H+": 1, "OH-": 1},
        "outputs": {"S": 1},
        "heat": 1,
        "ph": 7,
        "shield": 2,
        "danger": -1,
        "vp": 1,
        "science": "Strong acid and strong base equivalents in equimolar amounts at 25°C form salt and water and release heat. The game sets pH to 7 as a simplified model.",
    },
    "combustion": {
        "level": 1,
        "inputs": {"F": 1, "G": 1},
        "heat": 2,
        "pressure": 1,
        "vp": 1,
        "science": "F represents fuel and G represents oxygen. Combustion releases heat; pressure change is a game abstraction.",
    },
    "corrosion": {
        "level": 1,
        "inputs": {"M": 1, "H+": 1},
        "outputs": {"S": 1},
        "target_shield": 1,
        "vp": 1,
        "science": "Many metals react with acids to form a salt and hydrogen gas. Hydrogen is not tracked as a resource in MVP. The shield effect is a game abstraction, not a universal chemical law.",
    },
    "dilution": {
        "level": 1,
        "inputs": {"H+": 1, "W": 1},
        "ph_toward_neutral": 1,
        "vp": 1,
        "science": "Adding water to an acid usually raises pH toward neutral. The one-step increase is a game simplification; real pH depends on concentration and volume.",
    },
    "dissolution": {
        "level": 2,
        "inputs": {"S": 1, "W": 1},
        "brine_out": 1,
        "vp": 1,
        "science": "Dissolution can be exothermic or endothermic. No universal heat change is applied. The brine token represents a game solution state.",
    },
    "crystallization": {
        "level": 2,
        "brine_in": 1,
        "outputs": {"S": 1},
        "shield": 1,
        "requires_heat_below": 5,
        "vp": 1,
        "science": "Crystallization requires a supersaturated solution and suitable conditions. The game represents this with a brine token and heat below 5.",
    },
    "catalysis": {
        "level": 2,
        "inputs": {"C": 1},
        "outputs": {"C": 1},
        "reaction_discount": 1,
        "vp": 1,
        "science": "A catalyst provides an alternative pathway with lower activation energy and is not consumed. The AP discount is a game abstraction.",
    },
    "decay": {
        "level": 2,
        "inputs": {"I": 1},
        "decay": {"damage": 1, "delay": 2},
        "requires_danger_below": 4,
        "vp": 1,
        "science": "Radioactive half-life is isotope-specific. The delayed HP effect is a game abstraction and does not claim a universal biological effect.",
    },
}

COMPOSITE_REACTIONS = {
    "solution_cycle": {
        "level": 3,
        "composite": True,
        "inputs": {"S": 1, "W": 1},
        "outputs": {"S": 1},
        "shield": 1,
        "vp": 2,
        "chain": "dissolution → crystallization",
        "science": "The brine intermediate links dissolution and crystallization. Shield is a game effect.",
    },
    "neutralize_dissolve": {
        "level": 3,
        "composite": True,
        "inputs": {"H+": 1, "OH-": 1, "W": 1},
        "brine_out": 1,
        "heat": 1,
        "ph": 7,
        "shield": 2,
        "danger": -1,
        "vp": 2,
        "chain": "neutralization → dissolution",
        "science": "Salt from neutralization is used in the dissolution step. The pH 7 rule uses the strong acid/base equimolar model.",
    },
    "corrosion_dissolve": {
        "level": 3,
        "composite": True,
        "inputs": {"M": 1, "H+": 1, "W": 1},
        "brine_out": 1,
        "target_shield": 1,
        "vp": 2,
        "chain": "corrosion → dissolution",
        "science": "Salt from corrosion is used in the dissolution step. The shield effect is a game abstraction.",
    },
    "crystallize_dissolve": {
        "level": 3,
        "composite": True,
        "inputs": {"W": 1},
        "brine_in": 1,
        "brine_out": 1,
        "shield": 1,
        "vp": 2,
        "chain": "crystallization → dissolution",
        "science": "Crystal is converted back to a game brine state. Actual dissolution heat depends on the substance.",
    },
}

REACTIONS = {**BASIC_REACTIONS, **COMPOSITE_REACTIONS}

DOCTRINES = {
    "TH": {"ar": "الحرارية", "tr": "Termal", "win": "Heat 5–7 at the end of two consecutive turns."},
    "GS": {"ar": "الغاز والضغط", "tr": "Gaz ve Basınç", "win": "Cause two opponent pressure explosions while your pressure is below the explosion threshold."},
    "DF": {"ar": "التحصين والبلورات", "tr": "Tahkim", "win": "Shield at least 4 and control at least 3 countries at the end of your turn."},
    "NU": {"ar": "النووية", "tr": "Nükleer", "win": "Danger at least 4 and control at least 2 reactors at the end of your turn."},
}

RESOURCE_DECK = (
    ["res:H+"] * 2
    + ["res:OH-"] * 2
    + ["res:W"] * 2
    + ["res:S"]
    + ["res:F"]
    + ["res:G"]
    + ["res:M"]
    + ["res:C"]
    + ["res:I"]
)
REACTION_DECK = [f"reaction:{name}" for name in BASIC_REACTIONS] + [f"reaction:{name}" for name in COMPOSITE_REACTIONS]
SABOTAGE_DECK = (
    ["sab:shield_break"] * 4
    + ["sab:ap_drain"] * 4
    + ["sab:heat_raise"] * 2
    + ["sab:pressure_raise"] * 2
)
DEFENSE_DECK = (
    ["def:shield_plus"] * 6
    + ["def:heat_cool"] * 3
    + ["def:pressure_relief"] * 3
)
DIPLOMACY_DECK = (
    ["dip:truce"] * 4
    + ["dip:trade"] * 4
    + ["dip:gift"] * 2
    + ["dip:betrayal"] * 2
)
DECK = RESOURCE_DECK + REACTION_DECK + SABOTAGE_DECK + DEFENSE_DECK + DIPLOMACY_DECK

COLORS = {
    "parchment": "#EDE4CF",
    "copper": "#C2A26A",
    "steel": "#3D4347",
    "petrol": "#3B5B6D",
    "olive": "#6B7D5F",
    "desert": "#C49B5D",
    "crimson": "#9C423E",
}

assert len(RESOURCES) == 9
assert len(DECK) == 60
assert len(RESOURCE_DECK) == 12
assert len(REACTION_DECK) == 12
assert len(SABOTAGE_DECK) == 12
assert len(DEFENSE_DECK) == 12
assert len(DIPLOMACY_DECK) == 12
