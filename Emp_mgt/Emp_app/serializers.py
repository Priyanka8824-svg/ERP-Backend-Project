from rest_framework import serializers
from django.contrib.auth.models import User
from .models import Department, Employee, Project

class DepartmentSerializer(serializers.ModelSerializer):
    employee_count = serializers.IntegerField(read_only=True)
    class Meta:
        model = Department
        fields = ["id", "name", "description", "created_at", "updated_at", "employee_count"]

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "username", "first_name", "last_name", "email"]

class EmployeeSerializer(serializers.ModelSerializer):
    user = UserSerializer()
    department_name = serializers.CharField(source="department.name", read_only=True)

    class Meta:
        model = Employee
        fields = [
            "id", "user", "role", "department", "department_name",
            "title", "salary", "date_joined", "is_active",
            "created_at", "updated_at"
        ]

    def create(self, validated_data):
        user_data = validated_data.pop("user")
        user = User.objects.create(**user_data)
        return Employee.objects.create(user=user, **validated_data)

    def update(self, instance, validated_data):
        user_data = validated_data.pop("user", None)
        if user_data:
            for k, v in user_data.items():
                setattr(instance.user, k, v)
            instance.user.save()
        return super().update(instance, validated_data)

class ProjectSerializer(serializers.ModelSerializer):
    department_name = serializers.CharField(source="department.name", read_only=True)
    members = serializers.PrimaryKeyRelatedField(queryset=Employee.objects.all(), many=True, required=False)
    member_count = serializers.IntegerField(source="members.count", read_only=True)
    is_active = serializers.BooleanField(read_only=True)

    class Meta:
        model = Project
        fields = [
            "id", "name", "description", "department", "department_name",
            "members", "member_count", "start_date", "end_date", "is_active",
            "created_at", "updated_at"
        ]
