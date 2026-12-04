from django.contrib import admin
from accounts.models import ManagerRoleRequest, Profile, User

# Register your models here.
admin.site.register(User)
admin.site.register(Profile)

@admin.register(ManagerRoleRequest)
class ManagerRoleRequestAdmin(admin.ModelAdmin):
    list_display = ('user', 'status','created_at','reviewed_at')
    list_filter = ('status',)
    search_fields = ('user__username', 'user__email','verification_notes')