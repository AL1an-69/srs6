from django.contrib.auth.decorators import login_required
from django.db.models import Count
from django.shortcuts import render
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET

from .models import AcademicGroup, Course, Department, StudentProfile

SECTIONS = (
    ('overview', 'Обзор'),
    ('departments', 'Факультеты и группы'),
    ('courses', 'Курсы и записи'),
)


def metric(label, value, note):
    return {'label': label, 'value': value, 'note': note}


def chart(title, subtitle, items, tone='blue'):
    values = list(items)
    maximum = max((value for _, value in values), default=0)
    return {
        'title': title, 'subtitle': subtitle, 'tone': tone, 'maximum': maximum,
        'rows': [
            {'name': name, 'value': value, 'width': round(100 * value / maximum, 2) if maximum else 0}
            for name, value in values
        ],
    }


def overview(departments, groups, courses, students):
    per_department = departments.annotate(
        course_count=Count('courses', distinct=True),
        group_count=Count('groups', distinct=True),
    )
    return {
        'cards': [
            metric('Факультеты', departments.count(), 'Строки справочника факультетов'),
            metric('Учебные группы', groups.count(), 'Группы выбранных факультетов'),
            metric('Курсы', courses.count(), 'Дисциплины в каталоге'),
            metric('Профили студентов', students.count(), 'Профили в выбранном срезе'),
        ],
        'charts': [
            chart('Курсы по факультетам', 'Количество дисциплин',
                  ((d.name, d.course_count) for d in per_department)),
            chart('Группы по факультетам', 'Количество учебных групп',
                  ((d.name, d.group_count) for d in per_department), 'teal'),
        ],
        'note': 'Каждый курс и каждая группа относятся к одному факультету.',
    }


def faculty_stats(departments, groups, courses, students):
    grouped = groups.select_related('department').annotate(size=Count('students')).order_by('-size', 'name', 'pk')
    faculty = departments.annotate(size=Count('students')).order_by('-size', 'name', 'pk')
    return {
        'cards': [
            metric('Учебные группы', groups.count(), 'Связь с факультетом'),
            metric('Профили с факультетом', students.filter(department__isnull=False).count(), 'Указан факультет'),
            metric('Группы с профилями', grouped.filter(size__gt=0).count(), 'Есть хотя бы один профиль'),
            metric('Профили без группы', students.filter(academic_group__isnull=True).count(), 'Учебная группа не назначена'),
        ],
        'charts': [
            chart('Профили по факультетам', 'По полю факультета в профиле',
                  ((d.name, d.size) for d in faculty)),
            chart('Профили по учебным группам', 'По членству в учебной группе',
                  ((f'{g.name} · {g.department.name}', g.size) for g in grouped), 'teal'),
        ],
        'note': 'Факультет и учебная группа хранятся в профиле отдельно. Профиль без группы не попадает в график групп.',
    }


def course_stats(departments, groups, courses, students, description):
    if description == 'filled':
        courses = courses.exclude(description='')
    elif description == 'empty':
        courses = courses.filter(description='')
    ranked = courses.select_related('department').annotate(size=Count('students')).order_by('-size', 'title', 'pk')
    count = courses.count()
    filled = courses.exclude(description='').count()
    return {
        'cards': [
            metric('Курсы', count, 'С учётом фильтров'),
            metric('С описанием', filled, 'Непустое поле описания'),
            metric('Записи на курсы', sum(c.size for c in ranked), 'Пары «студент и курс»'),
            metric('Студенты на курсах', StudentProfile.objects.filter(courses__in=courses).distinct().count(), 'Уникальные профили'),
        ],
        'charts': [
            chart('Записи по курсам', 'Число связанных профилей',
                  ((f'{c.title} · {c.department.name}', c.size) for c in ranked)),
            chart('Заполненность описаний', 'Количество курсов в выбранном срезе',
                  [('С описанием', filled), ('Без описания', count - filled)], 'teal'),
        ],
        'note': 'Студент может быть записан на несколько курсов. Счётчик уникальных студентов учитывает его один раз.',
    }


@login_required
@require_GET
@never_cache
def dashboard(request, section='overview'):
    all_departments = Department.objects.order_by('name', 'pk')
    selected = request.GET.get('faculty', '')
    departments = all_departments
    courses = Course.objects.all()
    groups = AcademicGroup.objects.all()
    students = StudentProfile.objects.all()
    if selected:
        # Keep malformed filter values from reaching an integer-field lookup.
        departments = all_departments.filter(pk=selected) if selected.isascii() and selected.isdigit() and len(selected) <= 10 else all_departments.none()
        courses = courses.filter(department__in=departments)
        groups = groups.filter(department__in=departments)
        students = students.filter(department__in=departments)
    description = request.GET.get('description', '')
    if section == 'departments':
        snapshot = faculty_stats(departments, groups, courses, students)
    elif section == 'courses':
        snapshot = course_stats(departments, groups, courses, students, description)
    else:
        snapshot = overview(departments, groups, courses, students)

    context = {
        **snapshot, 'dashboard_section': section, 'dashboard_title': dict(SECTIONS)[section],
        'sections': SECTIONS, 'faculties': all_departments, 'selected': selected,
        'description': description,
    }
    template = 'analytics/components/results.html' if request.GET.get('fragment') == '1' else 'analytics/dashboard.html'
    return render(request, template, context)
