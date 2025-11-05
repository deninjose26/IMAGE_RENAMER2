from flask import Flask, request, jsonify, render_template, redirect, url_for, session
from .db import get_conn
from .config import Config


app = Flask(__name__)
app.secret_key = 'rr-secret-key'  # change if needed

# Hardcoded credentials
HARDCODED_USERNAME = 'admin'
HARDCODED_PASSWORD = 'admin123'


def login_required(view_func):
    from functools import wraps
    @wraps(view_func)
    def wrapper(*args, **kwargs):
        if not session.get('logged_in'):
            return redirect(url_for('login'))
        return view_func(*args, **kwargs)
    return wrapper


# ---------- UI ROUTES ----------
@app.get('/')
def home():
    return redirect(url_for('dashboard'))


@app.get('/login')
def login():
    if session.get('logged_in'):
        return redirect(url_for('dashboard'))
    return render_template('login.html', error=None)


@app.post('/login')
def do_login():
    username = request.form.get('username', '')
    password = request.form.get('password', '')
    if username == HARDCODED_USERNAME and password == HARDCODED_PASSWORD:
        session['logged_in'] = True
        session['username'] = username
        return redirect(url_for('dashboard'))
    return render_template('login.html', error='Invalid credentials')


@app.get('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))


@app.get('/dashboard')
@login_required
def dashboard():
    # Pagination + simple search
    try:
        page = int(request.args.get('page', '1'))
        if page < 1:
            page = 1
    except ValueError:
        page = 1
    per_page = 25
    offset = (page - 1) * per_page
    q = request.args.get('q', '').strip()

    rows = []
    has_more = False
    stats = {"total": 0, "today": 0, "week": 0}
    with get_conn() as conn:
        cur = conn.cursor(dictionary=True)
        base_sql = (
            "SELECT rl.id, rl.original_filename, rl.new_filename, rl.dest_path, rl.processed_at, "
            "s.code AS source_code, l.code AS location_code, ro.code AS owner_code, rt.code AS type_code, bp.code AS book_part "
            "FROM renaming_log rl "
            "JOIN sources s ON s.id = rl.source_id "
            "JOIN locations l ON l.id = rl.location_id "
            "JOIN record_owners ro ON ro.id = rl.owner_id "
            "JOIN record_types rt ON rt.id = rl.type_id "
            "JOIN book_parts bp ON bp.id = rl.book_part_id "
        )
        where_sql = ""
        params = []
        if q:
            where_sql = "WHERE rl.original_filename LIKE %s OR rl.new_filename LIKE %s"
            like = f"%{q}%"
            params.extend([like, like])
        order_limit = " ORDER BY rl.processed_at DESC LIMIT %s OFFSET %s"
        params.extend([per_page + 1, offset])
        cur.execute(base_sql + where_sql + order_limit, params)
        fetched = cur.fetchall()
        if len(fetched) > per_page:
            has_more = True
            rows = fetched[:per_page]
        else:
            rows = fetched
        # Provide sample data if DB has no rows so UI is populated
        if not rows:
            rows = [
                {
                    "id": 1,
                    "original_filename": "IMG_0001.jpg",
                    "new_filename": "SRC_LOC_OWNER_REC_001_BP_00001.jpg",
                    "dest_path": "D:/Output/Batch1",
                    "source_code": "SRC",
                    "location_code": "LOC",
                    "owner_code": "OWN",
                    "type_code": "REC",
                    "book_part": "BP",
                    "processed_at": "2025-10-30 10:00:00"
                },
                {
                    "id": 2,
                    "original_filename": "IMG_0002.jpg",
                    "new_filename": "SRC_LOC_OWNER_REC_001_BP_00002.jpg",
                    "dest_path": "D:/Output/Batch1",
                    "source_code": "SRC",
                    "location_code": "LOC",
                    "owner_code": "OWN",
                    "type_code": "REC",
                    "book_part": "BP",
                    "processed_at": "2025-10-30 10:01:00"
                }
            ]
        # Stats
        cur2 = conn.cursor()
        cur2.execute("SELECT COUNT(*) FROM renaming_log")
        stats["total"] = cur2.fetchone()[0]
        cur2.execute("SELECT COUNT(*) FROM renaming_log WHERE DATE(processed_at) = CURRENT_DATE()")
        stats["today"] = cur2.fetchone()[0]
        cur2.execute("SELECT COUNT(*) FROM renaming_log WHERE processed_at >= NOW() - INTERVAL 7 DAY")
        stats["week"] = cur2.fetchone()[0]

    return render_template('dashboard.html', rows=rows, page=page, has_more=has_more, q=q, stats=stats)


@app.get('/dashboard/export')
@login_required
def dashboard_export():
    import csv
    from io import StringIO
    q = request.args.get('q', '').strip()
    with get_conn() as conn:
        cur = conn.cursor()
        base_sql = (
            "SELECT rl.id, rl.original_filename, rl.new_filename, rl.dest_path, rl.processed_at, "
            "s.code AS source_code, l.code AS location_code, ro.code AS owner_code, rt.code AS type_code, bp.code AS book_part "
            "FROM renaming_log rl "
            "JOIN sources s ON s.id = rl.source_id "
            "JOIN locations l ON l.id = rl.location_id "
            "JOIN record_owners ro ON ro.id = rl.owner_id "
            "JOIN record_types rt ON rt.id = rl.type_id "
            "JOIN book_parts bp ON bp.id = rl.book_part_id "
        )
        where_sql = ""
        params = []
        if q:
            where_sql = "WHERE rl.original_filename LIKE %s OR rl.new_filename LIKE %s"
            like = f"%{q}%"
            params.extend([like, like])
        cur.execute(base_sql + where_sql + " ORDER BY rl.processed_at DESC LIMIT 5000", params)
        rows = cur.fetchall()
    # Build CSV
    output = StringIO()
    writer = csv.writer(output)
    writer.writerow(["ID","Original","New Name","Dest Path","Source","Location","Owner","Type","Book Part","Processed At"])
    for r in rows:
        writer.writerow(r)
    from flask import Response
    return Response(output.getvalue(), mimetype='text/csv', headers={'Content-Disposition': 'attachment; filename=renaming_log.csv'})


@app.get('/db-arrangements')
@login_required
def db_arrangements():
    return render_template('db_arrangements.html')


@app.get('/view-images')
@login_required
def view_images():
    return render_template('view_images.html')


def insert_row(table, data, fields, conn=None):
    placeholders = ", ".join(["%s"] * len(fields))
    columns = ", ".join(fields)
    sql = f"INSERT INTO {table} ({columns}) VALUES ({placeholders})"
    values = [data.get(f) for f in fields]
    
    # If connection is provided, use it; otherwise create a new one
    if conn is None:
        with get_conn() as new_conn:
            cur = new_conn.cursor()
            cur.execute(sql, values)
            new_conn.commit()
            return cur.lastrowid
    else:
        cur = conn.cursor()
        cur.execute(sql, values)
        # Don't commit here - let the caller handle the transaction
        return cur.lastrowid


# ========== GET ENDPOINTS ==========
@app.get('/api/sources')
def get_sources():
    with get_conn() as conn:
        cur = conn.cursor(dictionary=True)
        cur.execute("SELECT id, code, name FROM sources ORDER BY code")
        return jsonify(cur.fetchall())

@app.get('/api/locations')
def get_locations():
    with get_conn() as conn:
        cur = conn.cursor(dictionary=True)
        cur.execute("SELECT id, code, name FROM locations ORDER BY code")
        return jsonify(cur.fetchall())

@app.get('/api/record-owners')
def get_owners():
    with get_conn() as conn:
        cur = conn.cursor(dictionary=True)
        cur.execute("SELECT id, code, name FROM record_owners ORDER BY code")
        return jsonify(cur.fetchall())

@app.get('/api/record-types')
def get_record_types():
    with get_conn() as conn:
        cur = conn.cursor(dictionary=True)
        cur.execute("SELECT id, code, name FROM record_types ORDER BY code")
        return jsonify(cur.fetchall())

@app.get('/api/book-parts')
def get_book_parts():
    with get_conn() as conn:
        cur = conn.cursor(dictionary=True)
        cur.execute("SELECT id, code, name FROM book_parts ORDER BY code")
        return jsonify(cur.fetchall())

@app.get('/api/record-codes')
def get_record_codes():
    source_code = request.args.get('source_code')
    location_code = request.args.get('location_code')
    owner_code = request.args.get('owner_code')
    
    with get_conn() as conn:
        cur = conn.cursor(dictionary=True)
        
        # First, get the owner_id if owner_code is provided
        owner_id = None
        if owner_code:
            cur.execute("SELECT id FROM record_owners WHERE code = %s", (owner_code,))
            owner = cur.fetchone()
            if owner:
                owner_id = owner['id']
            else:
                return jsonify([])  # No owner found with this code
        
        # Base query with joins to all related tables
        query = """
            SELECT DISTINCT rc.id, rc.owner_id, rc.type_id, 
                   rc.record_name, rc.code,
                   ro.code AS owner_code, ro.name AS owner_name,
                   rt.code AS type_code, rt.name AS type_name,
                   s.code AS source_code, l.code AS location_code
            FROM record_codes rc
            JOIN record_owners ro ON ro.id = rc.owner_id
            JOIN record_types rt ON rt.id = rc.type_id
            LEFT JOIN renaming_log rl ON rl.owner_id = ro.id 
                                     AND rl.type_id = rt.id 
                                     AND rl.record_name = rc.record_name
            LEFT JOIN sources s ON s.id = rl.source_id
            LEFT JOIN locations l ON l.id = rl.location_id
            WHERE 1=1
        """
        
        params = []
        
        # Add filters based on provided parameters
        if source_code:
            query += " AND s.code = %s"
            params.append(source_code)
            
        if location_code:
            query += " AND l.code = %s"
            params.append(location_code)
            
        if owner_id is not None:
            query += " AND rc.owner_id = %s"
            params.append(owner_id)
        
        # If no filters are provided, return all records
        if not (source_code or location_code or owner_id is not None):
            query += " AND 1=1"
            
        query += " ORDER BY rc.record_name"
        
        cur.execute(query, params)
        results = cur.fetchall()
        
        # If no results with the exact filters, try a more relaxed search (just by owner)
        if not results and owner_id is not None:
            query = """
                SELECT DISTINCT rc.id, rc.owner_id, rc.type_id, 
                       rc.record_name, rc.code,
                       ro.code AS owner_code, ro.name AS owner_name,
                       rt.code AS type_code, rt.name AS type_name
                FROM record_codes rc
                JOIN record_owners ro ON ro.id = rc.owner_id
                JOIN record_types rt ON rt.id = rc.type_id
                WHERE rc.owner_id = %s
                ORDER BY rc.record_name
            """
            cur.execute(query, (owner_id,))
            results = cur.fetchall()
            
        return jsonify(results)

# ========== CHECK ENDPOINTS (for duplicate validation) ==========
@app.get('/api/check-code')
def check_code():
    entity_type = request.args.get('type')
    code = request.args.get('code')
    exclude_id = request.args.get('exclude_id', type=int)
    
    if not entity_type or not code:
        return jsonify({"exists": False}), 200
    
    # Map entity types to table names
    table_map = {
        'sources': 'sources',
        'locations': 'locations',
        'record-owners': 'record_owners',
        'record-types': 'record_types',
        'book-parts': 'book_parts'
    }
    
    table_name = table_map.get(entity_type)
    if not table_name:
        return jsonify({"exists": False}), 200
    
    # Format code based on entity type to ensure proper comparison
    formatted_code = code
    codes_to_check = []  # List of code variations to check
    
    if entity_type in ['locations', 'record-types']:
        # For 3-digit codes, check all variations
        if code.isdigit():
            # Remove leading zeros and get numeric value
            numeric_value = int(code) if code else 0
            # Check all possible 3-digit formats
            codes_to_check = [
                code,  # Original input
                code.zfill(3),  # Padded to 3 digits
                str(numeric_value).zfill(3),  # Numeric value padded
                f"{numeric_value:03d}"  # Alternative padding
            ]
            formatted_code = code.zfill(3)
        else:
            codes_to_check = [code]
    elif entity_type == 'record-owners':
        # For 4-digit codes, check all variations
        if code.isdigit():
            # Remove leading zeros and get numeric value
            numeric_value = int(code) if code else 0
            # Check all possible 4-digit formats
            codes_to_check = [
                code,  # Original input
                code.zfill(4),  # Padded to 4 digits
                str(numeric_value).zfill(4),  # Numeric value padded
                f"{numeric_value:04d}"  # Alternative padding
            ]
            formatted_code = code.zfill(4)
        else:
            codes_to_check = [code]
    else:
        codes_to_check = [code]
    
    with get_conn() as conn:
        cur = conn.cursor()
        # Remove duplicates from codes_to_check
        codes_to_check = list(set(codes_to_check))
        
        if not codes_to_check:
            return jsonify({"exists": False}), 200
        
        # Build query with all code variations
        placeholders = ','.join(['%s'] * len(codes_to_check))
        query = f"SELECT id FROM {table_name} WHERE code IN ({placeholders})"
        params = tuple(codes_to_check)
        
        if exclude_id:
            query += " AND id != %s"
            params = tuple(codes_to_check) + (exclude_id,)
        
        cur.execute(query, params)
        exists = cur.fetchone() is not None
        return jsonify({"exists": exists}), 200

@app.get('/api/check-name')
def check_name():
    entity_type = request.args.get('type')
    name = request.args.get('name')
    exclude_id = request.args.get('exclude_id', type=int)
    
    if not entity_type or not name:
        return jsonify({"exists": False}), 200
    
    # Map entity types to table names
    table_map = {
        'sources': 'sources',
        'locations': 'locations',
        'record-owners': 'record_owners',
        'record-types': 'record_types',
        'book-parts': 'book_parts'
    }
    
    table_name = table_map.get(entity_type)
    if not table_name:
        return jsonify({"exists": False}), 200
    
    with get_conn() as conn:
        cur = conn.cursor()
        if exclude_id:
            cur.execute(f"SELECT id FROM {table_name} WHERE name = %s AND id != %s", (name, exclude_id))
        else:
            cur.execute(f"SELECT id FROM {table_name} WHERE name = %s", (name,))
        exists = cur.fetchone() is not None
        return jsonify({"exists": exists}), 200

# ========== POST ENDPOINTS (Add) ==========
@app.post('/api/sources')
def add_source():
    data = request.get_json(force=True)
    # Check for duplicate code
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT id FROM sources WHERE code = %s", (data.get('code'),))
        if cur.fetchone():
            return jsonify({"error": "Duplicate code: Code already exists"}), 400
    row_id = insert_row('sources', data, ['code', 'name'])
    return jsonify({"id": row_id}), 201

@app.post('/api/locations')
def add_location():
    data = request.get_json(force=True)
    code = data.get('code', '').strip()
    # Validate 3-digit format
    if not code.isdigit() or len(code) != 3:
        return jsonify({"error": "Invalid code format: Code must be exactly 3 digits (e.g., 001)"}), 400
    # Ensure code is formatted with leading zeros
    formatted_code = code.zfill(3)
    # Reject 000
    if formatted_code == '000':
        return jsonify({"error": "Invalid code: Code must start from 001, not 000"}), 400
    # Check for duplicate code
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT id FROM locations WHERE code = %s", (formatted_code,))
        if cur.fetchone():
            return jsonify({"error": "Duplicate code: Code already exists"}), 400
    data['code'] = formatted_code
    row_id = insert_row('locations', data, ['code', 'name'])
    return jsonify({"id": row_id}), 201

@app.post('/api/record-owners')
def add_owner():
    data = request.get_json(force=True)
    code = data.get('code', '').strip()
    # Validate 4-digit format
    if not code.isdigit() or len(code) != 4:
        return jsonify({"error": "Invalid code format: Code must be exactly 4 digits (e.g., 0001)"}), 400
    # Ensure code is formatted with leading zeros
    formatted_code = code.zfill(4)
    # Reject 0000
    if formatted_code == '0000':
        return jsonify({"error": "Invalid code: Code must start from 0001, not 0000"}), 400
    # Check for duplicate code
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT id FROM record_owners WHERE code = %s", (formatted_code,))
        if cur.fetchone():
            return jsonify({"error": "Duplicate code: Code already exists"}), 400
    data['code'] = formatted_code
    row_id = insert_row('record_owners', data, ['code', 'name'])
    return jsonify({"id": row_id}), 201

@app.post('/api/record-types')
def add_record_type():
    data = request.get_json(force=True)
    code = data.get('code', '').strip()
    # Validate 3-digit format
    if not code.isdigit() or len(code) != 3:
        return jsonify({"error": "Invalid code format: Code must be exactly 3 digits (e.g., 001)"}), 400
    # Ensure code is formatted with leading zeros
    formatted_code = code.zfill(3)
    # Reject 000
    if formatted_code == '000':
        return jsonify({"error": "Invalid code: Code must start from 001, not 000"}), 400
    # Check for duplicate code
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT id FROM record_types WHERE code = %s", (formatted_code,))
        if cur.fetchone():
            return jsonify({"error": "Duplicate code: Code already exists"}), 400
    data['code'] = formatted_code
    row_id = insert_row('record_types', data, ['code', 'name'])
    return jsonify({"id": row_id}), 201

@app.post('/api/book-parts')
def add_book_part():
    data = request.get_json(force=True)
    # Check for duplicate code
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT id FROM book_parts WHERE code = %s", (data.get('code'),))
        if cur.fetchone():
            return jsonify({"error": "Duplicate code: Code already exists"}), 400
    row_id = insert_row('book_parts', data, ['code', 'name'])
    return jsonify({"id": row_id}), 201

@app.post('/api/record-codes')
def add_record_code():
    data = request.get_json(force=True)
    
    # Check for required fields
    required_fields = ['owner_id', 'type_id', 'record_name', 'code']
    if not all(field in data for field in required_fields):
        return jsonify({"error": "Missing required fields. Required: owner_id, type_id, record_name, code"}), 400
    
    with get_conn() as conn:
        cur = conn.cursor(dictionary=True)
        
        try:
            # First check for duplicate code
            cur.execute("""
                SELECT id, code, record_name FROM record_codes 
                WHERE owner_id = %s AND type_id = %s AND code = %s
            """, (data['owner_id'], data['type_id'], data['code']))
            
            existing = cur.fetchone()
            if existing:
                return jsonify({
                    "error": "duplicate_entry",
                    "field": "code",
                    "value": data['code'],
                    "message": f"The code '{data['code']}' is already in use. Please enter a different code."
                }), 409
                
            # Then check for duplicate name
            cur.execute("""
                SELECT id, code, record_name FROM record_codes 
                WHERE owner_id = %s AND type_id = %s AND record_name = %s
            """, (data['owner_id'], data['type_id'], data['record_name']))
            
            existing = cur.fetchone()
            if existing:
                return jsonify({
                    "error": "duplicate_entry",
                    "field": "name",
                    "value": data['record_name'],
                    "message": f"The name '{data['record_name']}' is already in use. Please enter a different name."
                }), 409
            
            # If no duplicates, insert the new record
            cur.execute("""
                INSERT INTO record_codes (owner_id, type_id, record_name, code)
                VALUES (%s, %s, %s, %s)
            """, (data['owner_id'], data['type_id'], data['record_name'], data['code']))
            
            conn.commit()
            return jsonify({"id": cur.lastrowid}), 201
            
        except Exception as e:
            conn.rollback()
            error_msg = str(e)
            
            # Log the error for debugging
            app.logger.error(f"Error in add_record_code: {error_msg}")
            
            # Handle specific error cases - duplicate key constraint violation
            if "Duplicate entry" in error_msg:
                # Parse which field from the error message
                if "uq_rc_owner_type_code" in error_msg or "code" in error_msg.lower():
                    return jsonify({
                        "error": "duplicate_entry",
                        "field": "code",
                        "value": data['code'],
                        "message": f"The code '{data['code']}' is already in use. Please enter a different code."
                    }), 409
                else:
                    return jsonify({
                        "error": "duplicate_entry",
                        "field": "name",
                        "value": data['record_name'],
                        "message": f"The name '{data['record_name']}' is already in use. Please enter a different name."
                    }), 409
            
            # Default error response
            return jsonify({
                "error": "database_error",
                "message": "An error occurred while saving the record. Please try again.",
                "details": error_msg
            }), 500

# ========== PUT ENDPOINTS (Update) ==========
@app.put('/api/sources/<int:item_id>')
def update_source(item_id):
    data = request.get_json(force=True)
    code = data.get('code')
    # Check for duplicate code (excluding current item)
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT id FROM sources WHERE code = %s AND id != %s", (code, item_id))
        if cur.fetchone():
            return jsonify({"error": "Duplicate code: Code already exists"}), 400
        cur.execute("UPDATE sources SET code = %s, name = %s WHERE id = %s", 
                   (code, data.get('name'), item_id))
        conn.commit()
        return jsonify({"success": True}), 200

@app.put('/api/locations/<int:item_id>')
def update_location(item_id):
    data = request.get_json(force=True)
    code = data.get('code', '').strip()
    # Validate 3-digit format
    if not code.isdigit() or len(code) != 3:
        return jsonify({"error": "Invalid code format: Code must be exactly 3 digits (e.g., 001)"}), 400
    # Ensure code is formatted with leading zeros
    formatted_code = code.zfill(3)
    # Reject 000
    if formatted_code == '000':
        return jsonify({"error": "Invalid code: Code must start from 001, not 000"}), 400
    # Check for duplicate code (excluding current item)
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT id FROM locations WHERE code = %s AND id != %s", (formatted_code, item_id))
        if cur.fetchone():
            return jsonify({"error": "Duplicate code: Code already exists"}), 400
        cur.execute("UPDATE locations SET code = %s, name = %s WHERE id = %s", 
                   (formatted_code, data.get('name'), item_id))
        conn.commit()
        return jsonify({"success": True}), 200

@app.put('/api/record-owners/<int:item_id>')
def update_owner(item_id):
    data = request.get_json(force=True)
    code = data.get('code', '').strip()
    # Validate 4-digit format
    if not code.isdigit() or len(code) != 4:
        return jsonify({"error": "Invalid code format: Code must be exactly 4 digits (e.g., 0001)"}), 400
    # Ensure code is formatted with leading zeros
    formatted_code = code.zfill(4)
    # Reject 0000
    if formatted_code == '0000':
        return jsonify({"error": "Invalid code: Code must start from 0001, not 0000"}), 400
    # Check for duplicate code (excluding current item)
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT id FROM record_owners WHERE code = %s AND id != %s", (formatted_code, item_id))
        if cur.fetchone():
            return jsonify({"error": "Duplicate code: Code already exists"}), 400
        cur.execute("UPDATE record_owners SET code = %s, name = %s WHERE id = %s", 
                   (formatted_code, data.get('name'), item_id))
        conn.commit()
        return jsonify({"success": True}), 200

@app.put('/api/record-types/<int:item_id>')
def update_record_type(item_id):
    data = request.get_json(force=True)
    code = data.get('code', '').strip()
    # Validate 3-digit format
    if not code.isdigit() or len(code) != 3:
        return jsonify({"error": "Invalid code format: Code must be exactly 3 digits (e.g., 001)"}), 400
    # Ensure code is formatted with leading zeros
    formatted_code = code.zfill(3)
    # Reject 000
    if formatted_code == '000':
        return jsonify({"error": "Invalid code: Code must start from 001, not 000"}), 400
    # Check for duplicate code (excluding current item)
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT id FROM record_types WHERE code = %s AND id != %s", (formatted_code, item_id))
        if cur.fetchone():
            return jsonify({"error": "Duplicate code: Code already exists"}), 400
        cur.execute("UPDATE record_types SET code = %s, name = %s WHERE id = %s", 
                   (formatted_code, data.get('name'), item_id))
        conn.commit()
        return jsonify({"success": True}), 200

@app.put('/api/book-parts/<int:item_id>')
def update_book_part(item_id):
    data = request.get_json(force=True)
    code = data.get('code')
    # Check for duplicate code (excluding current item)
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute("SELECT id FROM book_parts WHERE code = %s AND id != %s", (code, item_id))
        if cur.fetchone():
            return jsonify({"error": "Duplicate code: Code already exists"}), 400
        cur.execute("UPDATE book_parts SET code = %s, name = %s WHERE id = %s", 
                   (code, data.get('name'), item_id))
        conn.commit()
        return jsonify({"success": True}), 200

@app.put('/api/record-codes/<int:item_id>')
def update_record_code(item_id):
    data = request.get_json(force=True)
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute("UPDATE record_codes SET owner_id = %s, type_id = %s, record_name = %s, code = %s WHERE id = %s", 
                   (data.get('owner_id'), data.get('type_id'), data.get('record_name'), data.get('code'), item_id))
        conn.commit()
        return jsonify({"success": True}), 200

# ========== DELETE ENDPOINTS ==========
@app.delete('/api/sources/<int:item_id>')
def delete_source(item_id):
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute("DELETE FROM sources WHERE id = %s", (item_id,))
        conn.commit()
        return jsonify({"success": True}), 200

@app.delete('/api/locations/<int:item_id>')
def delete_location(item_id):
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute("DELETE FROM locations WHERE id = %s", (item_id,))
        conn.commit()
        return jsonify({"success": True}), 200

@app.delete('/api/record-owners/<int:item_id>')
def delete_owner(item_id):
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute("DELETE FROM record_owners WHERE id = %s", (item_id,))
        conn.commit()
        return jsonify({"success": True}), 200

@app.delete('/api/record-types/<int:item_id>')
def delete_record_type(item_id):
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute("DELETE FROM record_types WHERE id = %s", (item_id,))
        conn.commit()
        return jsonify({"success": True}), 200

@app.delete('/api/book-parts/<int:item_id>')
def delete_book_part(item_id):
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute("DELETE FROM book_parts WHERE id = %s", (item_id,))
        conn.commit()
        return jsonify({"success": True}), 200

@app.delete('/api/record-codes/<int:item_id>')
def delete_record_code(item_id):
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute("DELETE FROM record_codes WHERE id = %s", (item_id,))
        conn.commit()
        return jsonify({"success": True}), 200


@app.post('/api/renaming-log')
def add_renaming_log():
    data = request.get_json(force=True)
    fields = [
        'source_id', 'location_id', 'owner_id', 'type_id', 'book_part_id',
        'record_name', 'record_code', 'original_filename', 'new_filename', 'dest_path'
    ]
    row_id = insert_row('renaming_log', data, fields)
    return jsonify({"id": row_id}), 201


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)


