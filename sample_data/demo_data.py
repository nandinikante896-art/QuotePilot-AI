"""
Fictional synthetic demo data for an electrical & MEP supplier.

All company names, customer profiles, SKUs, prices, and inquiries in this module
are 100% fictional and provided strictly for local demonstration and testing.
"""

from __future__ import annotations

from typing import Any, Dict, List

# 30 fictional electrical & MEP products across 8 categories
DEMO_PRODUCTS: List[Dict[str, Any]] = [
    # 1. Switchgear & Protection (6)
    {
        "sku": "SWG-MCB-16SP",
        "name": "16A Single Pole MCB (C-Curve, 10kA)",
        "category": "Switchgear & Protection",
        "specifications": "16A, 1P, 240V AC, C-curve tripping, 10kA breaking capacity, DIN rail mount, IS/IEC 60898-1",
        "unit": "Nos",
        "unit_price": "185.00",
        "gst_rate": "18.00",
        "availability_status": "in_stock",
        "lead_time_days": 2,
    },
    {
        "sku": "SWG-MCB-32TPN",
        "name": "32A TPN MCB (4-Pole, C-Curve, 10kA)",
        "category": "Switchgear & Protection",
        "specifications": "32A, 3P+N, 415V AC, C-curve, 10kA breaking capacity, IP20 terminals",
        "unit": "Nos",
        "unit_price": "940.00",
        "gst_rate": "18.00",
        "availability_status": "in_stock",
        "lead_time_days": 2,
    },
    {
        "sku": "SWG-RCCB-40DP",
        "name": "40A 2-Pole RCCB (30mA Sensitivity)",
        "category": "Switchgear & Protection",
        "specifications": "40A, 2P, 240V AC, 30mA earth leakage sensitivity, Type AC, DIN rail",
        "unit": "Nos",
        "unit_price": "1650.00",
        "gst_rate": "18.00",
        "availability_status": "in_stock",
        "lead_time_days": 3,
    },
    {
        "sku": "SWG-MCCB-100FP",
        "name": "100A 4-Pole MCCB (25kA Thermal Magnetic)",
        "category": "Switchgear & Protection",
        "specifications": "100A rated, 4P, 415V AC, Icu 25kA, adjustable thermal overload 0.8-1.0x",
        "unit": "Nos",
        "unit_price": "5850.00",
        "gst_rate": "18.00",
        "availability_status": "in_stock",
        "lead_time_days": 4,
    },
    {
        "sku": "SWG-MCCB-250FP",
        "name": "250A 4-Pole MCCB (36kA Microprocessor)",
        "category": "Switchgear & Protection",
        "specifications": "250A, 4P, 415V AC, Icu 36kA, LSIG protection release, spreader links included",
        "unit": "Nos",
        "unit_price": "16400.00",
        "gst_rate": "18.00",
        "availability_status": "low_stock",
        "lead_time_days": 7,
    },
    {
        "sku": "SWG-CONT-32A",
        "name": "32A 3-Pole AC Power Contactor (230V Coil)",
        "category": "Switchgear & Protection",
        "specifications": "32A AC-3 duty, 3P + 1NO/1NC aux, 230V 50Hz coil, DIN/screw mount",
        "unit": "Nos",
        "unit_price": "1420.00",
        "gst_rate": "18.00",
        "availability_status": "in_stock",
        "lead_time_days": 3,
    },
    # 2. Cables & Wires (6)
    {
        "sku": "CAB-FR-15SQ",
        "name": "1.5 sq.mm FR PVC Copper Building Wire (90m Coil)",
        "category": "Cables & Wires",
        "specifications": "1.5 sq.mm, single-core stranded annealed copper, 1100V, Flame Retardant PVC, IS 694",
        "unit": "Coil",
        "unit_price": "1490.00",
        "gst_rate": "18.00",
        "availability_status": "in_stock",
        "lead_time_days": 1,
    },
    {
        "sku": "CAB-FR-25SQ",
        "name": "2.5 sq.mm FR PVC Copper Building Wire (90m Coil)",
        "category": "Cables & Wires",
        "specifications": "2.5 sq.mm, single-core stranded copper, 1100V, Flame Retardant PVC, IS 694",
        "unit": "Coil",
        "unit_price": "2380.00",
        "gst_rate": "18.00",
        "availability_status": "in_stock",
        "lead_time_days": 1,
    },
    {
        "sku": "CAB-FRLS-40SQ",
        "name": "4.0 sq.mm FRLS Copper Wire (90m Coil)",
        "category": "Cables & Wires",
        "specifications": "4.0 sq.mm, single-core copper, 1100V, Flame Retardant Low Smoke & Halogen",
        "unit": "Coil",
        "unit_price": "3690.00",
        "gst_rate": "18.00",
        "availability_status": "in_stock",
        "lead_time_days": 2,
    },
    {
        "sku": "CAB-ARM-4C16",
        "name": "4-Core x 16 sq.mm XLPE Armoured Aluminium Cable",
        "category": "Cables & Wires",
        "specifications": "4C x 16 sq.mm, aluminium conductor, XLPE insulated, GI strip armoured, 1.1kV, IS 7098",
        "unit": "Meter",
        "unit_price": "285.00",
        "gst_rate": "18.00",
        "availability_status": "in_stock",
        "lead_time_days": 3,
    },
    {
        "sku": "CAB-ARM-35C50",
        "name": "3.5-Core x 50 sq.mm XLPE Armoured Aluminium Cable",
        "category": "Cables & Wires",
        "specifications": "3.5C x 50 sq.mm, aluminium, XLPE, GI flat strip armoured, 1.1kV underground rated",
        "unit": "Meter",
        "unit_price": "620.00",
        "gst_rate": "18.00",
        "availability_status": "low_stock",
        "lead_time_days": 5,
    },
    {
        "sku": "CAB-CAT6-305",
        "name": "CAT6 UTP 23AWG Solid Copper LAN Cable (305m Box)",
        "category": "Cables & Wires",
        "specifications": "4-pair 23AWG bare solid copper, 250MHz, FR-PVC jacket, 305m pull box",
        "unit": "Box",
        "unit_price": "7850.00",
        "gst_rate": "18.00",
        "availability_status": "in_stock",
        "lead_time_days": 2,
    },
    # 3. Distribution Boards & Enclosures (4)
    {
        "sku": "DB-SPN-12W",
        "name": "12-Way SPN Double Door Distribution Board (IP43)",
        "category": "Distribution Boards",
        "specifications": "12-way single-phase + neutral, CRCA sheet steel, IP43, neutral/earth links, IK09",
        "unit": "Nos",
        "unit_price": "2150.00",
        "gst_rate": "18.00",
        "availability_status": "in_stock",
        "lead_time_days": 2,
    },
    {
        "sku": "DB-TPN-8W",
        "name": "8-Way TPN Double Door Distribution Board (IP43)",
        "category": "Distribution Boards",
        "specifications": "8-way three-phase + neutral, 8 incomer + 24 outgoing ways, powder coated RAL7035",
        "unit": "Nos",
        "unit_price": "4650.00",
        "gst_rate": "18.00",
        "availability_status": "in_stock",
        "lead_time_days": 3,
    },
    {
        "sku": "DB-VTPN-12W",
        "name": "12-Way Vertical TPN MCCB Distribution Board",
        "category": "Distribution Boards",
        "specifications": "Vertical TPN DB, 250A MCCB incomer provision, 12x3P/36x1P outgoing, IP43",
        "unit": "Nos",
        "unit_price": "12800.00",
        "gst_rate": "18.00",
        "availability_status": "made_to_order",
        "lead_time_days": 10,
    },
    {
        "sku": "DB-ENC-IP65",
        "name": "Weatherproof IP65 Industrial Enclosure (400x300x200mm)",
        "category": "Distribution Boards",
        "specifications": "400x300x200mm, 1.5mm CRCA powder coated, PU gasket, mounting plate included, IP65",
        "unit": "Nos",
        "unit_price": "3450.00",
        "gst_rate": "18.00",
        "availability_status": "in_stock",
        "lead_time_days": 4,
    },
    # 4. Lighting & Luminaires (4)
    {
        "sku": "LGT-PNL-36W",
        "name": "36W 2x2 Recessed LED Panel Light (6500K, IP20)",
        "category": "Lighting & Luminaires",
        "specifications": "36W, 3600 lumens, 6500K cool daylight, CRI>80, external driver with 2.5kV surge",
        "unit": "Nos",
        "unit_price": "1480.00",
        "gst_rate": "18.00",
        "availability_status": "in_stock",
        "lead_time_days": 2,
    },
    {
        "sku": "LGT-BAT-20W",
        "name": "20W 4ft LED Batten Tube Light (6500K)",
        "category": "Lighting & Luminaires",
        "specifications": "20W, 2000 lumens, polycarbonate housing, 140-270V wide input, 4ft",
        "unit": "Nos",
        "unit_price": "340.00",
        "gst_rate": "18.00",
        "availability_status": "in_stock",
        "lead_time_days": 2,
    },
    {
        "sku": "LGT-HBY-150W",
        "name": "150W Industrial LED High Bay Luminaire (IP65)",
        "category": "Lighting & Luminaires",
        "specifications": "150W, 19500 lumens, 5700K, die-cast aluminium heatsink, 6kV SPD, IP65",
        "unit": "Nos",
        "unit_price": "6950.00",
        "gst_rate": "18.00",
        "availability_status": "in_stock",
        "lead_time_days": 4,
    },
    {
        "sku": "LGT-FLD-100W",
        "name": "100W Outdoor LED Flood Light (IP66)",
        "category": "Lighting & Luminaires",
        "specifications": "100W, 12000 lumens, 5700K, toughened glass, 4kV surge protection, IP66",
        "unit": "Nos",
        "unit_price": "3650.00",
        "gst_rate": "18.00",
        "availability_status": "in_stock",
        "lead_time_days": 3,
    },
    # 5. Conduits & Cable Trays (4)
    {
        "sku": "CND-PVC-25H",
        "name": "25mm Heavy Duty Rigid PVC Conduit Pipe (3m Length)",
        "category": "Conduits & Cable Trays",
        "specifications": "25mm OD, heavy gauge 2.0mm wall, FRLS rigid uPVC, IS 9537 Part 3, 3m length",
        "unit": "Nos",
        "unit_price": "135.00",
        "gst_rate": "18.00",
        "availability_status": "in_stock",
        "lead_time_days": 2,
    },
    {
        "sku": "CND-GI-25",
        "name": "25mm Hot-Dip GI Conduit Pipe (3m Length)",
        "category": "Conduits & Cable Trays",
        "specifications": "25mm OD, 1.6mm wall, hot-dip galvanized steel, threaded ends with coupler",
        "unit": "Nos",
        "unit_price": "490.00",
        "gst_rate": "18.00",
        "availability_status": "in_stock",
        "lead_time_days": 3,
    },
    {
        "sku": "TRY-PERF-150",
        "name": "150x50mm Perforated GI Cable Tray (2.5m Length)",
        "category": "Conduits & Cable Trays",
        "specifications": "150mm W x 50mm H x 1.6mm thick, pre-galvanized GI, 2.5m standard length",
        "unit": "Nos",
        "unit_price": "890.00",
        "gst_rate": "18.00",
        "availability_status": "in_stock",
        "lead_time_days": 4,
    },
    {
        "sku": "TRY-LADD-300",
        "name": "300x75mm Ladder Type Hot-Dip GI Cable Tray (2.5m)",
        "category": "Conduits & Cable Trays",
        "specifications": "300mm W x 75mm H x 2.0mm thick, hot-dip galvanized, 250mm rung spacing",
        "unit": "Nos",
        "unit_price": "1950.00",
        "gst_rate": "18.00",
        "availability_status": "made_to_order",
        "lead_time_days": 8,
    },
    # 6. Earthing & Surge Protection (3)
    {
        "sku": "ERT-ROD-17X3",
        "name": "17.2mm x 3m Copper Bonded Earthing Rod (250 Micron)",
        "category": "Earthing & Surge Protection",
        "specifications": "17.2mm dia x 3000mm length, 250 micron pure copper bonding, UL 467 compliant",
        "unit": "Nos",
        "unit_price": "1780.00",
        "gst_rate": "18.00",
        "availability_status": "in_stock",
        "lead_time_days": 3,
    },
    {
        "sku": "ERT-CMP-25KG",
        "name": "Conductive Backfill Earthing Compound (25kg Bag)",
        "category": "Earthing & Surge Protection",
        "specifications": "Low-resistance bentonite-graphite earthing backfill compound, non-corrosive, 25kg",
        "unit": "Bag",
        "unit_price": "920.00",
        "gst_rate": "18.00",
        "availability_status": "in_stock",
        "lead_time_days": 2,
    },
    {
        "sku": "ERT-SPD-T2-4P",
        "name": "Type 2 4-Pole Surge Protection Device (40kA, 415V)",
        "category": "Earthing & Surge Protection",
        "specifications": "4P (3+1), Imax 40kA (8/20us), In 20kA, pluggable cartridges with status flag",
        "unit": "Nos",
        "unit_price": "4350.00",
        "gst_rate": "18.00",
        "availability_status": "in_stock",
        "lead_time_days": 3,
    },
    # 7. Metering, Timers & Automation (3)
    {
        "sku": "MTR-MFM-RS485",
        "name": "Digital 3-Phase Multifunction Panel Meter (RS485)",
        "category": "Metering & Automation",
        "specifications": "96x96mm panel mount, kWh/kVA/V/A/PF/Hz, Modbus RS485, Class 1.0 accuracy",
        "unit": "Nos",
        "unit_price": "2950.00",
        "gst_rate": "18.00",
        "availability_status": "in_stock",
        "lead_time_days": 3,
    },
    {
        "sku": "MTR-CT-250A5",
        "name": "250/5A Resin Cast Window Current Transformer",
        "category": "Metering & Automation",
        "specifications": "250/5A ratio, Class 1.0, 5VA burden, 30mm busbar window, IS 2705",
        "unit": "Nos",
        "unit_price": "540.00",
        "gst_rate": "18.00",
        "availability_status": "in_stock",
        "lead_time_days": 2,
    },
    {
        "sku": "MTR-APFC-8STG",
        "name": "8-Stage Automatic Power Factor Controller Relay",
        "category": "Metering & Automation",
        "specifications": "144x144mm, 8 relay stages, 415V AC sensing, 5A CT input, auto C/K detection",
        "unit": "Nos",
        "unit_price": "6200.00",
        "gst_rate": "18.00",
        "availability_status": "low_stock",
        "lead_time_days": 6,
    },
]

# 5 fictional B2B electrical / MEP customer profiles
DEMO_CUSTOMERS: List[Dict[str, Any]] = [
    {
        "name": "Meghdoot MEP Engineering Pvt. Ltd. (Demo)",
        "contact_person": "Vikram Kulkarni",
        "email": "procurement@meghdootmep-demo.local",
        "phone": "+91-98000-11101",
        "billing_address": "Suite 304, Tech Park One, Baner, Pune 411045 (Fictional)",
        "shipping_address": "Site B2, Hinjewadi Phase 3, Pune 411057 (Fictional)",
        "gstin": "27AABCM0000A1Z2",
    },
    {
        "name": "Kaveri Infra & Builders LLP (Demo)",
        "contact_person": "Ananya Deshmukh",
        "email": "rfq@kaveribuilders-demo.local",
        "phone": "+91-98000-11102",
        "billing_address": "18 MG Road, Indiranagar, Bengaluru 560038 (Fictional)",
        "shipping_address": "Whitefield Commercial Tower Site, Bengaluru 560066 (Fictional)",
        "gstin": "29AABCK0000B1Z8",
    },
    {
        "name": "Surya Industrial Automation Systems (Demo)",
        "contact_person": "Rajeshwar Rao",
        "email": "purchase@suryaauto-demo.local",
        "phone": "+91-98000-11103",
        "billing_address": "Plot 9, IDA Nacharam, Hyderabad 500076 (Fictional)",
        "shipping_address": "Plot 9, IDA Nacharam, Hyderabad 500076 (Fictional)",
        "gstin": "36AABCS0000C1Z4",
    },
    {
        "name": "Navrang Cold Storage & Logistics (Demo)",
        "contact_person": "Harpreet Singh",
        "email": "projects@navrangcold-demo.local",
        "phone": "+91-98000-11104",
        "billing_address": "NH-48 Logistics Hub, Manesar, Gurugram 122051 (Fictional)",
        "shipping_address": "NH-48 Logistics Hub, Manesar, Gurugram 122051 (Fictional)",
        "gstin": "06AABCN0000E1Z1",
    },
    {
        "name": "Coastal Port Warehousing Corp. (Demo)",
        "contact_person": "Meera Iyer",
        "email": "tenders@coastalport-demo.local",
        "phone": "+91-98000-11105",
        "billing_address": "Harbour Link Road, Panambur, Mangaluru 575010 (Fictional)",
        "shipping_address": "Warehouse Shed 4, Panambur, Mangaluru 575010 (Fictional)",
        "gstin": "29AABCC0000F1Z9",
    },
]

# 4 fictional sample inquiry texts (for Phase 3/4 testing & demo)
DEMO_INQUIRY_TEXTS: List[Dict[str, str]] = [
    {
        "filename": "sample_rfq_office_fitout.txt",
        "customer_name": "Meghdoot MEP Engineering Pvt. Ltd. (Demo)",
        "title": "Commercial Office Floor Electrical Fit-Out RFQ",
        "text": (
            "FICTIONAL DEMO INQUIRY\n"
            "From: Vikram Kulkarni, Meghdoot MEP Engineering Pvt. Ltd. (Demo)\n"
            "Project: Hinjewadi Commercial Floor-4 Fit-Out\n\n"
            "Please share your best quotation for the following items:\n"
            "1. 16A Single Pole MCB C-Curve 10kA - 45 Nos\n"
            "2. 32A TPN MCB 4-Pole - 6 Nos\n"
            "3. 40A 2-Pole RCCB 30mA - 8 Nos\n"
            "4. 2.5 sq.mm FR PVC Copper Wire (90m Coil) - 25 Coils\n"
            "5. 1.5 sq.mm FR PVC Copper Wire (90m Coil) - 20 Coils\n"
            "6. 8-Way TPN Double Door Distribution Board IP43 - 4 Nos\n"
            "7. 36W 2x2 Recessed LED Panel Light 6500K - 60 Nos\n"
            "8. 25mm Heavy Duty Rigid PVC Conduit Pipe (3m) - 120 Nos\n\n"
            "Delivery Requirement: Deliver to Hinjewadi Phase 3 site within 5 working days.\n"
            "Installation Requirement: Supply only; no site installation required.\n"
            "Additional Instructions: Mention GST 18% separately and provide 30 days quote validity."
        ),
    },
    {
        "filename": "sample_rfq_warehouse_lighting.txt",
        "customer_name": "Navrang Cold Storage & Logistics (Demo)",
        "title": "Warehouse High-Bay & Power Distribution RFQ",
        "text": (
            "FICTIONAL DEMO INQUIRY\n"
            "From: Harpreet Singh, Navrang Cold Storage & Logistics (Demo)\n\n"
            "Required items for Shed-2 expansion:\n"
            "- 150W Industrial LED High Bay Luminaire IP65: 24 Nos\n"
            "- 100W Outdoor LED Flood Light IP66: 8 Nos\n"
            "- 100A 4-Pole MCCB 25kA: 3 Nos\n"
            "- 4-Core x 16 sq.mm XLPE Armoured Aluminium Cable: 250 Meters\n"
            "- 150x50mm Perforated GI Cable Tray (2.5m): 40 Nos\n"
            "- Type 2 4-Pole Surge Protection Device 40kA: 2 Nos\n\n"
            "Delivery: Immediate dispatch to Manesar Logistics Hub.\n"
            "Installation: Include supervision support if available, otherwise supply-only quote."
        ),
    },
    {
        "filename": "sample_rfq_panel_builder.txt",
        "customer_name": "Surya Industrial Automation Systems (Demo)",
        "title": "MCC Panel & Metering Components RFQ",
        "text": (
            "FICTIONAL DEMO INQUIRY\n"
            "From: Rajeshwar Rao, Surya Industrial Automation Systems (Demo)\n\n"
            "Need pricing and lead time for:\n"
            "1) 250A 4-Pole MCCB 36kA Microprocessor - 2 Nos\n"
            "2) 32A 3-Pole AC Power Contactor 230V Coil - 12 Nos\n"
            "3) Digital 3-Phase Multifunction Panel Meter RS485 - 4 Nos\n"
            "4) 250/5A Resin Cast Current Transformer - 6 Nos\n"
            "5) 8-Stage APFC Controller Relay - 1 Nos\n"
            "6) Weatherproof IP65 Enclosure 400x300x200mm - 5 Nos\n\n"
            "Delivery Requirement: Within 7 days at IDA Nacharam.\n"
            "Additional Instructions: Confirm test certificates and warranty terms."
        ),
    },
    {
        "filename": "sample_rfq_earthing_and_cabling.txt",
        "customer_name": "Coastal Port Warehousing Corp. (Demo)",
        "title": "Earthing Pit & Feeder Cable Supply RFQ",
        "text": (
            "FICTIONAL DEMO INQUIRY\n"
            "From: Meera Iyer, Coastal Port Warehousing Corp. (Demo)\n\n"
            "Requesting quotation for:\n"
            "- 17.2mm x 3m Copper Bonded Earthing Rod: 16 Nos\n"
            "- Conductive Backfill Earthing Compound 25kg Bag: 32 Bags\n"
            "- 3.5-Core x 50 sq.mm XLPE Armoured Aluminium Cable: 180 Meters\n"
            "- 300x75mm Ladder Type Hot-Dip GI Cable Tray (2.5m): 30 Nos\n"
            "- CAT6 UTP 23AWG Solid Copper LAN Cable 305m Box: 4 Boxes\n\n"
            "Delivery: Panambur Shed 4, Mangaluru. Unloading by buyer.\n"
            "Additional Instructions: Quote must include freight/packing charges if applicable."
        ),
    },
]
