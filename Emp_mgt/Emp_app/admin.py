#from django.contrib import admin

# Register your models here.
from django.contrib import admin
from .models import Department, Employee, Project

@admin.register(Department)
class DepartmentAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "created_at")
    search_fields = ("name",)

@admin.register(Employee)
class EmployeeAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "role", "department", "salary", "is_active")
    list_filter = ("role", "department", "is_active")
    search_fields = ("user__username", "user__first_name", "user__last_name", "title")

@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ("id", "name", "department", "start_date", "end_date", "is_active")
    list_filter = ("department",)
    search_fields = ("name", "description")
    filter_horizontal = ("members",)
