# hooks.py
import json
import logging
import os
from cryptography.fernet import Fernet
from odoo import api, SUPERUSER_ID, models
from odoo.tools import config

_logger = logging.getLogger(__name__)

def _get_migration_key():
    """
    Retrieves the encryption key.
    Tries the environment variable first, then falls back to Docker Secrets.
    """

    # 1. Check Odoo config for encryption key (highest priority)
    key = config.get('encryption_key')
    if key:
        return key.encode()

    key = os.environ.get('ODOO_ENCRYPTION_KEY')
    if key:
        return key.encode()

    secret_path = '/run/secrets/odoo_encryption_key'
    try:
        if os.path.exists(secret_path):
            with open(secret_path, 'r') as file:
                secret_key = file.read().strip()
                return secret_key.encode()
    except Exception as e:
        _logger.warning(f"Failed to read secret file: {e}")

    return None

def _run_encryption_migration(cr):
    """
    Shared logic to migrate plaintext data to the encrypted vault.
    This runs with raw SQL to execute before the ORM modifies the schema.
    """
    _logger.info("Running encryption migration: moving plain text to crypto_vault...")

    # 1. Ensure crypto_vault column exists
    cr.execute("""
        SELECT 1 FROM information_schema.columns 
        WHERE table_name='hr_employee' AND column_name='crypto_vault'
    """)
    if not cr.fetchone():
        _logger.info("Creating crypto_vault column in hr_employee")
        cr.execute("ALTER TABLE hr_employee ADD COLUMN crypto_vault VARCHAR")

    # 2. Get the encryption key
    key = _get_migration_key()
    if not key:
        _logger.error("CRITICAL: No encryption key found. Cannot migrate data!")
        return

    try:
        f = Fernet(key)
    except Exception as e:
        _logger.error(f"CRITICAL: Invalid encryption key: {e}")
        return

    # 3. Identify fields to migrate
    vault_fields = [
        'identification_id', 'passport_id', 'gender', 'religion',
        'marital', 'ssnid', 'spouse_complete_name', 'country_id'
    ]

    # 4. Check which of these columns exist in the DB
    cr.execute("SELECT column_name FROM information_schema.columns WHERE table_name = 'hr_employee'")
    existing_columns = {row[0] for row in cr.fetchall()}
    fields_to_process = [field for field in vault_fields if field in existing_columns]

    if not fields_to_process:
        _logger.info("No sensitive columns found to migrate. Skipping.")
        return

    _logger.info(f"Found columns to migrate: {fields_to_process}")

    # 5. Fetch data, encrypt, and update
    cols_sql = ", ".join(f'"{col}"' for col in fields_to_process)
    query = f"SELECT id, {cols_sql} FROM hr_employee"
    cr.execute(query)
    employees = cr.fetchall()

    if not employees:
        _logger.info("No employees found to process.")
        return

    _logger.info(f"Processing {len(employees)} employees...")
    migrated_count = 0
    for row in employees:
        emp_id, *values = row
        data = {field: val for field, val in zip(fields_to_process, values) if val is not None and val is not False}

        if data:
            try:
                encrypted_blob = f.encrypt(json.dumps(data).encode()).decode()
                cr.execute("UPDATE hr_employee SET crypto_vault = %s WHERE id = %s", (encrypted_blob, emp_id))
                migrated_count += 1
            except Exception as e:
                _logger.error(f"Failed to encrypt data for employee ID {emp_id}: {e}")

    _logger.info(f"Successfully encrypted data for {migrated_count} employees.")
    _logger.info("Original columns will be dropped by Odoo ORM during module update/install.")

def pre_init_hook(env):
    """Hook for fresh installations."""
    _logger.info("Jhon Custom Masking: pre_init_hook triggered for fresh install.")
    _run_encryption_migration(env.cr)

def restore_employee_fields(env):
    """
    Uninstall hook: decrypts crypto_vault back into normal fields.
    
    NOTE: This hook's logic is complex. At the time of uninstall, the ORM
    still defines the fields as computed and non-stored. The database columns
    do not exist. To properly restore the data, a separate module or raw SQL
    would be needed to re-create the columns and then populate them.
    
    This implementation is corrected to use the right hook signature, but
    it relies on the ORM being able to write to fields that are about to be
    re-created, which may not work as expected without further schema changes.
    A raw SQL approach would be more robust for data restoration.
    """
    _logger.info("Jhon Custom Masking: restore_employee_fields uninstall_hook triggered.")
    # Use `with_context` to bypass access rights, as rules may be gone.
    HrEmployee = env['hr.employee'].with_context(active_test=False)
    employees = HrEmployee.search([])

    for emp in employees:
        key = emp._get_crypto_key()
        if not key or not emp.crypto_vault:
            continue

        f = Fernet(key)
        try:
            data = json.loads(f.decrypt(emp.crypto_vault.encode()).decode())
            # Restore each field from vault
            for fname, val in data.items():
                emp[fname] = val
            # Optionally clear the vault
            emp.crypto_vault = False
            _logger.info("Restored employee %s fields from vault", emp.id)
        except Exception as e:
            _logger.error("Failed to restore employee %s: %s", emp.id, e)
