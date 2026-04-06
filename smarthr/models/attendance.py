from odoo import models, fields, api

class AttendanceLog(models.Model):
    _name = 'smarthr.attendance.log'
    _description = 'Attendance Log'

    name = fields.Char(string='Reference', compute='_compute_name', store=True)
    employee_id = fields.Many2one('hr.employee', string='Employee', required=True)
    date = fields.Date(string='Date', required=True, default=fields.Date.context_today)
    check_in = fields.Datetime(string='Check In')
    check_out = fields.Datetime(string='Check Out')
    status = fields.Selection([
        ('present', 'Present'),
        ('absent', 'Absent'),
        ('late', 'Late'),
        ('half_day', 'Half Day')
    ], string='Status', required=True, default='present')
    hours_worked = fields.Float(string='Hours Worked', compute='_compute_hours_worked', store=True)

    _sql_constraints = [
        ('unique_employee_date', 'unique(employee_id, date)', 'An attendance log already exists for this employee on this date!')
    ]

    @api.depends('employee_id', 'date')
    def _compute_name(self):
        for log in self:
            if log.employee_id and log.date:
                log.name = f"{log.employee_id.name} - {log.date}"
            else:
                log.name = "New Attendance"

    @api.depends('check_in', 'check_out')
    def _compute_hours_worked(self):
        for log in self:
            if log.check_in and log.check_out:
                tdelta = log.check_out - log.check_in
                log.hours_worked = tdelta.total_seconds() / 3600.0
            else:
                log.hours_worked = 0.0
