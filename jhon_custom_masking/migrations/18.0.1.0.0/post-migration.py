import logging

_logger = logging.getLogger(__name__)

def migrate(cr, version):
    """
    Triggered ONLY upon upgrading the module.
    """
    _logger.info("Post-migration upgrade hook triggered for version %s.", version)
    _logger.info("Encryption migration handled in pre-migration step.")