from django import forms

from .models import Departments, Employees


class DepartmentCreateForm(forms.ModelForm):
    class Meta:
        model = Departments
        fields = (
            'department_name',
            'location',
            'department_head',
        )


class EmployeeCreateForm(forms.ModelForm):
    gender = forms.ChoiceField(
        choices=(
            ('', 'Select gender'),
            ('Female', 'Female'),
            ('Male', 'Male'),
            ('Other', 'Other'),
        ),
        required=False,
    )
    employee_status = forms.ChoiceField(
        choices=(
            ('Active', 'Active'),
            ('Inactive', 'Inactive'),
        ),
        initial='Active',
    )
    salary = forms.DecimalField(
        decimal_places=2,
        max_digits=10,
        min_value=0,
        required=False,
    )

    class Meta:
        model = Employees
        fields = (
            'employee_name',
            'email',
            'phone',
            'gender',
            'job_title',
            'salary',
            'hire_date',
            'department',
            'employee_status',
        )
        widgets = {
            'phone': forms.TextInput(attrs={'type': 'tel'}),
            'hire_date': forms.DateInput(attrs={'type': 'date'}),
            'department': forms.Select(),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['department'].queryset = Departments.objects.order_by(
            'department_name',
        )


class EmployeeUpdateForm(EmployeeCreateForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field_name in ('gender', 'employee_status'):
            value = getattr(self.instance, field_name)
            choices = self.fields[field_name].choices
            if value and value not in dict(choices):
                self.fields[field_name].choices = (*choices, (value, value))


class EmployeeSalaryForm(forms.ModelForm):
    salary = forms.DecimalField(
        decimal_places=2,
        max_digits=10,
        min_value=0,
        widget=forms.NumberInput(attrs={'step': '0.01', 'min': '0'}),
    )

    class Meta:
        model = Employees
        fields = ('salary',)


class EmployeeFilterForm(forms.Form):
    q = forms.CharField(
        label='Employee name',
        max_length=100,
        required=False,
        widget=forms.TextInput(
            attrs={
                'type': 'search',
                'placeholder': 'Search by name...',
                'autocomplete': 'off',
            },
        ),
    )
    department = forms.ModelChoiceField(
        label='Department',
        queryset=Departments.objects.none(),
        required=False,
    )
    status = forms.ChoiceField(
        label='Status',
        choices=(
            ('', 'All statuses'),
            ('Active', 'Active'),
            ('Inactive', 'Inactive'),
        ),
        required=False,
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['department'].queryset = Departments.objects.order_by(
            'department_name',
        )
