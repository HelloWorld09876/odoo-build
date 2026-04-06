from odoo import models, fields, api
from odoo.exceptions import ValidationError

class SmartHRLeaveRequest(models.Model):
    _name = 'smarthr.leave.request'
    _description = 'Leave Request'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    employee_id = fields.Many2one('hr.employee', string='Employee', required=True, tracking=True)
    leave_type = fields.Selection([
        ('annual', 'Annual'),
        ('sick', 'Sick'),
        ('unpaid', 'Unpaid'),
        ('emergency', 'Emergency')
    ], string='Type', required=True, tracking=True)
    start_date = fields.Date(string='Start Date', required=True, tracking=True)
    end_date = fields.Date(string='End Date', required=True, tracking=True)
    days = fields.Integer(string='Days', compute='_compute_days')
    reason = fields.Text(string='Reason')
    manager_id = fields.Many2one('hr.employee', string='Approving Manager')
    status = fields.Selection([
        ('draft', 'Draft'),
        ('submitted', 'Submitted'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected')
    ], string='Status', default='draft', tracking=True)

    @api.depends('start_date', 'end_date')
    def _compute_days(self):
        for request in self:
            if request.start_date and request.end_date:
                delta = request.end_date - request.start_date
                request.days = delta.days + 1
            else:
                request.days = 0

    @api.constrains('start_date', 'end_date')
    def _check_dates(self):
        for req in self:
            if req.start_date and req.end_date and req.end_date < req.start_date:
                raise ValidationError("Leave end date cannot be earlier than start date.")

    @api.constrains('start_date', 'end_date', 'employee_id')
    def _check_overlap(self):
        for req in self:
            if req.start_date and req.end_date and req.employee_id:
                # Find overlapping approved leaves
                domain = [
                    ('employee_id', '=', req.employee_id.id),
                    ('status', '=', 'approved'),
                    ('id', '!=', req.id),
                    ('start_date', '<=', req.end_date),
                    ('end_date', '>=', req.start_date),
                ]
                count = self.search_count(domain)
                if count > 0:
                    raise ValidationError("You cannot submit a leave request that overlaps with an already approved leave.")

    def action_submit(self):
        for req in self:
            req.status = 'submitted'
            if req.manager_id and req.manager_id.user_id:
                req.activity_schedule(
                    'mail.mail_activity_data_todo',
                    user_id=req.manager_id.user_id.id,
                    summary='Leave Request Approval Needed'
                )

    def action_approve(self):
        self.write({'status': 'approved'})

    def action_reject(self):
        self.write({'status': 'rejected'})
