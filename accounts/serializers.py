from rest_framework import serializers

from .models import Course, Department


class DepartmentSerializer(serializers.ModelSerializer):
    name = serializers.CharField(max_length=200, error_messages={
        'required': 'Введите название факультета.',
        'blank': 'Введите название факультета.',
        'max_length': 'Название не должно превышать 200 символов.',
    })
    course_count = serializers.IntegerField(read_only=True)

    class Meta:
        model = Department
        fields = ['id', 'name', 'course_count']


class CourseSerializer(serializers.ModelSerializer):
    title = serializers.CharField(max_length=200, error_messages={
        'required': 'Введите название курса.',
        'blank': 'Введите название курса.',
        'max_length': 'Название не должно превышать 200 символов.',
    })
    department = serializers.PrimaryKeyRelatedField(
        queryset=Department.objects.all(),
        error_messages={
            'required': 'Выберите факультет.',
            'null': 'Выберите факультет.',
            'does_not_exist': 'Выбранного факультета больше нет. Обновите список.',
            'incorrect_type': 'Выберите факультет из списка.',
        },
    )
    department_name = serializers.CharField(source='department.name', read_only=True)

    class Meta:
        model = Course
        fields = ['id', 'title', 'department', 'department_name', 'description']


class CourseFilters(serializers.Serializer):
    search = serializers.CharField(required=False, allow_blank=True, max_length=100)
    department = serializers.IntegerField(required=False, min_value=1, max_value=2**31 - 1)
    ordering = serializers.ChoiceField(choices=['title', '-title', '-id'], default='title')
    description = serializers.ChoiceField(choices=['filled', 'empty'], required=False)
