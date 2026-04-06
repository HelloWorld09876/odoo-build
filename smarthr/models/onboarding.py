from odoo import models, fields, api, _
from odoo.exceptions import ValidationError

class OnboardingPlan(models.Model):
    _name = 'smarthr.onboarding.plan'
    _description = 'Employee Onboarding Plan'
    _inherit = ['mail.thread', 'mail.activity.mixin']

    name = fields.Char(string='Plan Reference', required=True, copy=False, default=lambda self: _('New Plan'))
    employee_id = fields.Many2one('hr.employee', string='Employee', required=True, tracking=True)
    task_ids = fields.One2many('smarthr.onboarding.task', 'plan_id', string='Tasks')
    progress_percentage = fields.Float(string='Progress (%)', compute='_compute_progress_percentage', store=True)

    @api.depends('task_ids', 'task_ids.status')
    def _compute_progress_percentage(self):
        for plan in self:
            total_tasks = len(plan.task_ids)
            if total_tasks > 0:
                done_tasks = len(plan.task_ids.filtered(lambda t: t.status == 'done'))
                plan.progress_percentage = (done_tasks / total_tasks) * 100.0
            else:
                plan.progress_percentage = 0.0

class OnboardingTask(models.Model):
    _name = 'smarthr.onboarding.task'
    _description = 'Onboarding Task'

    name = fields.Char(string='Task Name', required=True)
    plan_id = fields.Many2one('smarthr.onboarding.plan', string='Onboarding Plan', required=True, ondelete='cascade')
    responsible_user_id = fields.Many2one('res.users', string='Responsible User')
    department_id = fields.Many2one('hr.department', string='Department')
    due_date = fields.Date(string='Due Date', required=True)
    status = fields.Selection([
        ('pending', 'Pending'),
        ('in_progress', 'In Progress'),
        ('done', 'Done')
    ], string='Status', default='pending', required=True)
    is_overdue = fields.Boolean(string='Is Overdue', compute='_compute_is_overdue')

    @api.depends('due_date', 'status')
    def _compute_is_overdue(self):
        today = fields.Date.context_today(self)
        for task in self:
            task.is_overdue = task.due_date and task.due_date < today and task.status != 'done'

    @api.constrains('due_date')
    def _check_due_date(self):
        today = fields.Date.context_today(self)
        for task in self:
            if not task.id and task.due_date and task.due_date < today:
                raise ValidationError(_("The task due date (%s) cannot be set in the past.") % task.due_date)
