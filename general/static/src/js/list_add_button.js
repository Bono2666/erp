/** @odoo-module **/

import { _t } from "@web/core/l10n/translation";
import { patch } from "@web/core/utils/patch";
import { ListRenderer } from "@web/views/list/list_renderer";

/**
 * Detail grids: the "Add a line" link at the bottom becomes an "Add Line" button
 * above the grid (see list_add_button.xml). Grids that define their own label
 * with <control><create string="..."/></control> keep it.
 */
patch(ListRenderer.prototype, {
    setup() {
        super.setup(...arguments);
        if (!this.props.archInfo.creates.length) {
            // Not just "Add": web client terms are shared by all modules, and they
            // disagree on that one ("Tambah" / "Tambahkan")
            this.creates = [{ type: "create", string: _t("Add Line") }];
        }
    },
});
