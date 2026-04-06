# SmartHR Odoo Module Design

## Overview
SmartHR is an Odoo 17 addon for UAE-based SMEs to manage onboarding, attendance, and leave requests. It centralizes HR workflows utilizing the native `hr.employee` models alongside custom connected models.

## Architecture & Data Flow

### 1. Onboarding Management
- **Model `smarthr.onboarding.plan`**:
  - Links to `hr.employee` via `Many2one`.
  - Holds multiple `smarthr.onboarding.task` records via `One2many`.
  - Computes `progress_percentage`.
- **Model `smarthr.onboarding.task`**:
  - Contains fields: Name, Department, Assignee, Due Date, Status (Pending, In Progress, Done).
  - Computed overdue flag if `Due Date < Today() + 2`.

### 2. Leave Management
- **Model `smarthr.leave.request`**:
  - Links applicant and approving manager to `hr.employee`.
  - Transitions through Draft -> Submitted -> Approved/Rejected.
  - Includes a Python `@api.constrains` block to prevent date overlap for approved leaves.
  - Inherits `mail.thread` and `mail.activity.mixin` for chatter and notifications.

### 3. Attendance Logging
- **Model `smarthr.attendance.log`**:
  - Logs daily check-ins/check-outs for employees.
  - Computes total hours worked.
  - PostgreSQL `_sql_constraints` prevent duplicate logs per employee per date.

## Presentation Layer (Odoo 17)

- **Dedicated App Menu**: A new top-level "SmartHR" icon groups the models for a clean presentation. 
- **Views**:
  - Form & list views for each model.
  - Uses `widget="progressbar"` for onboarding completeness.
  - Uses `decoration-danger` and `decoration-success` for overdue/completed tasks.
  - `statusbar` widget for visual leave request approval flow.
- **Actions**:
  - "Mark All Pending Tasks as In Progress" on the plan view.
  - "Submit", "Approve", "Reject" action buttons on leave requests.

## Implementation Plan Handoff
Moving forward to the implementation phase utilizing the `writing-plans` workflow.
