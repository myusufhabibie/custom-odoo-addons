/** @odoo-module */

import { Component } from "@odoo/owl";
import { registry } from "@web/core/registry";
import { standardFieldProps } from "@web/views/fields/standard_field_props";

class FlexFileField extends Component {
    static props = {
        ...standardFieldProps,
    };

    get filename() {
        return this.props.record.data[this.props.filename] || "";
    }

    get extension() {
        return this.filename.split(".").pop()?.toLowerCase() || "";
    }

    get isImage() {
        return ["jpg", "jpeg", "png", "gif", "webp"].includes(this.extension);
    }

    get isPDF() {
        return this.extension === "pdf";
    }

    get hasValue() {
        return !!this.props.value;
    }

    get url() {
        return `/web/content/${this.props.record.resModel}/${this.props.record.resId}/${this.props.name}?download=false`;
    }
}

FlexFileField.template = "jhon_custom_ui.FlexFileField";

registry.category("fields").add("flex_file", FlexFileField);