from django.contrib import admin
from django.contrib.auth import get_user_model
from django.test import RequestFactory, SimpleTestCase
from django.urls import reverse

from .forms import EmployeeSalaryForm, EmployeeUpdateForm
from .models import Employees
from .views import (
    department_delete,
    department_update,
    employee_delete,
    employee_salary_update,
    employee_update,
)


class AccountManagementAdminTests(SimpleTestCase):
    def test_user_model_is_registered_with_django_admin(self):
        self.assertTrue(admin.site.is_registered(get_user_model()))

    def test_user_management_route_is_available(self):
        self.assertEqual(
            reverse('admin:auth_user_changelist'),
            '/admin/auth/user/',
        )


class EmployeeChangeFormTests(SimpleTestCase):
    def test_salary_must_be_nonnegative(self):
        form = EmployeeSalaryForm(data={'salary': '-0.01'})

        self.assertFalse(form.is_valid())
        self.assertIn('salary', form.errors)

    def test_edit_form_preserves_uncommon_existing_choices(self):
        employee = Employees(
            employee_name='Test Employee',
            gender='Non-binary',
            employee_status='On leave',
        )
        form = EmployeeUpdateForm(instance=employee)

        self.assertIn('Non-binary', dict(form.fields['gender'].choices))
        self.assertIn('On leave', dict(form.fields['employee_status'].choices))


class EmployeeChangeAccessTests(SimpleTestCase):
    def test_employee_mutations_are_staff_only(self):
        request = RequestFactory().get('/employees/1/edit/')
        request.user = type(
            'RegularUser',
            (),
            {
                'is_authenticated': True,
                'is_active': True,
                'is_staff': False,
            },
        )()

        for view in (employee_update, employee_salary_update, employee_delete):
            with self.subTest(view=view.__name__):
                response = view(request, employee_id=1)

                self.assertEqual(response.status_code, 302)
                self.assertTrue(
                    response['Location'].startswith('/accounts/login/'),
                )


class DepartmentChangeAccessTests(SimpleTestCase):
    def test_department_mutations_are_staff_only(self):
        request = RequestFactory().get('/departments/1/edit/')
        request.user = type(
            'RegularUser',
            (),
            {
                'is_authenticated': True,
                'is_active': True,
                'is_staff': False,
            },
        )()

        for view in (department_update, department_delete):
            with self.subTest(view=view.__name__):
                response = view(request, department_id=1)

                self.assertEqual(response.status_code, 302)
                self.assertTrue(
                    response['Location'].startswith('/accounts/login/'),
                )
