from odoo import models, fields, api, _


class ProjectTask(models.Model):
    _inherit = 'project.task'

    ticket_count = fields.Integer(
        compute='_compute_ticket_count',
    )

    def _compute_ticket_count(self):
        for task in self:
            ticket = self.env['helpdesk.ticket'].search([('x_task_id','=',task.id)],limit=1)
            task.ticket_count = len(ticket)

    def action_view_ticket(self):
        self.ensure_one()
        ticket = self.env['helpdesk.ticket'].search([('x_task_id','=',self.id)],limit=1)
        return {
            'type': 'ir.actions.act_window',
            'name': _('Ticket'),
            'res_model': 'helpdesk.ticket',
            'view_mode': 'form',
            'res_id': ticket.id,
        }