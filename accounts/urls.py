from django.urls import path

from . import analytics, views
from .forms import AcademicGroupForm, CourseForm, DepartmentForm
from .models import AcademicGroup, Course, Department


def section_routes(prefix, key, title, model, form, *, department=False, description=False):
    section = {
        'title': title,
        'key': key,
        'search_field': 'title' if model is Course else 'name',
        'list_url': f'{key}_list',
        'create_url': f'{key}_create',
        'update_url': f'{key}_update',
        'delete_url': f'{key}_delete',
        'department': department,
        'description': description,
        'cascade': model is Department,
    }
    settings = {'model': model, 'section': section}
    return [
        path(f'{prefix}/', views.RecordList.as_view(**settings), name=section['list_url']),
        path(f'{prefix}/add/', views.RecordCreate.as_view(**settings, form_class=form), name=section['create_url']),
        path(f'{prefix}/<int:pk>/edit/', views.RecordUpdate.as_view(**settings, form_class=form), name=section['update_url']),
        path(f'{prefix}/<int:pk>/delete/', views.RecordDelete.as_view(**settings), name=section['delete_url']),
    ]


urlpatterns = [
    path('', views.index, name='index'),
    path('workspace/', views.workspace, name='workspace'),
    path('profile/', views.profile, name='profile'),
    path('analytics/', analytics.dashboard, name='analytics_overview'),
    path('analytics/departments/', analytics.dashboard, {'section': 'departments'}, name='analytics_departments'),
    path('analytics/courses/', analytics.dashboard, {'section': 'courses'}, name='analytics_courses'),
    *section_routes('departments', 'department', 'Факультеты', Department, DepartmentForm),
    *section_routes('groups', 'academic_group', 'Учебные группы', AcademicGroup, AcademicGroupForm, department=True),
    *section_routes('courses', 'course', 'Курсы', Course, CourseForm, department=True, description=True),
]
