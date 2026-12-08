from django.contrib.auth import views as auth_views
from django.urls import path

from . import views

app_name = 'employees'

urlpatterns = [
    path(
        'accounts/login/',
        auth_views.LoginView.as_view(
            template_name='employees/login.html',
            redirect_authenticated_user=True,
        ),
        name='login',
    ),
    path(
        'accounts/logout/',
        auth_views.LogoutView.as_view(next_page='employees:login'),
        name='logout',
    ),
    path('', views.dashboard, name='dashboard'),
    path('employees/', views.employee_list, name='employee-list'),
    path('employees/export.csv', views.employee_csv_export, name='employee-csv'),
    path('employees/new/', views.employee_create, name='employee-create'),
    path(
        'employees/<int:employee_id>/edit/',
        views.employee_update,
        name='employee-edit',
    ),
    path(
        'employees/<int:employee_id>/salary/',
        views.employee_salary_update,
        name='employee-salary-update',
    ),
    path(
        'employees/<int:employee_id>/delete/',
        views.employee_delete,
        name='employee-delete',
    ),
    path(
        'employees/<int:employee_id>/',
        views.employee_profile,
        name='employee-profile',
    ),
    path('departments/', views.department_list, name='department-list'),
    path('departments/new/', views.department_create, name='department-create'),
    path(
        'departments/<int:department_id>/edit/',
        views.department_update,
        name='department-edit',
    ),
    path(
        'departments/<int:department_id>/delete/',
        views.department_delete,
        name='department-delete',
    ),
    path('salaries/', views.salary_report, name='salary-report'),
    path('salaries/export.csv', views.salary_csv_export, name='salary-csv'),
    path('reports/', views.reports, name='reports'),
    path(
        'reports/departments.csv',
        views.department_report_csv_export,
        name='department-report-csv',
    ),
]
