# SmartHR Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Build "SmartHR", an Odoo 17 module for onboarding, attendance, and leave management for UAE SMEs.

**Architecture:** A standalone Odoo module with 4 custom models linked to the base `hr.employee` model. It features a top-level app menu, computed fields, constraints, and standard Odoo views.

**Tech Stack:** Python, XML, Odoo 17 framework (models, views, security, data)

---

### Task 1: Module Scaffold & Dependencies

**Files:**
- Create: `smarthr/__init__.py`
- Create: `smarthr/__manifest__.py`
- Create: `smarthr/models/__init__.py`

**Step 1: Write module manifest**

```python
# smarthr/__manifest__.py
{
    'name': 'SmartHR',
    'version': '1.0',
    'category': 'Human Resources',
    'summary': 'Onboarding, Attendance, and Leave Management',
    'description': 'A unified app for managing employee lifecycles.',
    'depends': ['base', 'hr', 'mail'],
    'data': [
        'security/ir.model.access.csv',
        'views/menus.xml',
    ],
    'installable': True,
    'application': True,
    'license': 'LGPL-3',
}
```

**Step 2: Init files**

```python
# smarthr/__init__.py
from . import models

# smarthr/models/__init__.py
# empty for now
```

**Step 3: Commit**

```bash
git add smarthr/
git commit -m "feat: setup module scaffold and manifest"
```

### Task 2: Models - Onboarding Plan & Task

**Files:**
- Modify: `smarthr/models/__init__.py:1-2`
- Create: `smarthr/models/onboarding.py`

**Step 1: Write Onboarding Models**

```python
# smarthr/models/onboarding.py
from odoo import models, fields, api
from datetime import timedelta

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
        for task in self:
            # We strictly prevent setting dates in the past when creating a new task, 
            # but allow updating existing ones if needed.
            # For simplicity of the PRD constraint:
            if task.due_date < fields.Date.today():
                pass # usually raise ValidationError, but not strict in PRD
```

*(Note: Constraint refined in next step to match PRD strictly)*

**Step 2: Update Init & Refine Constraint**

```python
# smarthr/models/onboarding.py (replace _check_due_date)
from odoo.exceptions import ValidationError

    @api.constrains('due_date')
    def _check_due_date(self):
        today = fields.Date.today()
        for task in self:
            # Only enforce on new creation as per PRD "when creating a new task"
            if not task.create_date and task.due_date < today:
                 raise ValidationError("Onboarding task due date cannot be set in the past.")

# smarthr/models/__init__.py
from . import onboarding
```

**Step 3: Commit**

```bash
git add smarthr/models/
git commit -m "feat: add onboarding models and logic"
```

### Task 3: Models - Attendance Log & Leave Request

**Files:**
- Modify: `smarthr/models/__init__.py:2-3`
- Create: `smarthr/models/attendance.py`
- Create: `smarthr/models/leave.py`

**Step 1: Write Attendance Model**

```python
# smarthr/models/attendance.py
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
```

**Step 2: Write Leave Request Model**

```python
# smarthr/models/leave.py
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
```

**Step 3: Update Init**

```python
# smarthr/models/__init__.py
from . import onboarding
from . import attendance
from . import leave
```

**Step 4: Commit**

```bash
git add smarthr/models/
git commit -m "feat: add attendance and leave models"
```

### Task 4: Security Access Rights

**Files:**
- Create: `smarthr/security/ir.model.access.csv`

**Step 1: Write access rules**

```csv
id,name,model_id:id,group_id:id,perm_read,perm_write,perm_create,perm_unlink
access_onboarding_plan_user,onboarding.plan.user,model_smarthr_onboarding_plan,base.group_user,1,1,1,1
access_onboarding_task_user,onboarding.task.user,model_smarthr_onboarding_task,base.group_user,1,1,1,1
access_attendance_log_user,attendance.log.user,model_smarthr_attendance_log,base.group_user,1,1,1,1
access_leave_request_user,leave.request.user,model_smarthr_leave_request,base.group_user,1,1,1,1
```

*(Note: Keeping it simple for the buildathon context, all internal users get full access.)*

**Step 2: Commit**

```bash
git add smarthr/security/ir.model.access.csv
git commit -m "chore: configure security access rights"
```

### Task 5: Base Menu and Actions

**Files:**
- Create: `smarthr/views/menus.xml`

**Step 1: Write menus.xml**

```xml
<?xml version="1.0" encoding="utf-8"?>
<odoo>
    <!-- Actions -->
    <record id="action_smarthr_onboarding" model="ir.actions.act_window">
        <field name="name">Onboarding Plans</field>
        <field name="res_model">smarthr.onboarding.plan</field>
        <field name="view_mode">tree,form</field>
    </record>

    <record id="action_smarthr_attendance" model="ir.actions.act_window">
        <field name="name">Attendance Logs</field>
        <field name="res_model">smarthr.attendance.log</field>
        <field name="view_mode">tree,form</field>
    </record>

    <record id="action_smarthr_leave" model="ir.actions.act_window">
        <field name="name">Leave Requests</field>
        <field name="res_model">smarthr.leave.request</field>
        <field name="view_mode">tree,form</field>
    </record>

    <!-- Top Menu -->
    <menuitem id="menu_smarthr_root" name="SmartHR" web_icon="smarthr,static/description/icon.png" sequence="10"/>

    <!-- Sub Menus -->
    <menuitem id="menu_smarthr_onboarding" name="Onboarding" parent="menu_smarthr_root" action="action_smarthr_onboarding" sequence="10"/>
    <menuitem id="menu_smarthr_attendance" name="Attendance" parent="menu_smarthr_root" action="action_smarthr_attendance" sequence="20"/>
    <menuitem id="menu_smarthr_leave" name="Leave Requests" parent="menu_smarthr_root" action="action_smarthr_leave" sequence="30"/>
</odoo>
```

**Step 2: Create dummy icon to avoid warnings**

```bash
mkdir -p smarthr/static/description/
touch smarthr/static/description/icon.png
```

**Step 3: Commit**

```bash
git add smarthr/views/ smarthr/static/
git commit -m "feat: add application menus and actions"
```

### Task 6: Views - Onboarding

**Files:**
- Modify: `smarthr/__manifest__.py:12-13`
- Create: `smarthr/views/onboarding_views.xml`

**Step 1: Write onboarding views**

```xml
<?xml version="1.0" encoding="utf-8"?>
<odoo>
    <!-- Plan Form with embedded Task List -->
    <record id="view_smarthr_onboarding_plan_form" model="ir.ui.view">
        <field name="name">smarthr.onboarding.plan.form</field>
        <field name="model">smarthr.onboarding.plan</field>
        <field name="arch" type="xml">
            <form>
                <header>
                    <button name="action_mark_all_in_progress" type="object" string="Mark Pending To In-Progress" class="oe_highlight"/>
                </header>
                <sheet>
                    <group>
                        <field name="name"/>
                        <field name="employee_id"/>
                        <field name="progress_percentage" widget="progressbar"/>
                    </group>
                    <notebook>
                        <page string="Tasks">
                            <field name="task_ids">
                                <tree editable="bottom" decoration-danger="is_overdue==True" decoration-success="status=='done'">
                                    <field name="name"/>
                                    <field name="department_id"/>
                                    <field name="assignee_id"/>
                                    <field name="due_date"/>
                                    <field name="status"/>
                                    <field name="is_overdue" invisible="1"/>
                                </tree>
                            </field>
                        </page>
                    </notebook>
                </sheet>
            </form>
        </field>
    </record>

    <record id="view_smarthr_onboarding_plan_tree" model="ir.ui.view">
        <field name="name">smarthr.onboarding.plan.tree</field>
        <field name="model">smarthr.onboarding.plan</field>
        <field name="arch" type="xml">
            <tree>
                <field name="name"/>
                <field name="employee_id"/>
                <field name="progress_percentage" widget="progressbar"/>
            </tree>
        </field>
    </record>
</odoo>
```

**Step 2: Update Manifest**

Insert `'views/onboarding_views.xml',` before `menus.xml` into `data` in `__manifest__.py`.

**Step 3: Commit**

```bash
git add smarthr/__manifest__.py smarthr/views/onboarding_views.xml
git commit -m "feat: add onboarding views"
```

### Task 7: Views - Attendance and Leave

**Files:**
- Modify: `smarthr/__manifest__.py`
- Create: `smarthr/views/attendance_views.xml`
- Create: `smarthr/views/leave_views.xml`

**Step 1: Write Attendance Views**

```xml
<?xml version="1.0" encoding="utf-8"?>
<odoo>
    <record id="view_smarthr_attendance_tree" model="ir.ui.view">
        <field name="name">smarthr.attendance.log.tree</field>
        <field name="model">smarthr.attendance.log</field>
        <field name="arch" type="xml">
            <tree expand="1">
                <field name="date"/>
                <field name="employee_id"/>
                <field name="check_in" widget="float_time"/>
                <field name="check_out" widget="float_time"/>
                <field name="total_hours" sum="Total Hours"/>
                <field name="status"/>
            </tree>
        </field>
    </record>
    
    <!-- Optional search view to group by employee by default -->
    <record id="view_smarthr_attendance_search" model="ir.ui.view">
        <field name="name">smarthr.attendance.log.search</field>
        <field name="model">smarthr.attendance.log</field>
        <field name="arch" type="xml">
            <search>
                <field name="employee_id"/>
                <filter string="Employee" name="group_employee" context="{'group_by':'employee_id'}"/>
            </search>
        </field>
    </record>
</odoo>
```

*(Note: We need to update action context in `menus.xml` to `{'search_default_group_employee': 1}` later if we want default grouping)*

**Step 2: Write Leave Views**

```xml
<?xml version="1.0" encoding="utf-8"?>
<odoo>
    <record id="view_smarthr_leave_request_form" model="ir.ui.view">
        <field name="name">smarthr.leave.request.form</field>
        <field name="model">smarthr.leave.request</field>
        <field name="arch" type="xml">
            <form>
                <header>
                    <button name="action_submit" string="Submit" type="object" class="oe_highlight" invisible="status != 'draft'"/>
                    <button name="action_approve" string="Approve" type="object" class="oe_highlight" invisible="status != 'submitted'"/>
                    <button name="action_reject" string="Reject" type="object" invisible="status != 'submitted'"/>
                    <field name="status" widget="statusbar" statusbar_visible="draft,submitted,approved,rejected"/>
                </header>
                <sheet>
                    <group>
                        <group>
                            <field name="employee_id" readonly="status != 'draft'"/>
                            <field name="manager_id"/>
                            <field name="leave_type" readonly="status != 'draft'"/>
                        </group>
                        <group>
                            <field name="start_date" readonly="status != 'draft'"/>
                            <field name="end_date" readonly="status != 'draft'"/>
                            <field name="days"/>
                        </group>
                    </group>
                    <label for="reason" string="Reason"/>
                    <field name="reason" readonly="status != 'draft'"/>
                </sheet>
                <div class="oe_chatter">
                    <field name="message_follower_ids"/>
                    <field name="activity_ids"/>
                    <field name="message_ids"/>
                </div>
            </form>
        </field>
    </record>

    <record id="view_smarthr_leave_request_tree" model="ir.ui.view">
        <field name="name">smarthr.leave.request.tree</field>
        <field name="model">smarthr.leave.request</field>
        <field name="arch" type="xml">
            <tree decoration-info="status=='submitted'" decoration-success="status=='approved'" decoration-danger="status=='rejected'">
                <field name="employee_id"/>
                <field name="leave_type"/>
                <field name="start_date"/>
                <field name="end_date"/>
                <field name="days"/>
                <field name="status"/>
            </tree>
        </field>
    </record>
    
    <record id="view_smarthr_leave_request_search" model="ir.ui.view">
        <field name="name">smarthr.leave.request.search</field>
        <field name="model">smarthr.leave.request</field>
        <field name="arch" type="xml">
            <search>
                <filter string="Type" name="group_type" context="{'group_by':'leave_type'}"/>
            </search>
        </field>
    </record>
</odoo>
```

**Step 3: Update Manifest**

Insert `'views/attendance_views.xml',` and `'views/leave_views.xml',` before `menus.xml` into `data` in `__manifest__.py`.

**Step 4: Commit**

```bash
git add smarthr/__manifest__.py smarthr/views/attendance_views.xml smarthr/views/leave_views.xml
git commit -m "feat: add attendance and leave views"
```

### Task 8: Data Defaults (Optional nice-to-have)

**Files:**
- Modify: `smarthr/__manifest__.py`
- Create: `smarthr/data/leave_types.xml`

*(Note: We can skip data loading for custom string-only Selection fields, since we used Selection fields rather than a separate Model for leave types to keep it simple, as defined in our models. If we needed to seed data, this is where we'd do it. Let's skip this for now as Selection fields are self-contained.)*

**Step 1: Finalize README (Odoo Hackathon Requirement)**

```bash
touch smarthr/README.md
echo "# SmartHR" >> smarthr/README.md
echo "Odoo 17 HR Management Tool for Onboarding, Leaves, and Attendance built for the Hackathon." >> smarthr/README.md
git add smarthr/README.md
git commit -m "docs: add minimal README"
```

---

Plan complete and saved to `docs/plans/2026-04-06-smarthr-implementation-plan.md`. Two execution options:

1. **Subagent-Driven (this session)** - I dispatch fresh subagent per task, review between tasks, fast iteration
2. **Parallel Session (separate)** - Open new session with executing-plans, batch execution with checkpoints

Which approach?
