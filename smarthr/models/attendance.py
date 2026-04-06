from odoo import models, fields, api

class SmartHRAttendanceLog(models.Model):
    _name = 'smarthr.attendance.log'
    _description = 'Attendance Log'

    employee_id = fields.Many2one('hr.employee', string='Employee', required=True)
    date = fields.Date(string='Date', required=True, default=fields.Date.context_today)
    check_in = fields.Float(string='Check In Time')
    check_out = fields.Float(string='Check Out Time')
    status = fields.Selection([
        ('present', 'Present'),
        ('absent', 'Absent'),
        ('late', 'Late'),
        ('half_day', 'Half Day')
    ], string='Status', required=True, default='present')
    total_hours = fields.Float(string='Total Hours', compute='_compute_hours')

    _sql_constraints = [
        ('unique_employee_date', 'unique(employee_id, date)', 'No two attendance logs allowed for the same employee on the same date!')
    ]

    @api.depends('check_in', 'check_out')
    def _compute_hours(self):
        for log in self:
            if log.check_in and log.check_out:
                log.total_hours = log.check_out - log.check_in
            else:
                log.total_hours = 0.0
