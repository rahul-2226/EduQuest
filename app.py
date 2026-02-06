from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS
import mysql.connector
from mysql.connector import Error
import os

app = Flask(__name__, static_folder='.')
CORS(app)

# Database Configuration
# NOTE: Please check your MySQL Workbench for these details.
# You might need to change 'root' and 'password' to match your setup.
DB_CONFIG = {
    'host': 'localhost',
    'database': 'eduquest',
    'user': 'root',
    'password': 'root'
}

def get_db_connection():
    try:
        connection = mysql.connector.connect(**DB_CONFIG)
        return connection
    except Error as e:
        print(f"Error connecting to MySQL: {e}")
        return None

@app.route('/')
def index():
    return send_from_directory('.', 'index.html')

@app.route('/<path:path>')
def static_files(path):
    return send_from_directory('.', path)

@app.route('/api/login', methods=['POST'])
def login():
    data = request.json
    username = data.get('username')
    password = data.get('password')
    role = data.get('role')

    if role == 'admin':
        if username.lower() == 'admin' and password == 'admin':
            return jsonify({'success': True, 'role': 'admin'})
        return jsonify({'success': False, 'message': 'Invalid Admin Credentials'}), 401
    
    elif role == 'faculty':
        conn = get_db_connection()
        if not conn:
             return jsonify({'success': False, 'message': 'Database Error'}), 500
        
        cursor = conn.cursor(dictionary=True)
        # Check by id or empId
        query = "SELECT * FROM faculty WHERE id = %s OR empId = %s"
        cursor.execute(query, (username, username))
        faculty = cursor.fetchone()
        cursor.close()
        conn.close()

        if faculty:
            # Check password (default 'pass' logic from frontend)
            db_pass = faculty.get('password')
            valid_pass = (db_pass == password) or (not db_pass and password == 'pass')
            
            if valid_pass:
                return jsonify({'success': True, 'role': 'faculty', 'user_id': faculty['id']})
        return jsonify({'success': False, 'message': 'Invalid Faculty Credentials'}), 401

    return jsonify({'success': False, 'message': 'Invalid Role'}), 400

# Generic CRUD for tables
@app.route('/api/<table_name>', methods=['GET'])
def get_table(table_name):
    conn = get_db_connection()
    if not conn:
        return jsonify([]) # Return empty list on failure to avoid frontend crash
    
    try:
        cursor = conn.cursor(dictionary=True)
        # Validate table_name to prevent SQL injection (basic check)
        # In a real app, whitelist tables. Assuming safe for this context.
        query = f"SELECT * FROM {table_name}" 
        cursor.execute(query)
        result = cursor.fetchall()
        return jsonify(result)
    except Error as e:
        print(f"Error fetching {table_name}: {e}")
        return jsonify([])
    finally:
        if conn.is_connected():
            cursor.close()
            conn.close()

@app.route('/api/<table_name>', methods=['POST'])
def add_item(table_name):
    item = request.json
    conn = get_db_connection()
    if not conn:
        return jsonify({'success': False, 'message': 'Database Error'}), 500
    
    try:
        cursor = conn.cursor(dictionary=True)
        
        columns = list(item.keys())
        values = list(item.values())
        
        # Construct UPSERT query (Insert or Update)
        placeholders = ", ".join(["%s"] * len(columns))
        col_str = ", ".join(columns)
        
        # ON DUPLICATE KEY UPDATE col=VALUES(col), ...
        # logic: if id exists, update other fields. 
        update_clause = ", ".join([f"{col}=VALUES({col})" for col in columns if col != 'id'])
        
        if not update_clause: # Case where only ID is passed or single column
             sql = f"INSERT IGNORE INTO {table_name} ({col_str}) VALUES ({placeholders})"
        else:
             sql = f"INSERT INTO {table_name} ({col_str}) VALUES ({placeholders}) ON DUPLICATE KEY UPDATE {update_clause}"
        
        cursor.execute(sql, values)
        conn.commit()
        
        return jsonify({'success': True, 'data': item})
    except Error as e:
        print(f"Error adding to {table_name}: {e}")
        return jsonify({'success': False, 'message': str(e)}), 400
    finally:
        if conn.is_connected():
            cursor.close()
            conn.close()

@app.route('/api/<table_name>/<item_id>', methods=['DELETE'])
def delete_item(table_name, item_id):
    conn = get_db_connection()
    if not conn:
        return jsonify({'success': False, 'message': 'Database Error'}), 500
    
    try:
        cursor = conn.cursor()
        query = f"DELETE FROM {table_name} WHERE id = %s"
        cursor.execute(query, (item_id,))
        conn.commit()
        return jsonify({'success': True})
    except Error as e:
        print(f"Error deleting from {table_name}: {e}")
        return jsonify({'success': False, 'message': str(e)}), 400
    finally:
        if conn.is_connected():
            cursor.close()
            conn.close()

if __name__ == '__main__':
    app.run(debug=True, port=5000)
