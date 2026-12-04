from django.core.validators import RegexValidator
from django.db import models
from django.contrib.auth.models import AbstractUser, Group
# Create your models here.

phone_validator = RegexValidator(regex=r"^\+?[0-9\s()\-]{7,20}$", message = ('Enter a valid phone number'))


class User(AbstractUser):

    email = models.EmailField(max_length=254, unique = True, blank = False, null = False)

    def __str__(self):
        return self.username


class Profile(models.Model):
    user = models.OneToOneField(User, on_delete = models.CASCADE,related_name="profile")
    phone_number = models.CharField(max_length=20, validators = [phone_validator])
    profile_picture = models.ImageField(upload_to = 'profile_pics/', blank = True, null = True)
    address = models.CharField(max_length=100, blank = True, null = True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.user.username} Profile"

class ManagerRoleRequest(models.Model):
    class Status(models.TextChoices):
        PENDING = 'pending', 'Pending Verification',
        APPROVED = 'approved', 'Approved',
        REJECTED = 'rejected', 'Rejected',

    user = models.ForeignKey(
        User, on_delete=models.CASCADE,
        related_name='manager_role_request',
    )

    verification_notes = models.TextField(
        blank=True,
        help_text='Building/ HOA/ management verification details'
    )

    status = models.CharField(
        max_length=20, choices=Status.choices,
        default=Status.PENDING
    )
    created_at = models.DateTimeField(auto_now_add=True)
    reviewed_at = models.DateTimeField(blank=True, null=True)

    def __str__(self):
        return f"{self.user.username} - {self.get_status_display()}"

    def save(self, *args, **kwargs):
        super().save(*args, **kwargs)

        if self.status == self.Status.APPROVED:
            managers_group, _ = Group.objects.get_or_create(name='Building Managers')
            residents_group = Group.objects.filter(name='Residents').first()
            self.user.groups.add(managers_group)
            if residents_group:
                self.user.groups.add(residents_group)


