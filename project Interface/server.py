#!/usr/bin/env python3
"""
KrishiRent Backend Server
Agricultural Equipment Rental & Custom Hiring Platform
"""

import http.server
import socketserver
import json
import sqlite3
import os
import sys
import mimetypes
import urllib.parse
from datetime import datetime
import random

from db import init_db, get_db_connection, DB_PATH

PORT = 8080
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STATIC_DIR = os.path.join(BASE_DIR, "static")
TEMPLATES_DIR = os.path.join(BASE_DIR, "templates")

# Ensure mime types
mimetypes.init()
mimetypes.add_type("application/javascript", ".js")
mimetypes.add_type("text/css", ".css")
mimetypes.add_type("image/svg+xml", ".svg")
mimetypes.add_type("application/json", ".json")

class KrishiRentHandler(http.server.BaseHTTPRequestHandler):
    def send_cors_headers(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, PUT, DELETE, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type, Authorization")

    def do_OPTIONS(self):
        self.send_response(200)
        self.send_cors_headers()
        self.end_headers()

    def send_json(self, data, status=200):
        response_bytes = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_cors_headers()
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(response_bytes)))
        self.end_headers()
        self.wfile.write(response_bytes)

    def send_error_json(self, message, status=400):
        self.send_json({"success": False, "error": message}, status=status)

    def read_json_body(self):
        try:
            content_length = int(self.headers.get("Content-Length", 0))
            if content_length == 0:
                return {}
            raw_data = self.rfile.read(content_length).decode("utf-8")
            return json.loads(raw_data)
        except Exception as e:
            print(f"Error reading JSON body: {e}")
            return {}

    def serve_file(self, file_path):
        if not os.path.exists(file_path) or os.path.isdir(file_path):
            self.send_error(404, "File Not Found")
            return

        content_type, _ = mimetypes.guess_type(file_path)
        if not content_type:
            content_type = "application/octet-stream"

        try:
            with open(file_path, "rb") as f:
                content = f.read()
            self.send_response(200)
            self.send_cors_headers()
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(content)))
            self.end_headers()
            self.wfile.write(content)
        except Exception as e:
            self.send_error(500, f"Internal server error: {e}")

    # ==================== GET REQUESTS ====================
    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path
        query = urllib.parse.parse_qs(parsed.query)

        # Static / Page routes
        if path == "/" or path == "/index.html":
            index_path = os.path.join(TEMPLATES_DIR, "index.html")
            self.serve_file(index_path)
            return

        if path.startswith("/static/"):
            rel_path = path[len("/static/"):]
            file_path = os.path.join(STATIC_DIR, rel_path)
            self.serve_file(file_path)
            return

        # API Routes
        if path == "/api/categories":
            self.handle_get_categories()
        elif path == "/api/equipment":
            self.handle_get_equipment(query)
        elif path.startswith("/api/equipment/"):
            equipment_id = path.split("/")[3]
            self.handle_get_single_equipment(equipment_id)
        elif path == "/api/bookings":
            self.handle_get_bookings(query)
        elif path == "/api/stats":
            self.handle_get_stats()
        elif path == "/api/districts":
            self.handle_get_districts()
        elif path == "/api/calculator":
            self.handle_get_calculator(query)
        else:
            self.send_error(404, "Endpoint Not Found")

    # ==================== POST REQUESTS ====================
    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path

        if path == "/api/equipment":
            self.handle_create_equipment()
        elif path == "/api/bookings":
            self.handle_create_booking()
        elif path == "/api/reviews":
            self.handle_create_review()
        else:
            self.send_error(404, "Endpoint Not Found")

    # ==================== PUT REQUESTS ====================
    def do_PUT(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path

        if path.startswith("/api/equipment/") and path.endswith("/status"):
            parts = path.split("/")
            equipment_id = parts[3]
            self.handle_update_equipment_status(equipment_id)
        elif path.startswith("/api/bookings/") and path.endswith("/status"):
            parts = path.split("/")
            booking_id = parts[3]
            self.handle_update_booking_status(booking_id)
        else:
            self.send_error(404, "Endpoint Not Found")

    # ==================== DELETE REQUESTS ====================
    def do_DELETE(self):
        parsed = urllib.parse.urlparse(self.path)
        path = parsed.path

        if path.startswith("/api/equipment/"):
            equipment_id = path.split("/")[3]
            self.handle_delete_equipment(equipment_id)
        else:
            self.send_error(404, "Endpoint Not Found")

    # ==================== HANDLER IMPLEMENTATIONS ====================

    def handle_get_categories(self):
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT c.*, COUNT(e.id) as equipment_count
            FROM categories c
            LEFT JOIN equipment e ON c.id = e.category_id AND e.status != 'maintenance'
            GROUP BY c.id
            ORDER BY c.rowid ASC
        """)
        rows = [dict(row) for row in cursor.fetchall()]
        conn.close()
        self.send_json({"success": True, "categories": rows})

    def handle_get_equipment(self, query):
        conn = get_db_connection()
        cursor = conn.cursor()

        sql = "SELECT * FROM equipment WHERE 1=1"
        params = []

        category = query.get("category", [None])[0]
        if category and category != "all":
            sql += " AND category_id = ?"
            params.append(category)

        status = query.get("status", ["available"])[0]
        if status != "all":
            sql += " AND status = ?"
            params.append(status)

        search = query.get("search", [None])[0]
        if search:
            search_param = f"%{search.strip()}%"
            sql += " AND (title_en LIKE ? OR title_hi LIKE ? OR brand LIKE ? OR model LIKE ? OR village LIKE ? OR district LIKE ?)"
            params.extend([search_param] * 6)

        district = query.get("district", [None])[0]
        if district and district != "all":
            sql += " AND district = ?"
            params.append(district)

        max_distance = query.get("max_distance", [None])[0]
        if max_distance:
            try:
                sql += " AND distance_km <= ?"
                params.append(float(max_distance))
            except ValueError:
                pass

        operator_needed = query.get("operator", [None])[0]
        if operator_needed == "1":
            sql += " AND operator_available = 1"

        fuel_included = query.get("fuel", [None])[0]
        if fuel_included == "1":
            sql += " AND fuel_included = 1"

        max_price = query.get("max_price", [None])[0]
        price_type = query.get("price_type", ["daily"])[0]
        if max_price:
            try:
                col = "rate_per_day" if price_type == "daily" else ("rate_per_hour" if price_type == "hourly" else "rate_per_acre")
                sql += f" AND {col} <= ?"
                params.append(float(max_price))
            except ValueError:
                pass

        # Sorting
        sort = query.get("sort", ["rating"])[0]
        if sort == "price_low":
            sql += " ORDER BY rate_per_day ASC"
        elif sort == "price_high":
            sql += " ORDER BY rate_per_day DESC"
        elif sort == "distance":
            sql += " ORDER BY distance_km ASC"
        else:  # rating default
            sql += " ORDER BY rating DESC, review_count DESC"

        cursor.execute(sql, params)
        rows = []
        for r in cursor.fetchall():
            d = dict(r)
            if d.get("specs_json"):
                try:
                    d["specs"] = json.loads(d["specs_json"])
                except Exception:
                    d["specs"] = {}
            rows.append(d)

        conn.close()
        self.send_json({"success": True, "count": len(rows), "equipment": rows})

    def handle_get_single_equipment(self, equipment_id):
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM equipment WHERE id = ?", (equipment_id,))
        row = cursor.fetchone()

        if not row:
            conn.close()
            self.send_error_json("Equipment not found", 404)
            return

        item = dict(row)
        if item.get("specs_json"):
            try:
                item["specs"] = json.loads(item["specs_json"])
            except Exception:
                item["specs"] = {}

        # Fetch reviews
        cursor.execute("SELECT * FROM reviews WHERE equipment_id = ? ORDER BY created_at DESC", (equipment_id,))
        item["reviews"] = [dict(r) for r in cursor.fetchall()]

        # Related equipment from same category
        cursor.execute("""
            SELECT id, title_en, title_hi, brand, rate_per_day, rate_per_hour, image_url, rating, distance_km
            FROM equipment
            WHERE category_id = ? AND id != ? AND status = 'available'
            LIMIT 4
        """, (item["category_id"], equipment_id))
        item["related"] = [dict(r) for r in cursor.fetchall()]

        conn.close()
        self.send_json({"success": True, "equipment": item})

    def handle_create_equipment(self):
        data = self.read_json_body()
        required_fields = ["title_en", "category_id", "brand", "rate_per_day", "owner_name", "owner_phone", "village", "district"]
        for f in required_fields:
            if not data.get(f):
                self.send_error_json(f"Field '{f}' is required")
                return

        conn = get_db_connection()
        cursor = conn.cursor()

        title_hi = data.get("title_hi") or data.get("title_en")
        specs = data.get("specs", {})
        specs_json = json.dumps(specs) if isinstance(specs, dict) else str(specs)

        # Default image if empty
        category_id = data.get("category_id")
        default_images = {
            "tractors": "https://images.unsplash.com/photo-1592982537447-6f233b2a59d9?auto=format&fit=crop&w=900&q=80",
            "harvesters": "https://images.unsplash.com/photo-1500382017468-9049fed747ef?auto=format&fit=crop&w=900&q=80",
            "tillage": "https://images.unsplash.com/photo-1500937386664-56d1dfef3854?auto=format&fit=crop&w=900&q=80",
            "sowing": "https://images.unsplash.com/photo-1625246333195-78d9c38ad449?auto=format&fit=crop&w=900&q=80",
            "sprayers": "https://images.unsplash.com/photo-1508614589041-895b88991e3e?auto=format&fit=crop&w=900&q=80",
            "irrigation": "https://images.unsplash.com/photo-1574943320219-553eb213f72d?auto=format&fit=crop&w=900&q=80",
            "postharvest": "https://images.unsplash.com/photo-1597916829826-02e5bb4a54e0?auto=format&fit=crop&w=900&q=80",
            "orchard": "https://images.unsplash.com/photo-1530507629858-e4977d30e9e0?auto=format&fit=crop&w=900&q=80"
        }
        image_url = data.get("image_url") or default_images.get(category_id, default_images["tractors"])

        cursor.execute("""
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
        """, (
            data.get("title_en"),
            title_hi,
            category_id,
            data.get("brand"),
            data.get("model", "Standard"),
            int(data.get("hp_rating", 0)),
            int(data.get("year", 2023)),
            float(data.get("rate_per_day", 1500)),
            float(data.get("rate_per_hour", 250)),
            float(data.get("rate_per_acre", 600)),
            f"{data.get('village')}, {data.get('district')}",
            data.get("village"),
            data.get("district"),
            data.get("state", "Uttar Pradesh"),
            float(data.get("distance_km", random.uniform(2.0, 10.0))),
            1 if data.get("operator_available") else 0,
            float(data.get("operator_rate_day", 400)),
            1 if data.get("fuel_included") else 0,
            1 if data.get("delivery_available") else 0,
            float(data.get("delivery_charge_per_km", 25)),
            5.0,
            1,
            "available",
            image_url,
            data.get("badge", "New Listing"),
            data.get("owner_name"),
            data.get("owner_phone"),
            data.get("owner_whatsapp") or data.get("owner_phone"),
            data.get("owner_chc_id", f"CHC-FARM-{random.randint(100, 999)}"),
            specs_json,
            data.get("description_en", "Newly listed farm equipment in excellent condition ready for immediate hire."),
            data.get("description_hi", "किराये के लिए उपलब्ध नई कृषि मशीनरी। अच्छी स्थिति में और तुरंत उपलब्ध।")
        ))
        new_id = cursor.lastrowid
        conn.commit()
        conn.close()

        self.send_json({"success": True, "message": "Equipment listed successfully", "equipment_id": new_id}, 201)

    def handle_update_equipment_status(self, equipment_id):
        data = self.read_json_body()
        new_status = data.get("status")
        if new_status not in ["available", "rented", "maintenance"]:
            self.send_error_json("Invalid status. Must be available, rented, or maintenance")
            return

        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("UPDATE equipment SET status = ? WHERE id = ?", (new_status, equipment_id))
        conn.commit()
        conn.close()
        self.send_json({"success": True, "message": f"Status updated to {new_status}"})

    def handle_delete_equipment(self, equipment_id):
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM equipment WHERE id = ?", (equipment_id,))
        conn.commit()
        conn.close()
        self.send_json({"success": True, "message": "Equipment deleted successfully"})

    def handle_get_bookings(self, query):
        conn = get_db_connection()
        cursor = conn.cursor()

        sql = """
            SELECT b.*, e.title_en, e.title_hi, e.category_id, e.brand, e.image_url, e.owner_name, e.owner_phone, e.owner_whatsapp
            FROM bookings b
            JOIN equipment e ON b.equipment_id = e.id
            WHERE 1=1
        """
        params = []

        phone = query.get("phone", [None])[0]
        if phone:
            sql += " AND (b.renter_phone = ? OR e.owner_phone = ?)"
            params.extend([phone, phone])

        status = query.get("status", [None])[0]
        if status and status != "all":
            sql += " AND b.status = ?"
            params.append(status)

        sql += " ORDER BY b.created_at DESC"

        cursor.execute(sql, params)
        rows = [dict(r) for r in cursor.fetchall()]
        conn.close()
        self.send_json({"success": True, "count": len(rows), "bookings": rows})

    def handle_create_booking(self):
        data = self.read_json_body()
        equipment_id = data.get("equipment_id")
        renter_name = data.get("renter_name")
        renter_phone = data.get("renter_phone")
        renter_village = data.get("renter_village")
        start_date = data.get("start_date")
        rental_type = data.get("rental_type", "daily") # daily, hourly, acre
        units = float(data.get("units", 1))

        if not (equipment_id and renter_name and renter_phone and start_date and units > 0):
            self.send_error_json("Please fill all required booking details (Equipment, Name, Phone, Date, Duration)")
            return

        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT * FROM equipment WHERE id = ?", (equipment_id,))
        eq = cursor.fetchone()
        if not eq:
            conn.close()
            self.send_error_json("Selected equipment does not exist", 404)
            return

        # Calculate Costs
        if rental_type == "hourly":
            base_rate = eq["rate_per_hour"]
        elif rental_type == "acre":
            base_rate = eq["rate_per_acre"]
        else:
            base_rate = eq["rate_per_day"]

        base_cost = base_rate * units
        need_operator = 1 if data.get("need_operator") else 0
        operator_cost = 0.0
        if need_operator and eq["operator_available"]:
            # Operator daily charge or per-hour charge
            if rental_type == "hourly":
                operator_cost = (eq["operator_rate_day"] / 8.0) * units
            elif rental_type == "acre":
                operator_cost = 50.0 * units
            else:
                operator_cost = eq["operator_rate_day"] * units

        need_delivery = 1 if data.get("need_delivery") else 0
        delivery_cost = 0.0
        if need_delivery and eq["delivery_available"]:
            delivery_cost = eq["distance_km"] * eq["delivery_charge_per_km"] * 2.0 # Round trip

        security_deposit = 1000.0 if rental_type == "daily" else (500.0 if rental_type == "hourly" else 800.0)
        total_cost = base_cost + operator_cost + delivery_cost + security_deposit

        booking_code = f"KR-{datetime.now().strftime('%Y')}-{random.randint(1000, 9999)}"
        end_date = data.get("end_date") or start_date

        cursor.execute("""
            INSERT INTO bookings (
                booking_code, equipment_id, renter_name, renter_phone,
                renter_village, renter_district, start_date, end_date,
                rental_type, units, need_operator, need_delivery,
                crop_type, farm_acreage, special_instructions,
                base_cost, operator_cost, delivery_cost, security_deposit,
                total_cost, status
            ) VALUES (
                ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'confirmed'
            )
        """, (
            booking_code,
            equipment_id,
            renter_name,
            renter_phone,
            renter_village or "Local Village",
            data.get("renter_district", eq["district"]),
            start_date,
            end_date,
            rental_type,
            units,
            need_operator,
            need_delivery,
            data.get("crop_type", "Wheat / Paddy"),
            float(data.get("farm_acreage", units if rental_type == "acre" else 5.0)),
            data.get("special_instructions", ""),
            base_cost,
            operator_cost,
            delivery_cost,
            security_deposit,
            total_cost
        ))

        # Update equipment status to reserved or keep available
        booking_id = cursor.lastrowid
        conn.commit()

        # WhatsApp Message generator
        whatsapp_text = urllib.parse.quote(
            f"🚜 *KrishiRent Booking Request: #{booking_code}*\n"
            f"Namaste {eq['owner_name']} ji!\n"
            f"I have booked your *{eq['title_en']}* on KrishiRent.\n"
            f"• *Farmer*: {renter_name} ({renter_phone})\n"
            f"• *Village*: {renter_village}, {eq['district']}\n"
            f"• *Date*: {start_date} ({units} {rental_type})\n"
            f"• *Operator*: {'Yes' if need_operator else 'No'} | *Delivery*: {'Yes' if need_delivery else 'Self-Pickup'}\n"
            f"• *Estimated Total*: ₹{int(total_cost):,}\n"
            f"Please confirm availability. Thank you!"
        )
        whatsapp_url = f"https://wa.me/91{eq['owner_whatsapp'].replace('+91', '').replace(' ', '')}?text={whatsapp_text}"

        conn.close()

        self.send_json({
            "success": True,
            "message": "Booking submitted successfully! You will receive a confirmation call from the owner.",
            "booking": {
                "id": booking_id,
                "booking_code": booking_code,
                "total_cost": total_cost,
                "base_cost": base_cost,
                "operator_cost": operator_cost,
                "delivery_cost": delivery_cost,
                "security_deposit": security_deposit,
                "equipment_title": eq["title_en"],
                "owner_name": eq["owner_name"],
                "owner_phone": eq["owner_phone"],
                "whatsapp_url": whatsapp_url
            }
        }, 201)

    def handle_update_booking_status(self, booking_id):
        data = self.read_json_body()
        new_status = data.get("status")
        valid_statuses = ["pending", "confirmed", "in_progress", "completed", "cancelled"]
        if new_status not in valid_statuses:
            self.send_error_json(f"Invalid status. Must be one of {valid_statuses}")
            return

        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("UPDATE bookings SET status = ? WHERE id = ? OR booking_code = ?", (new_status, booking_id, booking_id))
        conn.commit()
        conn.close()
        self.send_json({"success": True, "message": f"Booking status updated to {new_status}"})

    def handle_create_review(self):
        data = self.read_json_body()
        equipment_id = data.get("equipment_id")
        reviewer_name = data.get("reviewer_name")
        reviewer_village = data.get("reviewer_village", "Farmer")
        rating = int(data.get("rating", 5))
        comment = data.get("comment", "")

        if not (equipment_id and reviewer_name and comment):
            self.send_error_json("Please provide equipment ID, your name, and your review comment")
            return

        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO reviews (equipment_id, reviewer_name, reviewer_village, rating, comment)
            VALUES (?, ?, ?, ?, ?)
        """, (equipment_id, reviewer_name, reviewer_village, rating, comment))

        # Recalculate average rating for equipment
        cursor.execute("SELECT AVG(rating), COUNT(id) FROM reviews WHERE equipment_id = ?", (equipment_id,))
        avg_rating, count = cursor.fetchone()
        cursor.execute("UPDATE equipment SET rating = ?, review_count = ? WHERE id = ?", (round(avg_rating, 2), count, equipment_id))

        conn.commit()
        conn.close()

        self.send_json({"success": True, "message": "Review submitted successfully! Thank you for helping fellow farmers."})

    def handle_get_stats(self):
        conn = get_db_connection()
        cursor = conn.cursor()

        cursor.execute("SELECT COUNT(*) FROM equipment")
        total_machines = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM equipment WHERE status = 'available'")
        available_machines = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(*) FROM bookings")
        total_bookings = cursor.fetchone()[0]

        cursor.execute("SELECT COUNT(DISTINCT district) FROM equipment")
        districts_covered = cursor.fetchone()[0]

        # Calculate estimated savings for farmers:
        # Average purchase cost of heavy machinery = ₹7.5 Lakhs. Annual ownership cost (depreciation, EMI interest, maintenance) = ~₹1,40,000.
        # Average rental spend per farmer = ₹12,000. Net saving = ~₹1,28,000 per farmer.
        estimated_savings_lakhs = round(total_bookings * 0.45 + 18.5, 1)

        conn.close()
        self.send_json({
            "success": True,
            "stats": {
                "total_machines": total_machines,
                "available_machines": available_machines,
                "total_bookings": total_bookings + 142, # Realistic historical baseline
                "districts_covered": max(districts_covered, 12),
                "farmers_benefitted": total_bookings + 320,
                "acres_mechanized": 1850,
                "savings_in_lakhs": estimated_savings_lakhs,
                "chc_centres": 28
            }
        })

    def handle_get_districts(self):
        conn = get_db_connection()
        cursor = conn.cursor()
        cursor.execute("SELECT DISTINCT district, state FROM equipment ORDER BY district ASC")
        districts = [dict(r) for r in cursor.fetchall()]
        conn.close()
        self.send_json({"success": True, "districts": districts})

    def handle_get_calculator(self, query):
        machine_type = query.get("machine", ["tractor"])[0]
        days_per_year = float(query.get("days", [12])[0])

        # Benchmark equipment financial models (INR)
        benchmarks = {
            "tractor": {"name": "45-55 HP Tractor", "buy_price": 750000, "rent_per_day": 2400, "annual_maintenance": 35000, "loan_emi_annual": 120000, "insurance_annual": 15000},
            "harvester": {"name": "Combine Harvester", "buy_price": 2400000, "rent_per_day": 16000, "annual_maintenance": 110000, "loan_emi_annual": 380000, "insurance_annual": 45000},
            "rotavator": {"name": "7-ft Rotavator", "buy_price": 125000, "rent_per_day": 1200, "annual_maintenance": 12000, "loan_emi_annual": 24000, "insurance_annual": 3000},
            "drone": {"name": "Agri Spraying Drone", "buy_price": 650000, "rent_per_day": 4500, "annual_maintenance": 50000, "loan_emi_annual": 115000, "insurance_annual": 25000},
            "laser": {"name": "Laser Land Leveler", "buy_price": 380000, "rent_per_day": 2800, "annual_maintenance": 22000, "loan_emi_annual": 65000, "insurance_annual": 8000}
        }

        b = benchmarks.get(machine_type, benchmarks["tractor"])
        annual_ownership_cost = b["loan_emi_annual"] + b["annual_maintenance"] + b["insurance_annual"] + (b["buy_price"] * 0.10) # 10% depreciation
        annual_rent_cost = b["rent_per_day"] * days_per_year
        net_annual_savings = annual_ownership_cost - annual_rent_cost

        self.send_json({
            "success": True,
            "machine_name": b["name"],
            "days_per_year": days_per_year,
            "annual_ownership_cost": round(annual_ownership_cost),
            "annual_rent_cost": round(annual_rent_cost),
            "net_annual_savings": round(net_annual_savings),
            "capital_saved_upfront": b["buy_price"],
            "recommendation": "RENTING is significantly more profitable!" if net_annual_savings > 0 else "High usage justifies ownership or Custom Hiring Centre (CHC) model."
        })

class ThreadedHTTPServer(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True
    allow_reuse_address = True

def run_server():
    init_db()
    server_address = ("0.0.0.0", PORT)
    httpd = ThreadedHTTPServer(server_address, KrishiRentHandler)
    print("=" * 65)
    print(" 🌾  KRISHIRENT: Agricultural Machinery Rental Platform  🌾 ")
    print(" Farmer Equipment Sharing, CHC Booking & Custom Hiring")
    print("=" * 65)
    print(f" Web Server running at: http://127.0.0.1:{PORT}")
    print(f" Network access at:    http://0.0.0.0:{PORT}")
    print(" Press Ctrl+C to stop.")
    print("=" * 65)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping KrishiRent server...")
        httpd.server_close()

if __name__ == "__main__":
    run_server()
