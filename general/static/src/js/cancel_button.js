/** @odoo-module **/

import { FormController } from "@web/views/form/form_controller";
import { patch } from "@web/core/utils/patch";

/**
 * The standard "Cancel" button calls the server method `action_discard_edit`.
 * Odoo saves the form before running any server method, so Cancel used to
 * store the very changes the user wanted to drop. Discard them instead.
 */
patch(FormController.prototype, {
    async beforeExecuteActionButton(clickParams) {
        if (clickParams.name !== "action_discard_edit") {
            return super.beforeExecuteActionButton(...arguments);
        }
        const record = this.model.root;
        await record.discard();
        if (record.isNew) {
            // Nothing exists on the server yet: just leave the form
            this.env.config.historyBack();
            return false;
        }
        return true;
    },
});
