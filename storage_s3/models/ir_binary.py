from odoo import models
from odoo.http import Stream

class IrBinary(models.AbstractModel):
    _inherit = 'ir.binary'

    def _record_to_stream(self, record, field_name):
        # If this is an S3 attachment, we serve it as binary data
        if (record._name == 'ir.attachment' and 
            record.store_fname and 
            self.env['ir.attachment']._storage() == 's3'):
            
            # Fetch data from S3 via our overridden _file_read
            data = record._file_read(record.store_fname)
            
            return Stream(
                type='data',
                data=data,
                mimetype=record.mimetype,
                download_name=record.name,
                etag=record.checksum,
                last_modified=record.write_date,
                size=len(data),
            )
            
        return super()._record_to_stream(record, field_name)