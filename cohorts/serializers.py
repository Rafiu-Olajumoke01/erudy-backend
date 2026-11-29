from rest_framework import serializers

from .models import Course, Cohort


class CourseSerializer(serializers.ModelSerializer):
    class Meta:
        model = Course
        fields = [
            'id',
            'school',
            'name',
            'description',
            'duration_weeks',
            'fee',
            'is_active',
            'created_at',
        ]
        read_only_fields = ['id', 'created_at']
        extra_kwargs = {'school': {'required': False}}
        validators = []

    def validate(self, data):
        user = self.context['request'].user
        if user.role != 'platform_owner':
            data.pop('school', None)
            name = data.get('name', getattr(self.instance, 'name', None))
            duplicates = Course.objects.filter(school=user.school, name=name)
            if self.instance:
                duplicates = duplicates.exclude(pk=self.instance.pk)
            if duplicates.exists():
                raise serializers.ValidationError({'name': 'A course with this name already exists.'})  # the view sets it from the admin's own school
        elif not self.instance and not data.get('school'):
            raise serializers.ValidationError({'school': 'This field is required.'})
        return data


class CohortSerializer(serializers.ModelSerializer):
    student_count = serializers.IntegerField(read_only=True)
    school_name = serializers.CharField(source='school.name', read_only=True)
    course_name = serializers.CharField(source='course.name', read_only=True)
    tutor_name = serializers.SerializerMethodField()

    class Meta:
        model = Cohort
        fields = [
            'id',
            'school',
            'course',
            'name',
            'tutor',
            'start_date',
            'end_date',
            'status',
            'is_active',
            'student_count',
            'school_name',
            'course_name',
            'tutor_name',
            'created_at',
        ]
        read_only_fields = ['id', 'created_at']
        extra_kwargs = {'school': {'required': False}}
        validators = []

    def validate_tutor(self, value):
        if value is not None and value.role != 'tutor':
            raise serializers.ValidationError(
                "Selected user must have the role 'tutor'."
            )
        return value

    def validate(self, data):
        user = self.context['request'].user
        if user.role != 'platform_owner':
            data.pop('school', None)  # the view sets it from the admin's own school
            school = user.school
        else:
            school = data.get('school', getattr(self.instance, 'school', None))
            if not school:
                raise serializers.ValidationError({'school': 'This field is required.'})

        course = data.get('course', getattr(self.instance, 'course', None))
        tutor = data.get('tutor', getattr(self.instance, 'tutor', None))
        name = data.get('name', getattr(self.instance, 'name', None))

        duplicates = Cohort.objects.filter(school=school, name=name)
        if self.instance:
            duplicates = duplicates.exclude(pk=self.instance.pk)
        if duplicates.exists():
            raise serializers.ValidationError({'name': 'A cohort with this name already exists.'})
        name = data.get('name', getattr(self.instance, 'name', None))

        duplicates = Cohort.objects.filter(school=school, name=name)
        if self.instance:
            duplicates = duplicates.exclude(pk=self.instance.pk)
        if duplicates.exists():
            raise serializers.ValidationError({'name': 'A cohort with this name already exists.'})
        name = data.get('name', getattr(self.instance, 'name', None))

        duplicates = Cohort.objects.filter(school=school, name=name)
        if self.instance:
            duplicates = duplicates.exclude(pk=self.instance.pk)
        if duplicates.exists():
            raise serializers.ValidationError({'name': 'A cohort with this name already exists.'})
        name = data.get('name', getattr(self.instance, 'name', None))

        duplicates = Cohort.objects.filter(school=school, name=name)
        if self.instance:
            duplicates = duplicates.exclude(pk=self.instance.pk)
        if duplicates.exists():
            raise serializers.ValidationError({'name': 'A cohort with this name already exists.'})

        if course and course.school_id != school.id:
            raise serializers.ValidationError(
                {"course": "This course does not belong to this school."}
            )
        if tutor and tutor.school_id != school.id:
            raise serializers.ValidationError(
                {"tutor": "This tutor does not belong to this school."}
            )
        return data

    def get_tutor_name(self, obj):
        if not obj.tutor:
            return None
        return obj.tutor.get_full_name() or obj.tutor.username