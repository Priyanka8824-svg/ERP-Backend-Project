from rest_framework.permissions import BasePermission, SAFE_METHODS
from .models import Employee, Department, Project

def get_employee(user):
    try:
        return user.employee  # OneToOne
    except Employee.DoesNotExist:
        return None

class RolePermission(BasePermission):
    """
    ADMIN: full access
    MANAGER: CRUD within own department; read reports for own dept
    EMPLOYEE: read own profile + own projects; read only for others; cannot create
    """
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        emp = get_employee(request.user)
        if request.user.is_superuser or (emp and emp.role == Employee.Roles.ADMIN):
            return True

        # Managers and Employees:
        if view.basename in {"department", "employee", "project", "reports"}:
            if request.method in SAFE_METHODS:
                return True
            # Non-safe methods: Manager allowed; Employee not allowed
            return bool(emp and emp.role == Employee.Roles.MANAGER)
        return False

    def has_object_permission(self, request, view, obj):
        emp = get_employee(request.user)
        if request.user.is_superuser or (emp and emp.role == Employee.Roles.ADMIN):
            return True

        if isinstance(obj, Department):
            if emp and emp.role in [Employee.Roles.MANAGER, Employee.Roles.EMPLOYEE]:
                # Can see only own department objects
                return emp.department_id == obj.id if request.method in SAFE_METHODS else emp.role == Employee.Roles.MANAGER and emp.department_id == obj.id
            return False

        if isinstance(obj, Employee):
            if request.method in SAFE_METHODS:
                # Managers: see employees in own dept; Employees: can see self
                return (emp and emp.role == Employee.Roles.MANAGER and obj.department_id == emp.department_id) or (emp and obj.user_id == emp.user_id)
            # Modify: Manager can modify employees in own dept; Employee can modify only self (profile)
            if emp and emp.role == Employee.Roles.MANAGER:
                return obj.department_id == emp.department_id
            return emp and obj.user_id == emp.user_id

        if isinstance(obj, Project):
            if request.method in SAFE_METHODS:
                if emp and emp.role == Employee.Roles.MANAGER:
                    return obj.department_id == emp.department_id
                if emp and emp.role == Employee.Roles.EMPLOYEE:
                    return obj.members.filter(id=emp.id).exists()
                return False
            # Modify: Manager within dept
            return emp and emp.role == Employee.Roles.MANAGER and obj.department_id == emp.department_id

        return False
