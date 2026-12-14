import { session } from "@web/session";
import { patch } from "@web/core/utils/patch";
import { ReportTable } from "@om_report_engine/report/report_table";
import { CompareMenu, DateFilter } from "@om_report_engine/report/report_filters";

const MINUS = /^([^\d\-−]*)[-−]\s?/;
const ARABIC_DIGITS = /[٠-٩۰-۹]/g;

/** Western digits (0-9) in place of Arabic-Indic ones, as on the financial statements. */
export function westernDigits(text) {
    if (typeof text !== "string") {
        return text;
    }
    return text.replace(ARABIC_DIGITS, (d) => {
        const code = d.charCodeAt(0);
        return String(code - (code >= 0x06f0 ? 0x06f0 : 0x0660));
    });
}

/** "-1,250.00 SR" as "(1,250.00 SR)" when the company prints negatives in parentheses. */
export function negativeInParentheses(text) {
    if (typeof text !== "string" || !MINUS.test(text)) {
        return text;
    }
    return `(${text.replace(MINUS, "$1").trim()})`;
}

patch(ReportTable.prototype, {
    cell(row, column) {
        const text = super.cell(row, column);
        const value = row.values?.[column.key];
        if (typeof value === "number" && value < 0 && session.rux_negative_style === "parentheses" && this.isNumeric(column)) {
            return negativeInParentheses(text);
        }
        return text;
    },
    cellClass(row, column) {
        const classes = super.cellClass(row, column).split(" ");
        const value = row.values?.[column.key];
        if (typeof value === "number" && value < 0 && this.isNumeric(column) && session.rux_negative_style) {
            // red only when the company asked for red negatives
            const keep = classes.filter((name) => name !== "text-danger");
            if (session.rux_negative_style === "red") {
                keep.push("rux-neg-red");
            }
            return keep.join(" ");
        }
        return classes.join(" ");
    },
});

for (const Filter of [DateFilter, CompareMenu]) {
    const descriptor = Object.getOwnPropertyDescriptor(Filter.prototype, "label");
    if (descriptor && descriptor.get) {
        patch(Filter.prototype, {
            get label() {
                return westernDigits(super.label);
            },
        });
    }
}
