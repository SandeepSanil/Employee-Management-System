from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Avg, Count, Max, Min, Prefetch, Q
from django.http import HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_http_methods

from .forms import (
    DepartmentCreateForm,
    EmployeeCreateForm,
    EmployeeFilterForm,
    EmployeeSalaryForm,
    EmployeeUpdateForm,
)
from .csv_exports import csv_response
from .models import Departments, Employees


@login_required
def dashboard(request):
    salary_summary = Employees.objects.aggregate(
        average_salary=Avg('salary'),
        highest_salary=Max('salary'),
    )
    employees = Employees.objects.select_related('department').order_by(
        '-hire_date',
        '-employee_id',
    )
    departments = Departments.objects.annotate(
        employee_count=Count('employees', distinct=True),
        average_salary=Avg('employees__salary'),
    ).order_by('department_name')

    context = {
        'total_employees': Employees.objects.count(),
        'total_departments': Departments.objects.count(),
        'active_employees': Employees.objects.filter(
            employee_status__iexact='Active',
        ).count(),
        'inactive_employees': Employees.objects.filter(
            employee_status__iexact='Inactive',
        ).count(),
        'average_salary': salary_summary['average_salary'],
        'highest_salary': salary_summary['highest_salary'],
        'recent_employees': employees[:5],
        'employees': employees,
        'departments': departments,
        'today': timezone.localdate(),
    }
    return render(request, 'employees/dashboard.html', context)


@login_required
def employee_create(request):
    if request.method == 'POST':
        form = EmployeeCreateForm(request.POST)
        if form.is_valid():
            with transaction.atomic():
                employee = form.save(commit=False)
                employee.save(force_insert=True)
                form.save_m2m()
            messages.success(
                request,
                f'{employee.employee_name} was added to the employee directory.',
            )
            return redirect('employees:dashboard')
    else:
        form = EmployeeCreateForm()

    return render(request, 'employees/employee_form.html', {'form': form})


@login_required
def employee_profile(request, employee_id):
    employee = get_object_or_404(
        Employees.objects.select_related('department'),
        employee_id=employee_id,
    )
    return render(request, 'employees/employee_profile.html', {'employee': employee})


@staff_member_required(login_url='employees:login')
@require_http_methods(['GET', 'POST'])
def employee_update(request, employee_id):
    if request.method == 'POST':
        with transaction.atomic():
            employee = get_object_or_404(
                Employees.objects.select_for_update(),
                employee_id=employee_id,
            )
            form = EmployeeUpdateForm(request.POST, instance=employee)
            if form.is_valid():
                employee = form.save()
                messages.success(
                    request,
                    f'{employee.employee_name} was updated.',
                )
                return redirect(
                    'employees:employee-profile',
                    employee_id=employee.employee_id,
                )
    else:
        employee = get_object_or_404(Employees, employee_id=employee_id)
        form = EmployeeUpdateForm(instance=employee)

    return render(
        request,
        'employees/employee_form.html',
        {
            'form': form,
            'employee': employee,
            'is_update': True,
        },
    )


@staff_member_required(login_url='employees:login')
@require_http_methods(['GET', 'POST'])
def employee_salary_update(request, employee_id):
    if request.method == 'POST':
        with transaction.atomic():
            employee = get_object_or_404(
                Employees.objects.select_for_update(),
                employee_id=employee_id,
            )
            form = EmployeeSalaryForm(request.POST, instance=employee)
            if form.is_valid():
                employee.salary = form.cleaned_data['salary']
                employee.save(update_fields=('salary',))
                messages.success(
                    request,
                    f'The salary for {employee.employee_name} was updated.',
                )
                return redirect(
                    'employees:employee-profile',
                    employee_id=employee.employee_id,
                )
    else:
        employee = get_object_or_404(Employees, employee_id=employee_id)
        form = EmployeeSalaryForm(instance=employee)

    return render(
        request,
        'employees/salary_form.html',
        {
            'form': form,
            'employee': employee,
        },
    )


@staff_member_required(login_url='employees:login')
@require_http_methods(['GET', 'POST'])
def employee_delete(request, employee_id):
    if request.method == 'POST':
        with transaction.atomic():
            employee = get_object_or_404(
                Employees.objects.select_for_update(),
                employee_id=employee_id,
            )
            employee_name = employee.employee_name
            employee.delete()
        messages.success(
            request,
            f'{employee_name} was removed from the employee directory.',
        )
        return redirect('employees:employee-list')

    employee = get_object_or_404(Employees, employee_id=employee_id)
    return render(request, 'employees/employee_delete.html', {'employee': employee})


def filtered_employee_queryset(params):
    filter_form = EmployeeFilterForm(params)
    employees = Employees.objects.select_related('department').order_by(
        'employee_name',
        'employee_id',
    )

    if filter_form.is_valid():
        name = filter_form.cleaned_data['q']
        department = filter_form.cleaned_data['department']
        status = filter_form.cleaned_data['status']

        if name:
            employees = employees.filter(employee_name__icontains=name)
        if department:
            employees = employees.filter(department=department)
        if status:
            employees = employees.filter(employee_status__iexact=status)
    else:
        employees = employees.none()

    return filter_form, employees


@login_required
def employee_list(request):
    filter_form, employees = filtered_employee_queryset(request.GET)
    page_obj = Paginator(employees, 10).get_page(request.GET.get('page'))
    pagination_params = request.GET.copy()
    pagination_params.pop('page', None)

    return render(
        request,
        'employees/employee_list.html',
        {
            'filter_form': filter_form,
            'page_obj': page_obj,
            'pagination_query': pagination_params.urlencode(),
            'export_query': pagination_params.urlencode(),
            'filters_valid': filter_form.is_valid(),
        },
    )


@login_required
def employee_csv_export(request):
    filter_form, employees = filtered_employee_queryset(request.GET)
    if not filter_form.is_valid():
        return HttpResponseBadRequest('Invalid employee filters.')

    rows = (
        (
            employee.employee_id,
            employee.employee_name,
            employee.email,
            employee.phone,
            employee.gender,
            employee.job_title,
            employee.salary,
            employee.hire_date,
            employee.department.department_name if employee.department else '',
            employee.employee_status,
        )
        for employee in employees.iterator(chunk_size=1000)
    )
    return csv_response(
        'employee-directory.csv',
        (
            'Employee ID',
            'Name',
            'Email',
            'Phone',
            'Gender',
            'Job title',
            'Salary',
            'Hire date',
            'Department',
            'Status',
        ),
        rows,
    )


@login_required
def department_list(request):
    employees = Employees.objects.order_by('employee_name')
    departments = Departments.objects.annotate(
        employee_count=Count('employees', distinct=True),
    ).prefetch_related(
        Prefetch('employees_set', queryset=employees),
    ).order_by('department_name')

    return render(
        request,
        'employees/department_list.html',
        {
            'departments': departments,
            'total_departments': Departments.objects.count(),
        },
    )


@login_required
def department_create(request):
    if request.method == 'POST':
        form = DepartmentCreateForm(request.POST)
        if form.is_valid():
            with transaction.atomic():
                department = form.save(commit=False)
                department.save(force_insert=True)
            messages.success(
                request,
                f'{department.department_name} was added to departments.',
            )
            return redirect('employees:department-list')
    else:
        form = DepartmentCreateForm()

    return render(request, 'employees/department_form.html', {'form': form})


@staff_member_required(login_url='employees:login')
@require_http_methods(['GET', 'POST'])
def department_update(request, department_id):
    if request.method == 'POST':
        with transaction.atomic():
            department = get_object_or_404(
                Departments.objects.select_for_update(),
                department_id=department_id,
            )
            form = DepartmentCreateForm(request.POST, instance=department)
            if form.is_valid():
                department = form.save()
                messages.success(
                    request,
                    f'{department.department_name} was updated.',
                )
                return redirect('employees:department-list')
    else:
        department = get_object_or_404(Departments, department_id=department_id)
        form = DepartmentCreateForm(instance=department)

    return render(
        request,
        'employees/department_form.html',
        {
            'form': form,
            'department': department,
            'is_update': True,
        },
    )


@staff_member_required(login_url='employees:login')
@require_http_methods(['GET', 'POST'])
def department_delete(request, department_id):
    if request.method == 'POST':
        with transaction.atomic():
            department = get_object_or_404(
                Departments.objects.select_for_update(),
                department_id=department_id,
            )
            employee_count = Employees.objects.filter(
                department_id=department_id,
            ).count()
            if employee_count:
                return render(
                    request,
                    'employees/department_delete.html',
                    {
                        'department': department,
                        'employee_count': employee_count,
                        'can_delete': False,
                    },
                )
            department_name = department.department_name
            department.delete()
        messages.success(
            request,
            f'{department_name} was removed from departments.',
        )
        return redirect('employees:department-list')

    department = get_object_or_404(
        Departments.objects.annotate(
            employee_count=Count('employees', distinct=True),
        ),
        department_id=department_id,
    )
    return render(
        request,
        'employees/department_delete.html',
        {
            'department': department,
            'employee_count': department.employee_count,
            'can_delete': department.employee_count == 0,
        },
    )


@login_required
def salary_report(request):
    salary_records = Employees.objects.select_related('department').order_by(
        '-salary',
        'employee_name',
    )
    salary_summary = Employees.objects.filter(salary__isnull=False).aggregate(
        average_salary=Avg('salary'),
        highest_salary=Max('salary'),
        lowest_salary=Min('salary'),
        salary_count=Count('employee_id'),
    )
    departments = Departments.objects.annotate(
        employee_count=Count('employees', distinct=True),
        salary_count=Count('employees__salary'),
        average_salary=Avg('employees__salary'),
        highest_salary=Max('employees__salary'),
        lowest_salary=Min('employees__salary'),
    ).order_by('department_name')

    return render(
        request,
        'employees/salary_report.html',
        {
            'salary_summary': salary_summary,
            'salary_records': salary_records,
            'employee_salary_count': Employees.objects.count(),
            'departments': departments,
        },
    )


@login_required
def salary_csv_export(request):
    salary_records = Employees.objects.filter(
        salary__isnull=False,
    ).select_related('department').order_by('-salary', 'employee_name')
    rows = (
        (
            employee.employee_id,
            employee.employee_name,
            employee.department.department_name if employee.department else '',
            employee.job_title,
            employee.employee_status,
            employee.salary,
        )
        for employee in salary_records.iterator(chunk_size=1000)
    )
    return csv_response(
        'salary-report.csv',
        (
            'Employee ID',
            'Name',
            'Department',
            'Job title',
            'Status',
            'Salary',
        ),
        rows,
    )


@login_required
def reports(request):
    status_counts = Employees.objects.aggregate(
        total=Count('employee_id'),
        active=Count(
            'employee_id',
            filter=Q(employee_status__iexact='Active'),
        ),
        inactive=Count(
            'employee_id',
            filter=Q(employee_status__iexact='Inactive'),
        ),
    )
    unassigned_counts = Employees.objects.filter(
        department__isnull=True,
    ).aggregate(
        total=Count('employee_id'),
        active=Count(
            'employee_id',
            filter=Q(employee_status__iexact='Active'),
        ),
        inactive=Count(
            'employee_id',
            filter=Q(employee_status__iexact='Inactive'),
        ),
    )
    departments = Departments.objects.annotate(
        employee_count=Count('employees', distinct=True),
        active_count=Count(
            'employees',
            filter=Q(employees__employee_status__iexact='Active'),
            distinct=True,
        ),
        inactive_count=Count(
            'employees',
            filter=Q(employees__employee_status__iexact='Inactive'),
            distinct=True,
        ),
    ).order_by('department_name')

    return render(
        request,
        'employees/reports.html',
        {
            'status_counts': status_counts,
            'unclassified_count': (
                status_counts['total']
                - status_counts['active']
                - status_counts['inactive']
            ),
            'departments': departments,
            'unassigned_counts': unassigned_counts,
            'active_employees': Employees.objects.filter(
                employee_status__iexact='Active',
            ).select_related('department').order_by('employee_name'),
            'inactive_employees': Employees.objects.filter(
                employee_status__iexact='Inactive',
            ).select_related('department').order_by('employee_name'),
            'unclassified_employees': Employees.objects.filter(
                Q(employee_status__isnull=True)
                | (
                    ~Q(employee_status__iexact='Active')
                    & ~Q(employee_status__iexact='Inactive')
                ),
            ).select_related('department').order_by('employee_name'),
        },
    )


@login_required
def department_report_csv_export(request):
    departments = Departments.objects.annotate(
        employee_count=Count('employees', distinct=True),
        active_count=Count(
            'employees',
            filter=Q(employees__employee_status__iexact='Active'),
            distinct=True,
        ),
        inactive_count=Count(
            'employees',
            filter=Q(employees__employee_status__iexact='Inactive'),
            distinct=True,
        ),
    ).order_by('department_name')
    unassigned = Employees.objects.filter(
        department__isnull=True,
    ).aggregate(
        employee_count=Count('employee_id'),
        active_count=Count(
            'employee_id',
            filter=Q(employee_status__iexact='Active'),
        ),
        inactive_count=Count(
            'employee_id',
            filter=Q(employee_status__iexact='Inactive'),
        ),
    )

    def report_rows():
        for department in departments.iterator(chunk_size=1000):
            yield (
                department.department_id,
                department.department_name,
                department.location,
                department.department_head,
                department.employee_count,
                department.active_count,
                department.inactive_count,
            )
        if unassigned['employee_count']:
            yield (
                '',
                'Unassigned',
                '',
                '',
                unassigned['employee_count'],
                unassigned['active_count'],
                unassigned['inactive_count'],
            )

    return csv_response(
        'department-status-report.csv',
        (
            'Department ID',
            'Department',
            'Location',
            'Department head',
            'Total employees',
            'Active employees',
            'Inactive employees',
        ),
        report_rows(),
    )
