from .models import Audit

#create
def create_audit_log(*, actor, action, entity_type, entity_id):
    return Audit.objects.create(
        actor=actor,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id
    )

#read
def get_audit_log(*, log_id):
    return Audit.objects.get(log_id=log_id)


def list_audit_logs(*, actor=None, action=None, entity_type=None, entity_id=None):
    logs = Audit.objects.all()

    if actor is not None:
        logs = logs.filter(actor=actor)

    if action is not None:
        logs = logs.filter(action=action)

    if entity_type is not None:
        logs = logs.filter(entity_type=entity_type)

    if entity_id is not None:
        logs = logs.filter(entity_id=entity_id)

    return logs