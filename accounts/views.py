from django.contrib.auth.decorators import login_required
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.shortcuts import render
from django.urls import reverse
from django.db.models import Q
from django.views.generic import CreateView, DeleteView, ListView, UpdateView


from .models import AcademicGroup, Course, Department


def is_methodist(user):
    return user.is_authenticated and user.groups.filter(name='Методист').exists()


def index(request):
    cards = []
    if request.user.is_authenticated:
        cards = [
            {'title': 'Факультеты', 'count': Department.objects.count(),
             'url': 'department_list', 'code': 'Ф', 'tone': 'azure'},
            {'title': 'Учебные группы', 'count': AcademicGroup.objects.count(),
             'url': 'academic_group_list', 'code': 'Г', 'tone': 'teal'},
            {'title': 'Курсы', 'count': Course.objects.count(),
             'url': 'course_list', 'code': 'К', 'tone': 'indigo'},
        ]
    return render(request, 'index.html', {'cards': cards})


@login_required
def profile(request):
    return render(request, 'profile.html', {'is_methodist': is_methodist(request.user)})


class SectionMixin:
    section = None

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context.update(is_methodist=is_methodist(self.request.user), section=self.section)
        return context


class RecordList(LoginRequiredMixin, SectionMixin, ListView):
    template_name = 'record_list.html'

    def get_queryset(self):
        records = super().get_queryset().order_by('pk')
        if self.section['department']:
            records = records.select_related('department')
        self.query = self.request.GET.get('q', '').strip()[:100]
        if self.query:
            condition = Q(**{self.section['search_field'] + '__icontains': self.query})
            if self.section['department']:
                condition |= Q(department__name__icontains=self.query)
            records = records.filter(condition)
        return records

    def get_context_data(self, **kwargs):
        context = super().get_context_data(query=self.query, **kwargs)
        context['column_count'] = (
            2 + self.section['department'] + self.section['description']
            + context['is_methodist']
        )
        return context


class MethodistMutation(LoginRequiredMixin, UserPassesTestMixin, SectionMixin):
    def test_func(self):
        return is_methodist(self.request.user)

    def get_success_url(self):
        return reverse(self.section['list_url'])


class RecordCreate(MethodistMutation, CreateView):
    template_name = 'record_form.html'


class RecordUpdate(MethodistMutation, UpdateView):
    template_name = 'record_form.html'


class RecordDelete(MethodistMutation, DeleteView):
    template_name = 'record_confirm_delete.html'


@login_required
def workspace(request):
    return render(request, 'workspace/index.html', {'can_manage': is_methodist(request.user)})
