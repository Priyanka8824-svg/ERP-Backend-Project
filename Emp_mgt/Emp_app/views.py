from django.shortcuts import render

# Create your views here.
from django.db.models import Count, Sum, Q
from django.utils import timezone
from rest_framework import viewsets, mixins, status
from rest_framework.decorators import action
from rest_framework.response import Response

from .models import Department, Employee, Project
from .serializers import DepartmentSerializer, EmployeeSerializer, ProjectSerializer
from .permissions import RolePermission, get_employee

class DepartmentViewSet(viewsets.ModelViewSet):
    queryset = Department.objects.all().annotate(employee_count=Count("employees"))
    serializer_class = DepartmentSerializer
    permission_classes = [RolePermission]
    filterset_fields = ["name"]
    search_fields = ["name"]

    def get_queryset(self):
        qs = super().get_queryset()
        emp = get_employee(self.request.user)
        if self.request.user.is_superuser or (emp and emp.role == Employee.Roles.ADMIN):
            return qs
        if emp:
            return qs.filter(id=emp.department_id)
        return qs.none()

class EmployeeViewSet(viewsets.ModelViewSet):
    queryset = Employee.objects.select_related("user", "department").all()
    serializer_class = EmployeeSerializer
    permission_classes = [RolePermission]
    filterset_fields = ["role", "department", "is_active"]
    search_fields = ["user__username", "user__first_name", "user__last_name", "title"]
    ordering_fields = ["salary", "date_joined", "created_at"]

    def get_queryset(self):
        qs = super().get_queryset()
        emp = get_employee(self.request.user)
        if self.request.user.is_superuser or (emp and emp.role == Employee.Roles.ADMIN):
            return qs
        if emp and emp.role == Employee.Roles.MANAGER:
            return qs.filter(department_id=emp.department_id)
        if emp and emp.role == Employee.Roles.EMPLOYEE:
            return qs.filter(user_id=self.request.user.id)
        return qs.none()

class ProjectViewSet(viewsets.ModelViewSet):
    queryset = Project.objects.select_related("department").prefetch_related("members").all()
    serializer_class = ProjectSerializer
    permission_classes = [RolePermission]
    filterset_fields = ["department", "members", "start_date", "end_date"]
    search_fields = ["name", "description"]
    ordering_fields = ["start_date", "end_date", "created_at"]

    def get_queryset(self):
        qs = super().get_queryset()
        emp = get_employee(self.request.user)
        if self.request.user.is_superuser or (emp and emp.role == Employee.Roles.ADMIN):
            return qs
        if emp and emp.role == Employee.Roles.MANAGER:
            return qs.filter(department_id=emp.department_id)
        if emp and emp.role == Employee.Roles.EMPLOYEE:
            return qs.filter(members=emp)
        return qs.none()

    def perform_create(self, serializer):
        emp = get_employee(self.request.user)
        # Managers can only create projects for their own department
        if emp and emp.role == Employee.Roles.MANAGER:
            dept = serializer.validated_data.get("department")
            if dept and dept.id != emp.department_id:
                from rest_framework.exceptions import PermissionDenied
                raise PermissionDenied("Managers may only create projects in their own department.")
        serializer.save()

class ReportsViewSet(viewsets.ViewSet):
    permission_classes = [RolePermission]

    @action(detail=False, methods=["get"])
    def employees_by_department(self, request):
        emp = get_employee(request.user)
        qs = Department.objects.all()
        if not (request.user.is_superuser or (emp and emp.role == Employee.Roles.ADMIN)):
            if emp and emp.department_id:
                qs = qs.filter(id=emp.department_id)
            else:
                qs = qs.none()
        data = qs.annotate(employee_count=Count("employees")).values("id", "name", "employee_count")
        return Response(list(data))

    @action(detail=False, methods=["get"])
    def salary_by_department(self, request):
        emp = get_employee(request.user)
        qs = Department.objects.all()
        if not (request.user.is_superuser or (emp and emp.role == Employee.Roles.ADMIN)):
            if emp and emp.department_id:
                qs = qs.filter(id=emp.department_id)
            else:
                qs = qs.none()
        data = qs.annotate(total_salary=Sum("employees__salary")).values("id", "name", "total_salary")
        return Response(list(data))

    @action(detail=False, methods=["get"])
    def active_projects(self, request):
        today = timezone.now().date()
        emp = get_employee(request.user)
        qs = Project.objects.filter(Q(end_date__isnull=True) | Q(end_date__gte=today))
        if not (request.user.is_superuser or (emp and emp.role == Employee.Roles.ADMIN)):
            if emp and emp.role == Employee.Roles.MANAGER:
                qs = qs.filter(department_id=emp.department_id)
            elif emp and emp.role == Employee.Roles.EMPLOYEE:
                qs = qs.filter(members=emp)
            else:
                qs = qs.none()
        data = qs.annotate(member_count=Count("members")).values(
            "id", "name", "department_id", "department__name", "start_date", "end_date", "member_count"
        )
        # normalize department name key
        result = [
            {
                "id": row["id"],
                "name": row["name"],
                "department": {"id": row["department_id"], "name": row["department__name"]},
                "start_date": row["start_date"],
                "end_date": row["end_date"],
                "is_active": True,
                "member_count": row["member_count"],
            }
            for row in data
        ]
        return Response(result)
