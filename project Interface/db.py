#!/usr/bin/env python3
"""
KrishiRent: Database Schema & Seeder
Agricultural Equipment Rental Platform for Farmers
"""

import sqlite3
import os
import json
from datetime import datetime, timedelta

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
DB_PATH = os.path.join(DATA_DIR, "krishirent.db")

def get_db_connection():
    os.makedirs(DATA_DIR, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db_connection()
    cursor = conn.cursor()

    # Enable foreign keys
    cursor.execute("PRAGMA foreign_keys = ON;")

    # Categories Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS categories (
        id TEXT PRIMARY KEY,
        name_en TEXT NOT NULL,
        name_hi TEXT NOT NULL,
        icon TEXT NOT NULL,
        description_en TEXT,
        description_hi TEXT
    );
    """)

    # Equipment Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS equipment (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title_en TEXT NOT NULL,
        title_hi TEXT NOT NULL,
        category_id TEXT NOT NULL,
        brand TEXT NOT NULL,
        model TEXT NOT NULL,
        hp_rating INTEGER DEFAULT 0,
        year INTEGER DEFAULT 2022,
        rate_per_day REAL NOT NULL,
        rate_per_hour REAL NOT NULL,
        rate_per_acre REAL NOT NULL,
        location TEXT NOT NULL,
        village TEXT NOT NULL,
        district TEXT NOT NULL,
        state TEXT NOT NULL,
        distance_km REAL DEFAULT 5.0,
        operator_available INTEGER DEFAULT 1,     -- 1: Yes, 0: No
        operator_rate_day REAL DEFAULT 400.0,
        fuel_included INTEGER DEFAULT 0,          -- 1: Included, 0: By Renter
        delivery_available INTEGER DEFAULT 1,     -- 1: Available, 0: Pickup only
        delivery_charge_per_km REAL DEFAULT 25.0,
        rating REAL DEFAULT 4.8,
        review_count INTEGER DEFAULT 12,
        status TEXT DEFAULT 'available',           -- 'available', 'rented', 'maintenance'
        image_url TEXT NOT NULL,
        badge TEXT DEFAULT 'Top Rated',
        owner_name TEXT NOT NULL,
        owner_phone TEXT NOT NULL,
        owner_whatsapp TEXT NOT NULL,
        owner_chc_id TEXT DEFAULT 'CHC-NORTH-204',
        specs_json TEXT,                          -- JSON encoded specs
        description_en TEXT,
        description_hi TEXT,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (category_id) REFERENCES categories (id)
    );
    """)

    # Bookings Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS bookings (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        booking_code TEXT UNIQUE NOT NULL,
        equipment_id INTEGER NOT NULL,
        renter_name TEXT NOT NULL,
        renter_phone TEXT NOT NULL,
        renter_village TEXT NOT NULL,
        renter_district TEXT NOT NULL,
        start_date TEXT NOT NULL,
        end_date TEXT NOT NULL,
        rental_type TEXT NOT NULL,              -- 'daily', 'hourly', 'acre'
        units REAL NOT NULL,                    -- number of days, hours, or acres
        need_operator INTEGER DEFAULT 1,
        need_delivery INTEGER DEFAULT 0,
        crop_type TEXT DEFAULT 'Wheat / Rice',
        farm_acreage REAL DEFAULT 5.0,
        special_instructions TEXT,
        base_cost REAL NOT NULL,
        operator_cost REAL DEFAULT 0.0,
        delivery_cost REAL DEFAULT 0.0,
        security_deposit REAL DEFAULT 1000.0,
        total_cost REAL NOT NULL,
        status TEXT DEFAULT 'pending',          -- 'pending', 'confirmed', 'in_progress', 'completed', 'cancelled'
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (equipment_id) REFERENCES equipment (id)
    );
    """)

    # Reviews Table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS reviews (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        equipment_id INTEGER NOT NULL,
        reviewer_name TEXT NOT NULL,
        reviewer_village TEXT NOT NULL,
        rating INTEGER NOT NULL,
        comment TEXT NOT NULL,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (equipment_id) REFERENCES equipment (id)
    );
    """)

    conn.commit()
    seed_data_if_empty(conn)
    conn.close()

def seed_data_if_empty(conn):
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM categories")
    if cursor.fetchone()[0] > 0:
        return

    # Seed Categories
    categories = [
        ("tractors", "Tractors & Heavy Power", "ट्रैक्टर एवं भारी शक्ति", "🚜", "High horsepower tractors for ploughing, tilling & haulage", "जुताई, बुवाई व भारी ढुलाई के लिए उच्च क्षमता वाले ट्रैक्टर"),
        ("harvesters", "Harvesters & Reapers", "हार्वेस्टर एवं रीपर", "🌾", "Combine harvesters, paddy reapers and cutters", "कंबाइन हार्वेस्टर, धान रीपर एवं फसल कटाई की मशीनें"),
        ("tillage", "Tillage & Land Prep", "जुताई एवं भूमि तैयारी", "⛏️", "Rotavators, disc harrows, cultivators and laser levelers", "रोटावेटर, डिस्क हैरो, कल्टीवेटर और लेजर लैंड लेवलर"),
        ("sowing", "Sowing & Planting", "बुवाई एवं रोपाई उपकरण", "🌱", "Seed drills, super seeders, transplanters and planters", "सीड ड्रिल, सुपर सीडर, पैडी ट्रांसप्लांटर और प्लांटर"),
        ("sprayers", "Drones & Smart Sprayers", "ड्रोन एवं स्मार्ट स्प्रेयर", "🚁", "Agri-drones, boom sprayers and battery power sprayers", "कीटनाशक छिड़काव ड्रोन, बूम स्प्रेयर एवं पावर स्प्रेयर"),
        ("irrigation", "Irrigation & Pumps", "सिंचाई पंप एवं उपकरण", "💧", "Diesel pumps, solar portable pumps and drip sets", "डीजल पंप सेट, सौर मोबाइल पंप और ड्रिप सिंचाई उपकरण"),
        ("postharvest", "Threshers & Balers", "थ्रेशर एवं स्ट्रॉ बेलर", "📦", "Multi-crop threshers, straw reapers and balers", "मल्टी-क्रॉप थ्रेशर, पराली बेलर एवं स्टोरेज उपकरण"),
        ("orchard", "Mini Power Weeders", "पावर वीडर व बागवानी", "🌿", "Compact tillers, brush cutters for sugarcane & orchards", "छोटे पावर टिलर, ब्रश कटर और बागवानी यंत्र")
    ]
    cursor.executemany("""
        INSERT INTO categories (id, name_en, name_hi, icon, description_en, description_hi)
        VALUES (?, ?, ?, ?, ?, ?)
    """, categories)

    # Seed Equipment
    equipment_items = [
        (
            "Mahindra 575 DI Sarpanch (45 HP)",
            "महिंद्रा 575 डीआई सरपंच (45 एचपी)",
            "tractors",
            "Mahindra",
            "575 DI Sarpanch",
            45,
            2023,
            2200.0,
            350.0,
            750.0,
            "Rampur Kalan, Meerut",
            "Rampur Kalan",
            "Meerut",
            "Uttar Pradesh",
            3.2,
            1,
            400.0,
            0,
            1,
            25.0,
            4.9,
            38,
            "available",
            "https://images.unsplash.com/photo-1592982537447-6f233b2a59d9?auto=format&fit=crop&w=900&q=80",
            "Farmer Choice",
            "Rameshwar Chaudhary",
            "+91 98765 43210",
            "9876543210",
            "CHC-UP-MRT-102",
            json.dumps({
                "fuel_type": "Diesel",
                "pto_hp": "39.8 HP",
                "lifting_capacity": "1600 kg",
                "steering": "Mechanical / Power",
                "gearbox": "8 Forward + 2 Reverse",
                "ideal_for": "Ploughing, Rotavator, Trolley Haulage"
            }),
            "Extremely dependable 45 HP workhorse. Low diesel consumption, well maintained with new MRF rear tyres. Equipped with heavy drawbar and dual clutch. Perfect for puddling, rotavator, and general farm work.",
            "अत्यधिक विश्वसनीय 45 एचपी का भरोसेमंद ट्रैक्टर। कम डीजल खपत, नए एमआरएफ टायर और बढ़िया रखरखाव। जुताई, रोटावेटर और ढुलाई के लिए सबसे उत्तम।"
        ),
        (
            "John Deere 5310 4WD GearPro (55 HP)",
            "जॉन डियर 5310 4WD गियरप्रो (55 एचपी)",
            "tractors",
            "John Deere",
            "5310 GearPro 4WD",
            55,
            2024,
            3500.0,
            550.0,
            1100.0,
            "Karnal Farm Hub, Karnal",
            "Taraori",
            "Karnal",
            "Haryana",
            6.8,
            1,
            500.0,
            1,
            1,
            30.0,
            4.95,
            54,
            "available",
            "https://images.unsplash.com/photo-1544197150-b99a580bb7a8?auto=format&fit=crop&w=900&q=80",
            "Premium Heavy",
            "Sardar Gurpreet Singh",
            "+91 98123 45678",
            "9812345678",
            "CHC-HR-KRN-045",
            json.dumps({
                "fuel_type": "Diesel (Turbocharged)",
                "pto_hp": "49.5 HP",
                "lifting_capacity": "2000 kg",
                "drive": "4 Wheel Drive (4WD)",
                "gearbox": "12 Forward + 4 Reverse SyncReverser",
                "ideal_for": "Laser Leveler, Deep Subsoiling, Heavy Tillage"
            }),
            "Latest 2024 Model 4WD John Deere. Unstoppable traction in wet paddy and hard soil. Comes with experienced operator. Diesel included option available. Air-conditioned cabin option keeps operator fatigue free for continuous night operations.",
            "लेटेस्ट 2024 मॉडल 4-व्हील ड्राइव ट्रैक्टर। गीले धान के खेतों और कठोर मिट्टी में बेजोड़ खिंचाव। कुशल ऑपरेटर उपलब्ध।"
        ),
        (
            "Shaktiman Regular Light Rotavator (7 Feet / 48 Blades)",
            "शक्तिमान रेगुलर रोटावेटर (7 फीट / 48 ब्लेड)",
            "tillage",
            "Shaktiman",
            "Semi-Champion 7ft",
            0,
            2023,
            1200.0,
            220.0,
            600.0,
            "Bilaspur Road, Muzaffarnagar",
            "Bilaspur",
            "Muzaffarnagar",
            "Uttar Pradesh",
            4.1,
            0,
            0.0,
            0,
            1,
            20.0,
            4.8,
            29,
            "available",
            "https://images.unsplash.com/photo-1500937386664-56d1dfef3854?auto=format&fit=crop&w=900&q=80",
            "Super Tiller",
            "Suresh Patel",
            "+91 97234 56789",
            "9723456789",
            "CHC-UP-MZN-078",
            json.dumps({
                "blades": "48 Boron Steel L-Type Blades",
                "working_width": "2.1 meters (7 Feet)",
                "tractor_required": "45 to 60 HP",
                "gearbox_type": "Multi-Speed Heavy Duty",
                "ideal_for": "Fine seedbed preparation, sugarcane stubble mulch"
            }),
            "Genuine Shaktiman 7-foot rotavator with brand new boron blades. Finely pulverizes soil in a single pass saving valuable tractor fuel. Can be hitched to any 45+ HP tractor.",
            "असली शक्तिमान 7 फीट रोटावेटर नए बोरॉन ब्लेड के साथ। एक ही फेरे में मिट्टी को बारीक भुरभुरा बनाता है। 45 एचपी से बड़े किसी भी ट्रैक्टर पर उपयोगी।"
        ),
        (
            "Preet 987 Self-Propelled Combine Harvester",
            "प्रीत 987 कंबाइन हार्वेस्टर (गेहूं व धान)",
            "harvesters",
            "Preet Agro",
            "987 Deluxe",
            101,
            2023,
            16000.0,
            2200.0,
            2100.0,
            "GT Road Hub, Ludhiana",
            "Sahnewal",
            "Ludhiana",
            "Punjab",
            11.4,
            1,
            800.0,
            1,
            1,
            50.0,
            4.9,
            72,
            "available",
            "https://images.unsplash.com/photo-1500382017468-9049fed747ef?auto=format&fit=crop&w=900&q=80",
            "Harvest King",
            "Harjit Singh Gill",
            "+91 98450 11223",
            "9845011223",
            "CHC-PB-LDH-012",
            json.dumps({
                "cutter_bar_width": "14 Feet Heavy Duty",
                "grain_tank_capacity": "2.4 Cubic Metres",
                "crop_suitability": "Wheat, Paddy, Soyabean, Mustard",
                "crew": "2 Certified Operators Included",
                "loss_percentage": "< 1.2% grain loss"
            }),
            "High throughput self-propelled combine harvester. Cleans and separates grain cleanly with negligible breakage. Straw chopper attachment installed to prevent burning. Crew arrives directly on farm with diesel tanker.",
            "उच्च गति और सफाई से कटाई करने वाला कंबाइन हार्वेस्टर। गेहूं, धान और सरसों के लिए सर्वोत्तम। स्ट्रॉ चॉपर से लैस ताकि पराली न जलानी पड़े।"
        ),
        (
            "DJI Agras T40 Agricultural Drone Sprayer",
            "डीजेआई अग्रास टी40 कृषि ड्रोन स्प्रेयर",
            "sprayers",
            "DJI Agriculture",
            "Agras T40 (40L)",
            0,
            2024,
            4800.0,
            950.0,
            420.0,
            "Kisan Drone Centre, Panipat",
            "Samalkha",
            "Panipat",
            "Haryana",
            8.2,
            1,
            0.0,
            1,
            1,
            0.0,
            5.0,
            61,
            "available",
            "https://images.unsplash.com/photo-1508614589041-895b88991e3e?auto=format&fit=crop&w=900&q=80",
            "DGCA Certified",
            "Er. Vikrant Sharma",
            "+91 99887 66554",
            "9988766554",
            "CHC-HR-DRN-001",
            json.dumps({
                "spray_tank": "40 Litres Liquid / 50 kg Granules",
                "coverage_speed": "40 Acres per hour",
                "pilot": "DGCA Licensed Drone Pilot Included",
                "sensors": "Active Phased Array Radar + Binocular Vision",
                "savings": "Saves 90% water & 30% pesticide cost"
            }),
            "Ultra-modern 40L agricultural drone. Covers 1 acre in just 5-7 minutes with uniform microscopic droplet penetration under leaves. Includes pilot, generator, and fast-charging flight packs. Safe zero-exposure spraying for tall crops like sugarcane and cotton.",
            "अत्याधुनिक 40 लीटर कृषि ड्रोन। 1 एकड़ में सिर्फ 5-7 मिनट में एकसमान छिड़काव। डीजीसीए प्रमाणित पायलट और जेनरेटर साथ आएगा।"
        ),
        (
            "Spectra Precision Laser Land Leveler with Dual Slope",
            "स्पेक्ट्रा लेजर लैंड लेवलर (सटीक समतलीकरण)",
            "tillage",
            "Trimble / Spectra",
            "LaserMaster 800",
            0,
            2023,
            2800.0,
            450.0,
            900.0,
            "Rohtak Agro Services, Rohtak",
            "Kalanaur",
            "Rohtak",
            "Haryana",
            7.5,
            1,
            400.0,
            0,
            1,
            25.0,
            4.85,
            41,
            "available",
            "https://images.unsplash.com/photo-1589923188900-85dae523342b?auto=format&fit=crop&w=900&q=80",
            "Water Saver",
            "Satish Kumar Dahiya",
            "+91 94160 88990",
            "9416088990",
            "CHC-HR-RTK-089",
            json.dumps({
                "working_range": "800m Radius Rotating Transmitter",
                "blade_width": "7 Feet Heavy Duty Grade-O-Box",
                "receiver": "High precision digital mast receiver",
                "water_saving": "Reduces irrigation water by 30-35%"
            }),
            "Micro-precision laser leveling unit. Perfectly levels uneven fields to millimeter tolerance, eliminating water stagnation and saving thousands in irrigation diesel and electricity.",
            "खेतों को मिलीमीटर की सटीकता से समतल करने वाला लेजर लेवलर। 30-35% पानी की बचत और फसल की पैदावार में 15% की वृद्धि।"
        ),
        (
            "Super Seeder (Zero-Tillage Stubble Wheat Sowing)",
            "सुपर सीडर (पराली प्रबंधन व सीधी गेहूं बुवाई)",
            "sowing",
            "Fieldking",
            "Super Seeder Pro 8ft",
            0,
            2023,
            2500.0,
            400.0,
            950.0,
            "Kurukshetra Agro Link, Kurukshetra",
            "Pehowa",
            "Kurukshetra",
            "Haryana",
            9.1,
            1,
            400.0,
            0,
            1,
            25.0,
            4.9,
            33,
            "available",
            "https://images.unsplash.com/photo-1625246333195-78d9c38ad449?auto=format&fit=crop&w=900&q=80",
            "Eco Sowing",
            "Jaswinder Sandhu",
            "+91 98720 55667",
            "9872055667",
            "CHC-HR-KRK-114",
            json.dumps({
                "plough_tines": "Heavy boron rotor blades",
                "seeding_rows": "11 Rows with Depth Controller",
                "fertilizer_box": "Dual metering for DAP / Urea",
                "tractor_requirement": "55+ HP Dual Clutch Tractor"
            }),
            "Sows wheat directly into standing paddy stubble without needing prior burning or multiple tilling passes. Conserves soil moisture, eliminates burning fines, and ensures high germination.",
            "धान की कटाई के तुरंत बाद पराली में सीधे गेहूं बोने की आधुनिक मशीन। पराली जलाने की आवश्यकता नहीं, खाद व बीज एक साथ।"
        ),
        (
            "Kubota 4-Row Walk-Behind Paddy Transplanter",
            "कुबोटा 4-रो धान रोपाई मशीन",
            "sowing",
            "Kubota",
            "NSP-4W",
            5,
            2023,
            2000.0,
            350.0,
            850.0,
            "Tirathpur Rice Cluster, Karnal",
            "Gharaunda",
            "Karnal",
            "Haryana",
            5.5,
            1,
            400.0,
            0,
            1,
            20.0,
            4.75,
            25,
            "available",
            "https://images.unsplash.com/photo-1595974482597-4b8da8879bc5?auto=format&fit=crop&w=900&q=80",
            "Fast Planting",
            "Manmohan Rawat",
            "+91 93150 77889",
            "9315077889",
            "CHC-HR-KRN-190",
            json.dumps({
                "rows": "4 Rows simultaneously (30cm spacing)",
                "engine": "Air-cooled 4-Stroke OHV Petrol",
                "speed": "Plants 3-4 Acres per day",
                "depth_control": "5-step hydraulic adjustment"
            }),
            "Eliminates reliance on hard-to-find transplanting laborers. Plants uniform nursery seedlings at exact depths for optimum tillering and 25% higher paddy yield.",
            "मजदूरों की कमी से छुटकारा। धान की पौध की सटीक दूरी और गहराई पर रोपाई। पौधों में अधिक कल्ले फूटते हैं।"
        ),
        (
            "Kirloskar 7.5 HP Portable Diesel Water Pump Set",
            "किर्लोस्कर 7.5 एचपी डीजल सिंचाई पंप सेट",
            "irrigation",
            "Kirloskar",
            "Mega-Flow 75D",
            7,
            2023,
            650.0,
            120.0,
            300.0,
            "Ganga Canal Bank, Garhmukteshwar",
            "Brijghat",
            "Hapur",
            "Uttar Pradesh",
            2.9,
            0,
            0.0,
            0,
            1,
            15.0,
            4.7,
            46,
            "available",
            "https://images.unsplash.com/photo-1574943320219-553eb213f72d?auto=format&fit=crop&w=900&q=80",
            "Reliable Pump",
            "Anil Yadav",
            "+91 96540 22334",
            "9654022334",
            "CHC-UP-HPR-032",
            json.dumps({
                "suction_delivery": "3 x 3 Inches Delivery Pipe",
                "fuel_consumption": "0.85 L / hour",
                "delivery_head": "Up to 24 meters",
                "accessories": "Includes 30ft suction hose & foot valve"
            }),
            "Sturdy trolley-mounted 7.5 HP diesel pump. Perfect for canal lifting, borewell backup, or emergency flood drainage. Very economical on fuel.",
            "ट्रॉली पर लगा हुआ 7.5 एचपी डीजल पंप सेट। नहर से पानी खींचने व बोरवेल खराब होने पर आपातकालीन सिंचाई के लिए आदर्श।"
        ),
        (
            "Multi-Crop High Capacity Thresher (Tractor PTO)",
            "मल्टी-क्रॉप हाई कैपेसिटी थ्रेशर (गेहूं, चना, सरसों)",
            "postharvest",
            "Punjab Agro",
            "Tokri Model 2023",
            0,
            2023,
            1600.0,
            280.0,
            650.0,
            "Sonepat Mandi Link, Sonepat",
            "Murthal",
            "Sonepat",
            "Haryana",
            4.8,
            1,
            350.0,
            0,
            1,
            20.0,
            4.8,
            28,
            "available",
            "https://images.unsplash.com/photo-1597916829826-02e5bb4a54e0?auto=format&fit=crop&w=900&q=80",
            "Clean Grain",
            "Jai Bhagwan Sharma",
            "+91 98960 44556",
            "9896044556",
            "CHC-HR-SNP-044",
            json.dumps({
                "crops": "Wheat, Mustard, Soybean, Millets, Chickpea",
                "straw_making": "Produces superfine cattle fodder (bhusa)",
                "cleaner_blowers": "Dual cyclone dust and chaff blowers",
                "output": "15 to 22 Quintals grain per hour"
            }),
            "High output basket-feed thresher with safety reverse gear. Produces ultra-clean grain ready for direct APMC Mandi sale and fine cattle fodder.",
            "अत्यंत साफ दाना और महीन भूसा तैयार करने वाला टोकरी मॉडल थ्रेशर। गेहूं, सरसों और चना के लिए सबसे बढ़िया।"
        ),
        (
            "Round Straw Baler (Paddy & Wheat Stubble)",
            "स्ट्रॉ बेलर (पराली के गोल बंडल बनाने वाली मशीन)",
            "postharvest",
            "Fieldking / New Holland",
            "Bio-Baler 50",
            0,
            2024,
            3600.0,
            650.0,
            850.0,
            "Kaithal Bio-Energy Link, Kaithal",
            "Kalayat",
            "Kaithal",
            "Haryana",
            12.8,
            1,
            500.0,
            0,
            1,
            30.0,
            4.9,
            19,
            "available",
            "https://images.unsplash.com/photo-1500937386664-56d1dfef3854?auto=format&fit=crop&w=900&q=80",
            "Zero Stubble",
            "Davinder Brar",
            "+91 98770 33445",
            "9877033445",
            "CHC-HR-KTH-008",
            json.dumps({
                "bale_size": "50x70 cm Compact Round Bales (25-30 kg)",
                "capacity": "80 to 110 Bales per hour",
                "twine": "Automatic net and twine wrapping mechanism",
                "sell_bales": "Sell bales directly to bio-ethanol / power plants"
            }),
            "Ties crop residue into tight compact bales. Sell bales directly to ethanol plants or biomass factories for extra profit instead of spending money to clear the field.",
            "पराली के 25-30 किलो के गोल बंडल बनाती है। बंडलों को बायोमास प्लांट को बेचकर अतिरिक्त कमाई करें।"
        ),
        (
            "Honda F300 Power Weeder & Mini Tiller (Petrol)",
            "होंडा एफ300 पावर वीडर व मिनी टिलर",
            "orchard",
            "Honda India Power",
            "F300 Mini Tiller",
            2,
            2023,
            800.0,
            150.0,
            450.0,
            "Himalayan Foothill Orchards, Dehradun",
            "Doiwala",
            "Dehradun",
            "Uttarakhand",
            5.2,
            0,
            0.0,
            0,
            1,
            15.0,
            4.85,
            31,
            "available",
            "https://images.unsplash.com/photo-1530507629858-e4977d30e9e0?auto=format&fit=crop&w=900&q=80",
            "Orchard Special",
            "Manoj Joshi",
            "+91 94560 11223",
            "9456011223",
            "CHC-UK-DDN-015",
            json.dumps({
                "fuel": "Petrol (4-Stroke OHV Engine)",
                "weight": "37 kg (Highly portable)",
                "tilling_width": "45 cm adjustable",
                "ideal_for": "Vegetable beds, Sugarcane weeding, Apple/Mango orchards"
            }),
            "Lightweight, powerful, and easy for any farmer to guide with one hand. Removes stubborn weeds between plant rows without damaging root zones.",
            "सब्जियों और बागवानी के लिए हल्का और ताकतवर पावर वीडर। कतारों के बीच से खरपतवार निकालने में बहुत आसान।"
        )
    ]

    cursor.executemany("""
        INSERT INTO equipment (
            title_en, title_hi, category_id, brand, model, hp_rating, year,
            rate_per_day, rate_per_hour, rate_per_acre, location, village,
            district, state, distance_km, operator_available, operator_rate_day,
            fuel_included, delivery_available, delivery_charge_per_km,
            rating, review_count, status, image_url, badge, owner_name,
            owner_phone, owner_whatsapp, owner_chc_id, specs_json,
            description_en, description_hi
        ) VALUES (
            ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?,
            ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
        )
    """, equipment_items)

    # Seed Sample Reviews
    sample_reviews = [
        (1, "Jagdish Prasad", "Kishanpur", 5, "Brought the Mahindra tractor on rent for 3 days of wheat tilling. Machine is very powerful and diesel average was outstanding!"),
        (1, "Mahesh Verma", "Hathras", 5, "Rameshwar ji provided machine with driver on time at 6 AM. Clean work, highly recommend."),
        (2, "Kuldeep Singh", "Karnal", 5, "5310 4WD is a beast in laser leveling. 6 acres leveled in one day with pinpoint accuracy."),
        (4, "Amrik Singh", "Ludhiana", 5, "Harvested 25 acres of paddy in 2 days. Negligible grain loss and great chopper attachment."),
        (5, "Ravinder Rana", "Gharaunda", 5, "Booked the T40 drone for sugarcane borer spray. Covered 12 acres before lunchtime. Zero crop damage!"),
        (6, "Balkishan Sharma", "Rohtak", 5, "Laser leveler reduced my borewell running time from 6 hours to 3.5 hours per watering.")
    ]
    cursor.executemany("""
        INSERT INTO reviews (equipment_id, reviewer_name, reviewer_village, rating, comment)
        VALUES (?, ?, ?, ?, ?)
    """, sample_reviews)

    # Seed Sample Bookings
    sample_bookings = [
        ("KR-2026-9041", 1, "Rajesh Kumar", "+91 98111 22334", "Rampur", "Meerut", "2026-12-02", "2026-12-04", "daily", 3, 1, 1, "Wheat", 8.0, "Please deliver early morning at canal gate", 6600.0, 1200.0, 80.0, 1000.0, 8880.0, "confirmed"),
        ("KR-2026-8812", 5, "Hardeep Cheema", "+91 98222 33445", "Samalkha", "Panipat", "2026-12-05", "2026-12-05", "acre", 10, 1, 0, "Mustard & Wheat", 10.0, "Drone spray for aphid pest prevention", 4200.0, 0.0, 0.0, 500.0, 4700.0, "pending"),
        ("KR-2026-7649", 3, "Devendra Tyagi", "+91 98333 44556", "Bilaspur", "Muzaffarnagar", "2026-11-28", "2026-11-29", "daily", 2, 0, 0, "Sugarcane", 4.0, "Self pickup from Bilaspur godown", 2400.0, 0.0, 0.0, 500.0, 2900.0, "completed")
    ]
    cursor.executemany("""
        INSERT INTO bookings (
            booking_code, equipment_id, renter_name, renter_phone, renter_village,
            renter_district, start_date, end_date, rental_type, units,
            need_operator, need_delivery, crop_type, farm_acreage,
            special_instructions, base_cost, operator_cost, delivery_cost,
            security_deposit, total_cost, status
        ) VALUES (
            ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?
        )
    """, sample_bookings)

    conn.commit()

if __name__ == "__main__":
    init_db()
    print("KrishiRent database initialized with tables and realistic seed data.")
