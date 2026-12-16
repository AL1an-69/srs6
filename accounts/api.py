from django.db import transaction
from django.db.models import Count, Q
from django.utils.decorators import method_decorator
from django.views.decorators.cache import never_cache
from rest_framework import status, viewsets
from rest_framework.authentication import SessionAuthentication
from rest_framework.exceptions import APIException
from rest_framework.pagination import PageNumberPagination
from rest_framework.permissions import BasePermission, SAFE_METHODS
from rest_framework.renderers import JSONRenderer
from rest_framework.routers import SimpleRouter

from .models import Course, Department
from .serializers import CourseFilters, CourseSerializer, DepartmentSerializer
from .views import is_methodist


class RegistryPermission(BasePermission):
    message = 'Изменять данные может только пользователь группы «Методист».'

    def has_permission(self, request, view):
        return request.user.is_authenticated and (
            request.method in SAFE_METHODS or is_methodist(request.user)
        )


class DepartmentInUse(APIException):
    status_code = status.HTTP_409_CONFLICT
    default_detail = 'Факультет связан с курсами, группами или студентами. Сначала перенесите или удалите связанные записи.'
    default_code = 'department_in_use'


class CoursePagination(PageNumberPagination):
    page_size = 12


@method_decorator(never_cache, name='dispatch')
class RegistryViewSet(viewsets.ModelViewSet):
    authentication_classes = [SessionAuthentication]
    permission_classes = [RegistryPermission]
    renderer_classes = [JSONRenderer]


class DepartmentViewSet(RegistryViewSet):
    serializer_class = DepartmentSerializer

    def get_queryset(self):
        return Department.objects.annotate(course_count=Count('courses')).order_by('name', 'pk')

    def perform_create(self, serializer):
        instance = serializer.save()
        instance.course_count = 0

    @transaction.atomic
    def perform_destroy(self, instance):
        department = Department.objects.select_for_update().get(pk=instance.pk)
        if department.courses.exists() or department.groups.exists() or department.students.exists():
            raise DepartmentInUse()
        department.delete()


class CourseViewSet(RegistryViewSet):
    serializer_class = CourseSerializer
    pagination_class = CoursePagination

    def get_queryset(self):
        courses = Course.objects.select_related('department')
        if self.action != 'list':
            return courses

        filters = CourseFilters(data=self.request.query_params)
        filters.is_valid(raise_exception=True)
        values = filters.validated_data
        search = values.get('search')
        if search:
            courses = courses.filter(Q(title__icontains=search) | Q(description__icontains=search))
        if 'department' in values:
            courses = courses.filter(department_id=values['department'])
        if values.get('description') == 'filled':
            courses = courses.exclude(description='')
        elif values.get('description') == 'empty':
            courses = courses.filter(description='')
        return courses.order_by(values['ordering'], 'pk')


router = SimpleRouter()
router.register('departments', DepartmentViewSet, basename='api-department')
router.register('courses', CourseViewSet, basename='api-course')
