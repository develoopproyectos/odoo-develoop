
{
    'name': 'Helpdesk Project Link Custom',
    'version': '19.0.1.0.0',
    'category': 'Services/Helpdesk',
    'summary': 'Link helpdesk tickets with project tasks',
    'depends': [
        'project_helpdesk'
    ],
    'data': [
        "views/helpdesk_ticket_views.xml",
        "views/project_task_views.xml"
    ],
    'installable': True,
    'application': False,
    'license': 'LGPL-3',
}
