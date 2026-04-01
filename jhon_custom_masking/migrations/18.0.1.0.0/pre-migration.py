# -*- coding: utf-8 -*-

import logging

try:
    from odoo.addons.jhon_custom_masking.hooks import _run_encryption_migration
except ImportError:
    _run_encryption_migration = None

_logger = logging.getLogger(__name__)

def migrate(cr, version):
    _logger.info("Pre-migration 18.0.1.0.0: Triggering encryption of sensitive data for module upgrade...")
    if _run_encryption_migration:
        _run_encryption_migration(cr)
    else:
        _logger.error("Could not import _run_encryption_migration from hooks.py. Migration skipped.")
