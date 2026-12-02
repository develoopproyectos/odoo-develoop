
from odoo import fields, models


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    absence_reminder_days = fields.Integer(
        string="Antelación del recordatorio",
        default=5,
        config_parameter="absence_reminder.days",
    )

    notify_recipient_department_id = fields.Many2one(
        comodel_name="hr.department",
        string="Departamento destinatario",
        config_parameter="notify_recipient.department_id",
    )

    additional_recipients_employees_ids = fields.Many2many(
        comodel_name="hr.employee",
        string="Destinatarios adicionales",
        domain="[('active', '=', True)]",
    )

    def get_values(self):
        res = super().get_values()

        param = self.env["ir.config_parameter"].sudo()
        employee_ids = param.get_param("notify_recipient.employee_ids", "")

        res.update({
            "additional_recipients_employees_ids": [
                (6, 0, [
                    int(employee_id)
                    for employee_id in employee_ids.split(",")
                    if employee_id.isdigit()
                ])
            ],
        })
        return res

    def set_values(self):
        super().set_values()

        param = self.env["ir.config_parameter"].sudo()
        param.set_param(
            "notify_recipient.employee_ids",
            ",".join(map(str, self.additional_recipients_employees_ids.ids)),
        )
