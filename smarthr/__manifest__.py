{
    'name': 'SmartHR',
    'version': '1.0',
    'category': 'Human Resources',
    'summary': 'Onboarding, Attendance, and Leave Management',
    'description': 'A unified app for managing employee lifecycles.',
    'depends': ['base', 'hr', 'mail'],
    'data': [
        'security/ir.model.access.csv',
        'views/onboarding_views.xml',
        'views/attendance_views.xml',
        'views/leave_views.xml',
        'views/menus.xml',
    ],
    'installable': True,
    'application': True,
    'license': 'LGPL-3',
}
