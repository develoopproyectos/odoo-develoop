from odoo import models, fields, api, _


class HelpdeskTicket(models.Model):
    _inherit = 'helpdesk.ticket'
    
    x_task_id = fields.Many2one("project.task", string="Related Task")

    task_count = fields.Integer(string="Task Count", compute='_compute_task_count')

    @api.depends('x_task_id')
    def _compute_task_count(self):
        for ticket in self:
            ticket.task_count = 1 if ticket.x_task_id else 0

    def action_view_task(self):
        self.ensure_one()
        return {
            'type': 'ir.actions.act_window',
            'name': _('Task'),
            'res_model': 'project.task',
            'view_mode': 'form',
            'res_id': self.x_task_id.id,
        }