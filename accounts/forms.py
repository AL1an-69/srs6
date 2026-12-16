from django import forms

from .models import AcademicGroup, Course, Department


class DepartmentForm(forms.ModelForm):
    class Meta:
        model = Department
        fields = ['name']
        labels = {'name': 'Название факультета'}
        widgets = {'name': forms.TextInput(attrs={'class': 'form-control'})}


class AcademicGroupForm(forms.ModelForm):
    class Meta:
        model = AcademicGroup
        fields = ['name', 'department']
        labels = {'name': 'Название группы', 'department': 'Факультет'}
        widgets = {
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'department': forms.Select(attrs={'class': 'form-select'}),
        }


class CourseForm(forms.ModelForm):
    class Meta:
        model = Course
        fields = ['title', 'department', 'description']
        labels = {'title': 'Название курса', 'department': 'Факультет', 'description': 'Описание'}
        widgets = {
            'title': forms.TextInput(attrs={'class': 'form-control'}),
            'department': forms.Select(attrs={'class': 'form-select'}),
            'description': forms.Textarea(attrs={'class': 'form-control', 'rows': 3}),
        }
