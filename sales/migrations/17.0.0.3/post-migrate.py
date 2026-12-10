"""Give every existing customer its own address as a selectable Ship To and Bill To."""
from odoo import SUPERUSER_ID, api


def migrate(cr, version):
    for table in ('sales_ship_to', 'sales_bill_to'):
        # NULL would sort before the main address
        cr.execute(f"UPDATE {table} SET is_main = false WHERE is_main IS NULL")
    env = api.Environment(cr, SUPERUSER_ID, {})
    env['sales.customer'].with_context(active_test=False).search([])._sync_main_addresses()
