#!/usr/bin/env python3
"""
HiFiBerry Configuration Database

A simple key/value store for HiFiBerry OS configuration using SQLite
"""

import os
import sys
import sqlite3
import logging
import argparse
import base64

CONFIG_DB = "/var/hifiberry/config.sqlite"
KEY_FILE = "/etc/configdb.key"

class ConfigDB:
    """
    A class to manage key/value pairs in a SQLite database
    """

    def __init__(self, db_path=CONFIG_DB):
        """
        Initialize the database connection
        
        Args:
            db_path: Path to the SQLite database file (default: /var/hifiberry/config.sqlite)
        """
        self.db_path = db_path
        self._ensure_db_exists()
        
    def _connect(self):
        """Open the database so that a change is on the disk once committed.

        With SQLite's default a power cut soon after can still undo the last
        change, as the removal of its journal is not written out.
        """
        conn = sqlite3.connect(self.db_path)
        conn.execute("PRAGMA synchronous=EXTRA")
        return conn

    def _ensure_db_exists(self):
        """Create the database and table if they don't exist"""
        db_dir = os.path.dirname(self.db_path)
        if not os.path.exists(db_dir):
            try:
                os.makedirs(db_dir, exist_ok=True)
            except Exception as e:
                logging.error(f"Couldn't create directory {db_dir}: {str(e)}")
                return False
        
        try:
            conn = self._connect()
            cursor = conn.cursor()
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS config (
                    key TEXT PRIMARY KEY,
                    value TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    modified_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            conn.commit()
            conn.close()
            return True
        except Exception as e:
            logging.error(f"Couldn't initialize database: {str(e)}")
            return False

    def _get_encryption_key(self):
        """
        Retrieve the encryption key from the key file. If the file does not exist, create it.
        """
        if not os.path.exists(KEY_FILE):
            from cryptography.fernet import Fernet
            key = Fernet.generate_key()
            with open(KEY_FILE, "wb") as key_file:
                key_file.write(key)
            os.chmod(KEY_FILE, 0o600)  # Ensure only root can read/write
        else:
            with open(KEY_FILE, "rb") as key_file:
                key = key_file.read()
        return key

    def encrypt_value(self, value):
        """
        Encrypt a value using the encryption key.

        Args:
            value: The value to encrypt (string).

        Returns:
            The encrypted value (string).
        """
        # Imported where used: it is slow to load, and most callers never
        # touch an encrypted value.
        from cryptography.fernet import Fernet
        key = self._get_encryption_key()
        fernet = Fernet(key)
        encrypted_value = fernet.encrypt(value.encode())
        return encrypted_value.decode()

    def decrypt_value(self, encrypted_value):
        """
        Decrypt an encrypted value using the encryption key.

        Args:
            encrypted_value: The encrypted value to decrypt (string).

        Returns:
            The decrypted value (string).
        """
        # Imported where used: it is slow to load, and most callers never
        # touch an encrypted value.
        from cryptography.fernet import Fernet
        key = self._get_encryption_key()
        fernet = Fernet(key)
        decrypted_value = fernet.decrypt(encrypted_value.encode())
        return decrypted_value.decode()

    def get(self, key, default=None, secure=False):
        """
        Get a value from the database, optionally decrypting it if secure is True.

        Args:
            key: The key to retrieve
            default: Value to return if key doesn't exist
            secure: Whether to decrypt the value

        Returns:
            The value for the key or default if not found
        """
        try:
            conn = self._connect()
            cursor = conn.cursor()
            cursor.execute("SELECT value FROM config WHERE key = ?", (key,))
            result = cursor.fetchone()
            conn.close()

            if result:
                value = result[0]
                if secure:
                    value = self.decrypt_value(value)
                return value
            return default
        except Exception as e:
            logging.error(f"Error getting key {key}: {str(e)}")
            return default

    def set(self, key, value, secure=False):
        """
        Store a key/value pair in the database, optionally encrypting it if secure is True.

        Args:
            key: The key to store
            value: The value to store
            secure: Whether to encrypt the value

        Returns:
            True if successful, False otherwise
        """
        try:
            # Compare in plaintext space, before encrypting. Comparing a
            # decrypted stored value against a freshly encrypted one never
            # matches, so the skip-unchanged branch used to be dead for secure
            # values.
            current_value = self.get(key, secure=secure)
            if current_value == value:
                if secure:
                    logging.debug(f"Value for {key} is unchanged, skipping update")
                else:
                    logging.debug(f"Value for {key} is already '{value}', skipping update")
                return True

            stored_value = self.encrypt_value(value) if secure else value

            conn = self._connect()
            cursor = conn.cursor()
            cursor.execute('''
                INSERT OR REPLACE INTO config (key, value, modified_at)
                VALUES (?, ?, CURRENT_TIMESTAMP)
            ''', (key, stored_value))
            conn.commit()
            conn.close()

            # Never log a secure value or its previous version: config-server
            # runs with --verbose, so debug output is live in production.
            if secure:
                logging.debug(f"Stored secure value for key {key}")
            elif current_value is not None:
                logging.debug(f"Updated key {key} from '{current_value}' to '{value}'")
            else:
                logging.debug(f"Created new key {key} with value '{value}'")

            return True
        except Exception as e:
            logging.error(f"Error setting key {key}: {str(e)}")
            return False

    def delete(self, key):
        """
        Delete a key from the database
        
        Args:
            key: The key to delete
            
        Returns:
            True if successful, False otherwise
        """
        try:
            conn = self._connect()
            cursor = conn.cursor()
            cursor.execute("DELETE FROM config WHERE key = ?", (key,))
            conn.commit()
            conn.close()
            return True
        except Exception as e:
            logging.error(f"Error deleting key {key}: {str(e)}")
            return False
    
    def list_keys(self, prefix=None):
        """
        List all keys in the database, optionally filtered by prefix
        
        Args:
            prefix: Optional prefix to filter keys
            
        Returns:
            List of keys
        """
        try:
            conn = self._connect()
            cursor = conn.cursor()
            
            if prefix:
                cursor.execute("SELECT key FROM config WHERE key LIKE ?", (prefix + "%",))
            else:
                cursor.execute("SELECT key FROM config")
                
            keys = [row[0] for row in cursor.fetchall()]
            conn.close()
            return keys
        except Exception as e:
            logging.error(f"Error listing keys: {str(e)}")
            return []
    
    def clear_all(self):
        """
        Delete all keys from the database

        Returns:
            True if successful, False otherwise
        """
        try:
            conn = self._connect()
            cursor = conn.cursor()
            cursor.execute("DELETE FROM config")
            count = cursor.rowcount
            conn.commit()
            conn.close()
            logging.info(f"Cleared all {count} keys from config database")
            return True
        except Exception as e:
            logging.error(f"Error clearing config database: {str(e)}")
            return False

    def get_all(self, prefix=None):
        """
        Get all key/value pairs, optionally filtered by prefix
        
        Args:
            prefix: Optional prefix to filter keys
            
        Returns:
            Dictionary of key/value pairs
        """
        try:
            conn = self._connect()
            cursor = conn.cursor()
            
            if prefix:
                cursor.execute("SELECT key, value FROM config WHERE key LIKE ?", (prefix + "%",))
            else:
                cursor.execute("SELECT key, value FROM config")
                
            result = {row[0]: row[1] for row in cursor.fetchall()}
            conn.close()
            return result
        except Exception as e:
            logging.error(f"Error getting all keys: {str(e)}")
            return {}

    # Flask handler methods for API endpoints
    def handle_get_config_keys(self):
        """Flask handler: Get all configuration keys"""
        from flask import request, jsonify
        try:
            prefix = request.args.get('prefix')
            keys = self.list_keys(prefix)
            return jsonify({
                'status': 'success',
                'data': keys,
                'count': len(keys)
            })
        except Exception as e:
            logging.error(f"Error getting config keys: {e}")
            return jsonify({
                'status': 'error',
                'message': 'Failed to retrieve configuration keys'
            }), 500
    
    def handle_get_config_value(self, key: str):
        """Flask handler: Get a specific configuration value.

        This route is reachable without authentication (the auth gateway
        classifies GET /key/<key> as "ok"), so it must never return decrypted
        secrets: a `secure=true` query parameter is deliberately ignored here.
        Authenticated callers read encrypted values via the risky-tier path
        GET /key/<key>/secure (handle_get_config_value_secure).
        """
        return self._get_config_value_response(key, secure=False)

    def handle_get_config_value_secure(self, key: str):
        """Flask handler: Get a config value, decrypting it if it is stored
        secure. Served on the risky-tier path /key/<key>/secure, so the auth
        gateway requires a valid session before this can be reached."""
        return self._get_config_value_response(key, secure=True)

    def _get_config_value_response(self, key: str, secure: bool):
        from flask import request, jsonify
        try:
            default = request.args.get('default')

            value = self.get(key, default, secure)

            if value is None and default is None:
                return jsonify({
                    'status': 'error',
                    'message': f'Configuration key "{key}" not found'
                }), 404

            return jsonify({
                'status': 'success',
                'data': {
                    'key': key,
                    'value': value
                }
            })
        except Exception as e:
            logging.error(f"Error getting config value for key {key}: {e}")
            return jsonify({
                'status': 'error',
                'message': 'Failed to retrieve configuration value'
            }), 500
    
    def handle_set_config_value(self, key: str):
        """Flask handler: Set a configuration value"""
        from flask import request, jsonify
        try:
            if not request.is_json:
                return jsonify({
                    'status': 'error',
                    'message': 'Content-Type must be application/json'
                }), 400
            
            data = request.get_json()
            if 'value' not in data:
                return jsonify({
                    'status': 'error',
                    'message': 'Missing required field: value'
                }), 400
            
            value = data['value']
            secure = data.get('secure', False)
            
            # Convert value to string if it's not already
            if not isinstance(value, str):
                value = str(value)
            
            success = self.set(key, value, secure)

            if success:
                # Echoing a secure value back would put the credential into
                # request logs and any support bundle that captures them. The
                # caller already has it; it does not need to come back.
                data = {'key': key} if secure else {'key': key, 'value': value}
                return jsonify({
                    'status': 'success',
                    'message': f'Configuration key "{key}" set successfully',
                    'data': data
                })
            else:
                return jsonify({
                    'status': 'error',
                    'message': 'Failed to set configuration value'
                }), 500
                
        except Exception as e:
            logging.error(f"Error setting config value for key {key}: {e}")
            return jsonify({
                'status': 'error',
                'message': 'Failed to set configuration value'
            }), 500
    
    def handle_delete_config_value(self, key: str):
        """Flask handler: Delete a configuration value"""
        from flask import jsonify
        try:
            success = self.delete(key)
            
            if success:
                return jsonify({
                    'status': 'success',
                    'message': f'Configuration key "{key}" deleted successfully'
                })
            else:
                return jsonify({
                    'status': 'error',
                    'message': 'Failed to delete configuration value'
                }), 500
                
        except Exception as e:
            logging.error(f"Error deleting config value for key {key}: {e}")
            return jsonify({
                'status': 'error',
                'message': 'Failed to delete configuration value'
            }), 500

def main():
    # Configure logging
    logging.basicConfig(level=logging.INFO,
                        format='%(levelname)s: %(message)s')

    # Create the parser
    parser = argparse.ArgumentParser(description='Manage HiFiBerry OS configuration database')
    
    # Create arguments for the different commands
    parser.add_argument('--get', metavar='KEY', help='Get a value from the configuration')
    parser.add_argument('--set', nargs=2, metavar=('KEY', 'VALUE'), help='Set a key/value pair')
    parser.add_argument('--delete', metavar='KEY', help='Delete a key')
    parser.add_argument('--list', action='store_true', help='List all keys')
    parser.add_argument('--dump', action='store_true', help='Dump all key/value pairs')
    parser.add_argument('--prefix', help='Filter keys by prefix (for use with --list or --dump)')
    parser.add_argument('--default', help='Default value if key does not exist (for use with --get)')
    parser.add_argument('--verbose', '-v', action='store_true', help='Enable verbose logging')
    
    # Handle positional command syntax as well (for backwards compatibility)
    parser.add_argument('command', nargs='?', help='Legacy command (get, set, delete, list, dump)')
    parser.add_argument('args', nargs='*', help='Legacy command arguments')
    
    # Parse arguments
    args = parser.parse_args()
    
    # Set logging level
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    # Initialize database
    db = ConfigDB()
    
    # Handle commands with preference for new-style (--option) commands
    
    # --get command
    if args.get:
        value = db.get(args.get, args.default)
        if value is not None:
            print(value)
            return 0
        else:
            return 1
            
    # --set command
    elif args.set:
        key, value = args.set
        success = db.set(key, value)
        if not success:
            logging.error(f"Failed to set {key}")
            return 1
        return 0
            
    # --delete command
    elif args.delete:
        success = db.delete(args.delete)
        if not success:
            logging.error(f"Failed to delete {args.delete}")
            return 1
        return 0
            
    # --list command
    elif args.list:
        keys = db.list_keys(args.prefix)
        for key in keys:
            print(key)
        return 0
            
    # --dump command
    elif args.dump:
        entries = db.get_all(args.prefix)
        for key, value in entries.items():
            print(f"{key}={value}")
        return 0
    
    # Handle legacy (positional) syntax if no new-style commands were given
    elif args.command:
        if args.command == 'get' and args.args:
            key = args.args[0]
            default = args.args[1] if len(args.args) > 1 else None
            value = db.get(key, default)
            if value is not None:
                print(value)
                return 0
            else:
                return 1
                
        elif args.command == 'set' and len(args.args) >= 2:
            key = args.args[0]
            value = args.args[1]
            success = db.set(key, value)
            if not success:
                logging.error(f"Failed to set {key}")
                return 1
            return 0
                
        elif args.command == 'delete' and args.args:
            key = args.args[0]
            success = db.delete(key)
            if not success:
                logging.error(f"Failed to delete {key}")
                return 1
            return 0
                
        elif args.command == 'list':
            prefix = args.args[0] if args.args else None
            keys = db.list_keys(prefix)
            for key in keys:
                print(key)
            return 0
                
        elif args.command == 'dump':
            prefix = args.args[0] if args.args else None
            entries = db.get_all(prefix)
            for key, value in entries.items():
                print(f"{key}={value}")
            return 0
    
    # If no action specified, show help
    parser.print_help()
    return 1

if __name__ == "__main__":
    sys.exit(main())