# -*- coding: utf-8 -*-
import os
import logging
import boto3
import werkzeug.security
from odoo import api, models
from odoo.http import request, Stream   # <-- fixed import
from odoo.tools import config

_logger = logging.getLogger(__name__)


def _get_s3_client():
    return boto3.client(
        's3',
        aws_access_key_id=os.environ.get('S3_ACCESS_KEY'),
        aws_secret_access_key=os.environ.get('S3_SECRET_KEY'),
        endpoint_url=os.environ.get('S3_ENDPOINT'),
        region_name=os.environ.get('S3_REGION', 'us-east-1'),
    )


def _get_s3_bucket():
    return os.environ.get('S3_BUCKET')


class IrAttachment(models.Model):
    _inherit = 'ir.attachment'

    # ------------------------------
    # Storage selector
    # ------------------------------
    @api.model
    def _storage(self):
        """Forcing Odoo to use s3 as storage."""
        # return self.env['ir.config_parameter'].sudo().get_param('ir_attachment.location', 'file')
        return 's3'

    # ------------------------------
    # File Read
    # ------------------------------
    @api.model
    def _file_read(self, fname):
        assert isinstance(self, IrAttachment)
        backend = self._storage()

        if backend == 'file':
            full_path = self._full_path(fname)
            try:
                with open(full_path, 'rb') as f:
                    return f.read()
            except (IOError, OSError):
                _logger.info("_read_file reading %s", full_path, exc_info=True)
            return b''

        elif backend == 's3':
            s3 = _get_s3_client()
            bucket = _get_s3_bucket()
            try:
                obj = s3.get_object(Bucket=bucket, Key=fname)
                return obj['Body'].read()
            except Exception as e:
                _logger.warning("S3 read error for %s: %s. Falling back to filestore.", fname, e)

                # Fallback: try local filestore
                try:
                    full_path = self._full_path(fname)
                    with open(full_path, 'rb') as f:
                        return f.read()
                except (IOError, OSError) as e2:
                    _logger.error("Fallback filestore read error for %s: %s", fname, e2)
                    return b''


    # ------------------------------
    # File Write
    # ------------------------------
    @api.model
    def _file_write(self, bin_value, checksum):
        assert isinstance(self, IrAttachment)
        backend = self._storage()

        fname, full_path = self._get_path(bin_value, checksum)

        if backend == 'file':
            if not os.path.exists(full_path):
                try:
                    with open(full_path, 'wb') as fp:
                        fp.write(bin_value)
                    self._mark_for_gc(fname)
                except IOError:
                    _logger.info("_file_write writing %s", full_path, exc_info=True)

        elif backend == 's3':
            s3 = _get_s3_client()
            bucket = _get_s3_bucket()
            try:
                s3.put_object(Bucket=bucket, Key=fname, Body=bin_value)
                self._mark_for_gc(fname)
            except Exception as e:
                _logger.error("S3 write error for %s: %s", fname, e)

        return fname

    # ------------------------------
    # File Delete
    # ------------------------------
    @api.model
    def _file_delete(self, fname):
        backend = self._storage()

        if backend == 'file':
            self._mark_for_gc(fname)

        elif backend == 's3':
            s3 = _get_s3_client()
            bucket = _get_s3_bucket()
            try:
                s3.delete_object(Bucket=bucket, Key=fname)
            except Exception as e:
                _logger.warning("S3 delete error for %s: %s. Falling back to filestore.", fname, e)
                # Fallback: mark for GC in local filestore
                try:
                    self._mark_for_gc(fname)
                except Exception as e2:
                    _logger.error("Fallback filestore delete error for %s: %s", fname, e2)


    # ------------------------------
    # HTTP Stream
    # ------------------------------
    def _to_http_stream(self):
        """Create a :class:`~Stream` from an ir.attachment record."""
        self.ensure_one()

        stream = Stream(
            mimetype=self.mimetype,
            download_name=self.name,
            etag=self.checksum,
            public=self.public,
        )

        backend = self._storage()

        if backend == 'file' and self.store_fname:
            stream.type = 'path'
            stream.path = werkzeug.security.safe_join(
                os.path.abspath(config.filestore(request.db)),
                self.store_fname
            )
            stat = os.stat(stream.path)
            stream.last_modified = stat.st_mtime
            stream.size = stat.st_size

        elif backend == 's3' and self.store_fname:
            s3 = _get_s3_client()
            bucket = _get_s3_bucket()
            try:
                obj = s3.get_object(Bucket=bucket, Key=self.store_fname)
                data = obj['Body'].read()
                stream.type = 'data'
                stream.data = data
                stream.size = obj['ContentLength']
                stream.last_modified = obj['LastModified'].timestamp()
            except Exception as e:
                _logger.warning("S3 stream error for %s: %s. Falling back to filestore.", self.store_fname, e)

                # Fallback: try local filestore
                try:
                    stream.type = 'path'
                    stream.path = werkzeug.security.safe_join(
                        os.path.abspath(config.filestore(request.db)),
                        self.store_fname
                    )
                    stat = os.stat(stream.path)
                    stream.last_modified = stat.st_mtime
                    stream.size = stat.st_size
                except Exception as e2:
                    _logger.error("Fallback filestore read error for %s: %s", self.store_fname, e2)
                    stream.type = 'data'
                    stream.data = b''
                    stream.size = 0


        elif self.db_datas:
            stream.type = 'data'
            stream.data = self.raw
            stream.last_modified = self.write_date
            stream.size = len(stream.data)

        elif self.url:
            static_path = request.root.get_static_file(
                self.url,
                host=request.httprequest.environ.get('HTTP_HOST', '')
            )
            if static_path:
                stream = Stream.from_path(static_path, public=True)
            else:
                stream.type = 'url'
                stream.url = self.url

        else:
            stream.type = 'data'
            stream.data = b''
            stream.size = 0

        return stream