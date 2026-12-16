"""Market presets. Add a new market by copying one entry and editing it."""

UTAH_COUNTY_AREAS = ["Provo, UT", "Orem, UT", "Springville, UT", "Lindon, UT",
                     "Pleasant Grove, UT", "American Fork, UT", "Lehi, UT"]
UTAH_COUNTY_BOUNDS = {"south": 39.90, "west": -112.05, "north": 40.47, "east": -111.55}

MARKETS = {
    "Thrift and resale (Utah County)": {
        "terms": ["thrift store", "consignment shop", "vintage clothing store",
                  "used clothing store", "resale shop", "used furniture store"],
        "areas": UTAH_COUNTY_AREAS,
        "bounds": UTAH_COUNTY_BOUNDS,
        # A place counts if its type is listed OR its name matches a keyword.
        "include_types": ["thrift_store", "flea_market", "second_hand_store", "consignment_shop"],
        "include_words": ["thrift", "consign", "vintage", "resale", "second hand", "secondhand",
                          "cheapskate", "kid to kid", "plato's closet", "savers", "goodwill",
                          "deseret industries", "restore", "re-store", "pre-owned", "preloved",
                          "swap", "uptown"],
        "exclude_words": ["rc willey", "ashley", "mattress", "pawn", "mall", "shopping center",
                          "liquidation", "missionary", "appliance"],
        "brands": ["Deseret Industries", "Savers", "Goodwill", "Uptown Cheapskate", "Plato's Closet",
                   "Kid to Kid", "Once Upon a Child", "Habitat for Humanity", "Style Encore",
                   "Clothes Mentor"],
    },
    "HVAC contractors (Utah County)": {
        "terms": ["HVAC contractor", "heating and air conditioning", "furnace repair",
                  "air conditioning repair"],
        "areas": UTAH_COUNTY_AREAS,
        "bounds": UTAH_COUNTY_BOUNDS,
        "include_types": ["hvac_contractor"],
        "include_words": ["heating", "air", "hvac", "cooling", "furnace", "comfort", "mechanical",
                          "climate", "heat"],
        "exclude_words": ["home depot", "lowe's", "supply", "auto", "car ", "tire"],
        "brands": ["One Hour Heating", "Service Experts", "Bonneville", "Bodily", "Wasatch"],
    },
    "Dentists (Utah County)": {
        "terms": ["dentist", "family dentistry", "orthodontist", "pediatric dentist"],
        "areas": UTAH_COUNTY_AREAS,
        "bounds": UTAH_COUNTY_BOUNDS,
        "include_types": ["dentist", "dental_clinic"],
        "include_words": ["dental", "dentist", "orthodont", "smile", "teeth", "tooth", "endodont",
                          "periodont", "braces"],
        "exclude_words": ["school", "supply", "lab"],
        "brands": ["Smile Brands", "Aspen Dental", "Castle Dental", "Comfort Dental", "Smile Doctors",
                   "Pacific Dental", "Kool Smiles", "Sonrisa", "Brite Smile"],
    },
}
