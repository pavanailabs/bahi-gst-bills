"""Raw material for the bills: goods, services, places and invented business names.

GST rates are those in force from 22 September 2025 (see data/README.md for sources).
"""

# description, HSN, unit, typical rate in rupees, GST percent
GOODS = {
    "grocery": [
        ("Toilet Soap 100g", "3401", "Pcs", 32, 5), ("Hair Oil 200ml", "3305", "Pcs", 95, 5),
        ("Toothpaste 150g", "3306", "Pcs", 88, 5), ("Tooth Brush", "96032100", "Pcs", 22, 5),
        ("Glucose Biscuits (case)", "1905", "Box", 640, 5), ("Namkeen Mixture 400g", "2106", "Pkt", 96, 5),
        ("Instant Noodles (case)", "1902", "Box", 520, 5), ("Ghee 1 Ltr", "0405", "Ltr", 610, 5),
        ("Sugar Boiled Candy", "1704", "Kg", 180, 5), ("Corn Flakes 500g", "1904", "Pkt", 165, 5),
    ],
    "hardware": [
        ("Portland Cement 50kg", "2523", "Bag", 355, 18), ("MS Hex Bolt M10", "7318", "Kg", 112, 18),
        ("Self Tapping Screws", "7318", "Box", 145, 18), ("Brass Bib Tap 15mm", "8481", "Nos", 285, 18),
        ("PVC Pipe 1 inch", "3917", "Mtr", 68, 18), ("Ball Valve 25mm", "8481", "Nos", 210, 18),
        ("Acrylic Wall Paint 4L", "3209", "Nos", 1150, 18),
    ],
    "electrical": [
        ("Modular Switch 6A", "8536", "Nos", 48, 18), ("Copper Wire 1.5 sqmm", "8544", "Mtr", 24, 18),
        ("MCB 32A Single Pole", "8536", "Nos", 178, 18), ("LED Batten 20W", "9405", "Nos", 240, 18),
        ("Ceiling Fan 1200mm", "8414", "Nos", 1680, 18), ("Flexible Cable 4 sqmm", "8544", "Mtr", 62, 18),
    ],
    "kitchen": [
        ("Steel Tumbler Set", "7323", "Nos", 210, 5), ("Pressure Pan 3L", "7615", "Nos", 890, 5),
        ("Steel Storage Dabba", "7323", "Nos", 175, 5), ("Steel Plate 12 inch", "7323", "Pcs", 130, 5),
        ("Wooden Chakla Belan", "4419", "Nos", 240, 5),
    ],
}
SERVICES = [
    ("Accounting and Bookkeeping Charges", "998222", "Nos", 4500, 18),
    ("Annual Maintenance of Machinery", "998719", "Nos", 7200, 18),
    ("Website Design and Support", "998314", "Nos", 12500, 18),
    ("Business Consulting Fee", "998311", "Hrs", 1500, 18),
    ("Advertising Design Services", "998361", "Nos", 3800, 18),
    ("Office Premises Rent", "997212", "Nos", 18000, 18),
    ("Computer Repair Service", "998713", "Hrs", 450, 18),
]

# state code -> name, cities
STATES = {
    "03": ("Punjab", ["Ludhiana", "Jalandhar"]), "06": ("Haryana", ["Karnal", "Hisar"]),
    "07": ("Delhi", ["New Delhi"]), "08": ("Rajasthan", ["Jaipur", "Ajmer"]),
    "09": ("Uttar Pradesh", ["Kanpur", "Meerut"]), "10": ("Bihar", ["Patna", "Gaya"]),
    "18": ("Assam", ["Guwahati"]), "19": ("West Bengal", ["Howrah", "Siliguri"]),
    "21": ("Odisha", ["Cuttack"]), "23": ("Madhya Pradesh", ["Indore", "Gwalior"]),
    "24": ("Gujarat", ["Rajkot", "Surat"]), "27": ("Maharashtra", ["Nashik", "Pune"]),
    "29": ("Karnataka", ["Hubballi", "Mysuru"]), "32": ("Kerala", ["Thrissur", "Kollam"]),
    "33": ("Tamil Nadu", ["Salem", "Madurai"]), "36": ("Telangana", ["Warangal"]),
    "37": ("Andhra Pradesh", ["Guntur", "Nellore"]),
}

NAME_HEADS = ["Nilvani", "Suvarnik", "Tarangi", "Vedhika", "Kirnoday", "Malhaar", "Devrupa", "Anvaya", "Shravik",
              "Pallavan", "Ombira", "Haritya", "Neelkanth Vihan", "Sagarika", "Triveni Kiran", "Amoghya",
              "Vasudha Nidhi", "Rituvan", "Charvik", "Ishanvi"]
NAME_TAILS = {
    "grocery": ["General Stores", "Agencies", "Distributors", "Provision Mart"],
    "hardware": ["Hardware", "Steel Traders", "Building Supplies", "Trading Co."],
    "electrical": ["Electricals", "Electric House", "Power Solutions"],
    "kitchen": ["Metal Mart", "Utensils", "Home Needs"],
    "services": ["Associates", "Consultancy Services", "Tech Solutions", "Services LLP"],
}
BUYER_TAILS = ["Retail", "Enterprises", "Traders", "Emporium", "Industries", "Super Bazaar"]
STREETS = ["Station Road", "Market Yard", "Gandhi Chowk", "Industrial Estate Phase 2", "Temple Street",
           "Old Bus Stand Road", "Nehru Bazaar", "Canal Side Lane", "MG Road", "APMC Complex"]
