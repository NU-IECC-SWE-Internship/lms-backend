import uuid
from django.db import models
from modules.accounts.models import User

# Create your models here.
class Audit(models.Model):
    class Action(models.TextChoices):
        ACCOUNT_CREATED = "ACCOUNT_CREATED", "Account Created"
        ACCOUNT_UPDATED = "ACCOUNT_UPDATED", "Account Updated"
        ACCOUNT_STATUS_CHANGED = "ACCOUNT_STATUS_CHANGED", "Account Status Changed"
        ACCOUNT_DELETED = "ACCOUNT_DELETED", "Account Deleted"
        ACCOUNT_RESTORED = "ACCOUNT_RESTORED", "Account Restored"
        LOGIN = "LOGIN", "Login"
        LOGOUT = "LOGOUT", "Logout"
        PASSWORD_CHANGED = "PASSWORD_CHANGED", "Password Changed"
        
    log_id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    actor = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name="audit_logs")
    action = models.CharField(max_length=100, choices=Action.choices)
    entity_type = models.CharField(max_length=100)
    entity_id = models.UUIDField()
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.action} - {self.created_at}"
    