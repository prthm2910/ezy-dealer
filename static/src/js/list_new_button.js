/** @odoo-module */

import { ListController } from "@web/views/list/list_controller";
import { patch } from "@web/core/utils/patch";
import { FormViewDialog } from "@web/views/view_dialogs/form_view_dialog";

patch(ListController.prototype, {
    onAdd() {
        const resModel = this.model && this.model.root && this.model.root.resModel;
        if (resModel && resModel.startsWith("ezy.dealer.")) {
            this.dialog.add(FormViewDialog, {
                resModel: resModel,
                title: this.env._t("New"),
                onRecordSaved: () => {
                    if (this.model && this.model.root) {
                        this.model.root.load();
                    }
                },
            });
        } else {
            return super.onAdd(...arguments);
        }
    },
});
