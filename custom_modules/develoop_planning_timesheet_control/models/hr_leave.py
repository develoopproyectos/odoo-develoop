from datetime import timedelta

from odoo import api, fields, models


class HrLeave(models.Model):
    _inherit = "hr.leave"

    @api.model
    def _get_absence_reminder_leaves(self):
        """Obtener ausencias aprobadas que coincidan con los próximos 7 días."""

        params = self.env["ir.config_parameter"].sudo()
        days = int(params.get_param("absence_reminder.days", 7) or 7)

        date_from = fields.Date.context_today(self)
        date_to = date_from + timedelta(days=days)

        employees = self.env["hr.employee"].search([
            ("active", "=", True),
            ("department_id.name", "ilike", "Desarrollo"),
        ])

        if not employees:
            return self.browse()

        return self.search([
            ("employee_id", "in", employees.ids),
            ("state", "=", "validate"),
            ("request_date_from", "<=", date_to),
            ("request_date_to", ">=", date_from),
        ], order="request_date_from, employee_id")


    @api.model
    def _format_absence_reminder_number(self, value):
        """Formatear números sin decimales innecesarios."""
        return f"{value:g}".replace(".", ",")

    @api.model
    def _format_absence_reminder_hour(self, hour):
        """Convertir horas decimales a formato HH:MM."""
        total_minutes = round(hour * 60)
        hours, minutes = divmod(total_minutes, 60)
        return f"{hours:02d}:{minutes:02d}"

    @api.model
    def _get_absence_reminder_rows(self, leaves=None):
        """Preparar los datos de las ausencias para la plantilla de correo."""
        if leaves is None:
            leaves = self._get_absence_reminder_leaves()

        rows = []

        for leave in leaves:
            employee = leave.employee_id

            date_from = (
                leave.request_date_from.strftime("%d/%m/%Y")
                if leave.request_date_from else ""
            )
            date_to = (
                leave.request_date_to.strftime("%d/%m/%Y")
                if leave.request_date_to else ""
            )

            if leave.request_unit_hours:
                duration = (f"{self._format_absence_reminder_number(leave.number_of_hours)} horas")

                # Cuando ambos valores son cero, Odoo utiliza el horario laboral.
                if leave.request_hour_from or leave.request_hour_to:
                    hour_from = self._format_absence_reminder_hour(leave.request_hour_from)
                    hour_to = self._format_absence_reminder_hour(leave.request_hour_to)
                    duration += f" ({hour_from} - {hour_to})"

            elif leave.request_unit_half:
                duration = (f"{self._format_absence_reminder_number(leave.number_of_days)} días")

                periods = {
                    "am": "Mañana",
                    "pm": "Tarde",
                }

                if leave.request_date_from == leave.request_date_to:
                    period = periods.get(leave.request_date_from_period)

                    if period:
                        duration += f" ({period})"
                else:
                    start_period = periods.get(leave.request_date_from_period)
                    end_period = periods.get(leave.request_date_to_period)

                    if start_period or end_period:
                        duration += (f" (Inicio: {start_period or 'Completo'}" f"; fin: {end_period or 'Completo'})")

            else:
                duration = (f"{self._format_absence_reminder_number(leave.number_of_days)} días")

            rows.append({
                "employee": employee.name,
                "department": employee.department_id.name or "",
                "date_from": date_from,
                "date_to": date_to,
                "duration": duration,
            })

        return rows


    @api.model
    def _get_notify_recipients(self):
        """Obtener los correos de los destinatarios configurados."""

        params = self.env["ir.config_parameter"].sudo()
        department_id = int(params.get_param("notify_recipient.department_id", 0) or 0)
        employee_ids_param = params.get_param("notify_recipient.employee_ids", "")

        additional_employee_ids = [
            int(employee_id)
            for employee_id in employee_ids_param.split(",")
            if employee_id.isdigit()
        ]

        employees = self.env["hr.employee"]

        # Empleados activos del departamento destinatario.
        if department_id:
            employees |= self.env["hr.employee"].search([
                ("department_id", "=", department_id),
                ("active", "=", True),
            ])

        # Empleados adicionales seleccionados en Ajustes.
        if additional_employee_ids:
            employees |= self.env["hr.employee"].browse(
                additional_employee_ids
            ).exists().filtered("active")

        # Recopilar correos y eliminar duplicados.
        emails = []
        seen_emails = set()

        for employee in employees:
            email = employee.work_email or ""
            email = " ".join(email.split()).strip()

            if email:
                email_normalized = email.lower()

                if email_normalized not in seen_emails:
                    seen_emails.add(email_normalized)
                    emails.append(email)

        return emails

    @api.model
    def _get_additional_recipients(self):
        settings = self.env["res.config.settings"].create({})

        employees = self.env["hr.employee"]

        employees |= settings.additional_recipients_employees_ids.filtered("active")

        # Obtener correos sin duplicados.
        emails = list(dict.fromkeys(
            employee.work_email.strip()
            for employee in employees
            if employee.work_email and employee.work_email.strip()
        ))

        return emails

    @api.model
    def _cron_send_absence_reminder(self):
        """Enviar el resumen diario de próximas ausencias."""

        leaves = self._get_absence_reminder_leaves()

        if not leaves:
            return

        params = self.env["ir.config_parameter"].sudo()

        days = int(params.get_param("absence_reminder.days", "5") or "5")

        target_date = fields.Date.context_today(self) + timedelta(days=days)

        rows = self._get_absence_reminder_rows(leaves)

        if not rows:
            return

        recipients = self._get_notify_recipients()

        if not recipients:
            return

        template = self.env.ref(
            "develoop_planning_timesheet_control.mail_template_absence_reminder"
        )

        template.with_context(
            absence_rows=rows,
            reminder_days=days,
            target_date=target_date.strftime("%d/%m/%Y"),
        ).send_mail(
            leaves[0].id,
            force_send=True,
            email_values={
                "email_to": ", ".join(recipients),
            },
        )
