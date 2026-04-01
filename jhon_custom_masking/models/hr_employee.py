import json
import os
import logging
from cryptography.fernet import Fernet
from odoo import models, fields, api
from odoo.tools import config

_logger = logging.getLogger(__name__)

class HrEmployee(models.Model):
    _inherit = 'hr.employee'

    # ==========================================
    # 1. THE VAULT (The only physical DB column)
    # ==========================================
    crypto_vault = fields.Char(string="Encrypted Data Vault", readonly=True, copy=False)

    # ==========================================
    # 2. YOUR ENCRYPTED FIELDS
    # ==========================================
    _vault_fields = [
        'identification_id', 
        'passport_id', 
        'gender',
        'religion',
        'marital',
        'ssnid',
        'spouse_complete_name',
        'country_id' # Added Many2one field
    ]

    # Define them normally, but hijack them with our unified compute/inverse
    identification_id = fields.Char(compute="_compute_vault", inverse="_inverse_vault", store=False)
    passport_id = fields.Char(compute="_compute_vault", inverse="_inverse_vault", store=False)
    religion = fields.Char(compute="_compute_vault", inverse="_inverse_vault", store=False)
    gender = fields.Selection([
        ('male', 'Male'),
        ('female', 'Female'),
        ('other', 'Other')
    ], compute="_compute_vault", inverse="_inverse_vault", store=False)
    ssnid = fields.Char(compute="_compute_vault", inverse="_inverse_vault", store=False)
    spouse_complete_name = fields.Char(compute="_compute_vault", inverse="_inverse_vault", store=False)
    marital = fields.Selection([
        ('single', 'Single'),
        ('married', 'Married'),
        ('cohabitant', 'Legal Cohabitant'),
        ('widowed', 'Widowed'),
        ('divorced', 'Divorced')
    ], compute="_compute_vault", inverse="_inverse_vault", store=False)
    
    # Redefine the Many2one field
    country_id = fields.Many2one(
        'res.country', 
        string='Nationality (Country)', 
        compute="_compute_vault", 
        inverse="_inverse_vault", 
        store=False
    )

    # ==========================================
    # 3. THE ENCRYPTION ENGINE
    # ==========================================

    def _get_crypto_key(self):
        """
        Retrieves the encryption key. 
        Tries the environment variable first, then falls back to Docker Secrets.
        """

        # 1. Check Odoo config for encryption key (highest priority)
        key = config.get('encryption_key')
        # _logger.info("fernet key: %s", key)
        if key:
            return key.encode()

        # 2. Check for Environment Variable first
        key = os.environ.get('ODOO_ENCRYPTION_KEY')
        if key:
            return key.encode()
        
        # 2. Fall back to Docker Secret file
        secret_path = '/run/secrets/odoo_encryption_key'
        try:
            with open(secret_path, 'r') as file:
                # Read the file and strip any accidental newlines or spaces
                secret_key = file.read().strip()
                return secret_key.encode()
                
        except FileNotFoundError:
            _logger.error("CRITICAL: Docker secret file not found at %s", secret_path)
            return None
        except Exception as e:
            _logger.error("CRITICAL: Failed to read encryption key: %s", e)
            return None

    @api.depends('crypto_vault')
    def _compute_vault(self):
        """Unpacks the vault and deals the data to the UI fields"""
        key = self._get_crypto_key()
        f = Fernet(key) if key else None

        for rec in self:
            # Clear all fields first
            for fname in self._vault_fields:
                rec[fname] = False
            
            if f and rec.crypto_vault:
                try:
                    data = json.loads(f.decrypt(rec.crypto_vault.encode()).decode())
                    for fname in self._vault_fields:
                        if fname in data:
                            # For Many2one, Odoo automatically translates the integer ID back to the recordset
                            rec[fname] = data[fname]
                except Exception as e:
                    _logger.warning(f"Failed to decrypt vault for {rec.id}: {e}")

    def _inverse_vault(self):
        """Packs the UI fields into JSON and encrypts them into the vault"""
        key = self._get_crypto_key()
        if not key:
            return
            
        f = Fernet(key)
        for rec in self:
            data = {}
            for fname in self._vault_fields:
                val = rec[fname]
                if val:
                    # Check if the field is an Odoo Recordset (like Many2one)
                    if isinstance(val, models.BaseModel):
                        data[fname] = val.id
                    else:
                        data[fname] = val
            
            rec.crypto_vault = f.encrypt(json.dumps(data).encode()).decode()

    # ==========================================
    # 4. THE DOMAIN INTERCEPTOR (The Magic)
    # ==========================================
    @api.model
    def _search(self, domain, *args, **kwargs):
        """
        Intercepts the search. If someone searches for an encrypted field, 
        we find the matches in Python and rewrite the domain for PostgreSQL.
        """
        if domain:
            new_domain = []
            for arg in domain:
                if isinstance(arg, tuple) and arg[0] in self._vault_fields:
                    field_name, operator, value = arg
                    
                    # Handle if the search value passed is a Recordset
                    if isinstance(value, models.BaseModel):
                        value = value.id
                        
                    matching_ids = self._get_ids_for_vault_field(field_name, operator, value)
                    new_domain.append(('id', 'in', matching_ids))
                else:
                    new_domain.append(arg)
            domain = new_domain

        # Pass the modified domain, and blindly forward all other arguments
        return super()._search(domain, *args, **kwargs)

    def _get_ids_for_vault_field(self, field_name, operator, value):
        """Decryption search logic returning a list of employee IDs"""
        key = self._get_crypto_key()
        if not key:
            return [0]

        f = Fernet(key)
        matching_ids = []

        self.env.cr.execute("SELECT id, crypto_vault FROM hr_employee WHERE crypto_vault IS NOT NULL")
        
        for rec_id, vault_data in self.env.cr.fetchall():
            try:
                data = json.loads(f.decrypt(vault_data.encode()).decode())
                val = data.get(field_name)

                if val is None and value is not False:
                    continue

                if operator == '=' and val == value:
                    matching_ids.append(rec_id)
                elif operator == '!=' and val != value:
                    matching_ids.append(rec_id)
                elif operator in ('ilike', 'like') and value and str(value).lower() in str(val).lower():
                    matching_ids.append(rec_id)
                elif operator == 'in' and val in value:
                    matching_ids.append(rec_id)
            except:
                continue

        return matching_ids if matching_ids else [0]

    @api.model
    def _run_encryption_cron(self):
        """
        Cron job to encrypt existing plaintext data into crypto_vault.
        Uses raw SQL to bypass ORM computed field logic and ensure data access.
        """
        _logger.info("Jhon Custom Masking: Starting encryption cron job...")
        
        key = self._get_crypto_key()
        if not key:
            _logger.error("CRITICAL: No encryption key found. Cron job aborted.")
            return

        f = Fernet(key)
        
        # 1. Check which columns actually exist in the DB
        self.env.cr.execute("""
            SELECT column_name 
            FROM information_schema.columns 
            WHERE table_name = 'hr_employee'
        """)
        existing_columns = {row[0] for row in self.env.cr.fetchall()}
        
        # Filter vault fields to only those that exist as physical columns
        fields_to_process = [field for field in self._vault_fields if field in existing_columns]
        
        if not fields_to_process:
            _logger.info("No plaintext columns found to migrate.")
            return

        # 2. Fetch data using raw SQL
        cols_sql = ", ".join(f'"{col}"' for col in fields_to_process)
        query = f'SELECT id, crypto_vault, {cols_sql} FROM hr_employee'
        self.env.cr.execute(query)
        employees = self.env.cr.fetchall()
        
        migrated_count = 0
        
        for row in employees:
            emp_id = row[0]
            existing_vault = row[1]
            values = row[2:] # Values corresponding to fields_to_process
            
            data_to_encrypt = {}
            
            # Preserve existing vault data if any
            if existing_vault:
                try:
                    data_to_encrypt = json.loads(f.decrypt(existing_vault.encode()).decode())
                except Exception:
                    pass
            
            has_new_data = False
            for idx, field in enumerate(fields_to_process):
                val = values[idx]
                # Encrypt if value exists and is not empty/False
                if val is not None and val != False and val != '':
                    data_to_encrypt[field] = val
                    has_new_data = True
            
            if has_new_data:
                try:
                    encrypted_blob = f.encrypt(json.dumps(data_to_encrypt).encode()).decode()
                    
                    # Update vault and NULL the plaintext columns to clean up
                    set_clause = "crypto_vault = %s"
                    null_clause = ", ".join(f'"{col}" = NULL' for col in fields_to_process)
                    
                    update_query = f"UPDATE hr_employee SET {set_clause}, {null_clause} WHERE id = %s"
                    
                    self.env.cr.execute(update_query, (encrypted_blob, emp_id))
                    migrated_count += 1
                except Exception as e:
                    _logger.error(f"Failed to encrypt data for employee ID {emp_id}: {e}")

        _logger.info(f"Cron job finished. Encrypted data for {migrated_count} employees.")