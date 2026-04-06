from odoo import models, fields, api
from datetime import timedelta
from odoo.exceptions import ValidationError

class SmartHROnboardingPlan(models.Model):
    _name = 'smarthr.onboarding.plan'
    _description = 'Onboarding Plan'

    name = fields.Char(string="Plan Reference", required=True, copy=False, default="New Plan")
    employee_id = fields.Many2one('hr.employee', string='Employee', required=True)
    task_ids = fields.One2many('smarthr.onboarding.task', 'plan_id', string='Tasks')
    progress_percentage = fields.Float(string='Progress', compute='_compute_progress')

    @api.depends('task_ids.status')
    def _compute_progress(self):
        for plan in self:
            if not plan.task_ids:
                plan.progress_percentage = 0.0
            else:
                total = len(plan.task_ids)
                done = len(plan.task_ids.filtered(lambda t: t.status == 'done'))
                plan.progress_percentage = (done / total) * 100

    def action_mark_all_in_progress(self):
        for plan in self:
            pending_tasks = plan.task_ids.filtered(lambda t: t.status == 'pending')
            pending_tasks.write({'status': 'in_progress'})

class SmartHROnboardingTask(models.Model):
    _name = 'smarthr.onboarding.task'
    _description = 'Onboarding Task'

    name = fields.Char(string='Task Name', required=True)
    plan_id = fields.Many2one('smarthr.onboarding.plan', string='Plan', ondelete='cascade')
    department_id = fields.Many2one('hr.department', string='Responsible Department')
    assignee_id = fields.Many2one('res.users', string='Assignee')
    due_date = fields.Date(string='Due Date', required=True)
    status = fields.Selection([
        ('pending', 'Pending'),
        ('in_progress', 'In Progress'),
        ('done', 'Done')
    ], string='Status', default='pending', required=True)
    is_overdue = fields.Boolean(string='Overdue', compute='_compute_is_overdue')

    @api.depends('due_date', 'status')
    def _compute_is_overdue(self):
        today = fields.Date.today()
        for task in self:
            if task.status != 'done' and task.due_date and task.due_date < today + timedelta(days=2):
                task.is_overdue = True
            else:
                task.is_overdue = False

    @api.constrains('due_date')
    def _check_due_date(self):
        today = fields.Date.today()
        for task in self:
            # Only enforce on new creation as per PRD "when creating a new task"
            if not task.create_date and task.due_date < today:
                 raise ValidationError("Onboarding task due date cannot be set in the past.")
