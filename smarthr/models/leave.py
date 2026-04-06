from odoo import models, fields, api, _
from odoo.exceptions import ValidationError

class LeaveRequest(models.Model):
    _name = 'smarthr.leave.request'
    _description = 'Leave Request'
    _inherit = ['mail.thread']

    name = fields.Char(string='Reference', default='New', required=True, copy=False)
    employee_id = fields.Many2one('hr.employee', string='Employee', required=True, tracking=True)
    leave_type = fields.Selection([
        ('annual', 'Annual Leave'),
        ('sick', 'Sick Leave'),
        ('unpaid', 'Unpaid Leave'),
        ('emergency', 'Emergency Leave')
    ], string='Leave Type', required=True, tracking=True)
    date_from = fields.Date(string='Start Date', required=True, tracking=True)
    date_to = fields.Date(string='End Date', required=True, tracking=True)
    num_days = fields.Integer(string='Duration (Days)', compute='_compute_num_days', store=True)
    reason = fields.Text(string='Reason')
    state = fields.Selection([
        ('draft', 'Draft'),
        ('submitted', 'Submitted'),
        ('approved', 'Approved'),
        ('rejected', 'Rejected')
    ], string='Status', default='draft', required=True, tracking=True)
    approver_id = fields.Many2one('res.users', string='Approver', tracking=True)

    @api.depends('date_from', 'date_to')
    def _compute_num_days(self):
        for req in self:
            if req.date_from and req.date_to:
                delta = req.date_to - req.date_from
                req.num_days = delta.days + 1
            else:
                req.num_days = 0

    @api.constrains('date_from', 'date_to')
    def _check_dates(self):
        for req in self:
            if req.date_from and req.date_to and req.date_from > req.date_to:
                raise ValidationError(_('The End Date must be strictly after the Start Date.'))

    @api.constrains('date_from', 'date_to', 'employee_id', 'state')
    def _check_overlap(self):
        for req in self:
            if req.date_from and req.date_to and req.employee_id:
                # Find overlapping approved leaves
                domain = [
                    ('employee_id', '=', req.employee_id.id),
                    ('state', '=', 'approved'),
                    ('id', '!=', req.id),
                    ('date_from', '<=', req.date_to),
                    ('date_to', '>=', req.date_from),
                ]
                count = self.search_count(domain)
                if count > 0:
                    raise ValidationError(_("You cannot have overlapping approved leaves for the same employee."))

    def action_submit(self):
        self.ensure_one()
        self.state = 'submitted'
        if self.approver_id:
            self.activity_schedule(
                'mail.mail_activity_data_todo',
                user_id=self.approver_id.id,
                summary=_('Leave Request Approval Needed')
            )

    def action_approve(self):
        self.ensure_one()
        self.state = 'approved'
        self.message_post(body=_("Leave request has been approved."))

    def action_reject(self):
        self.ensure_one()
        self.state = 'rejected'
        self.message_post(body=_("Leave request has been rejected."))
