"""Give every existing customer its own address as a selectable Sold To."""
from odoo import SUPERUSER_ID, api


def migrate(cr, version):
    # NULL would sort before the main address
    cr.execute("UPDATE sales_sold_to SET is_main = false WHERE is_main IS NULL")
    env = api.Environment(cr, SUPERUSER_ID, {})
    env['sales.customer'].with_context(active_test=False).search([])._sync_main_addresses()
