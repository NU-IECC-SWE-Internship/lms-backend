from modules.notifications.models import Notification

#create
def create_notification(*, user, title, message, notification_type):
    return Notification.objects.create(
        user=user,
        title=title,
        message=message,
        notification_type=notification_type
    )


#read
def get_notification(*, actor, notification_id):
    return Notification.objects.get(
        notification_id=notification_id,
        user=actor
    )


def list_notifications(*, actor):
    return Notification.objects.filter(user=actor)


#update (is_read only)
def mark_as_read(*, actor, notification_id):
    notification = get_notification(
        actor=actor,
        notification_id=notification_id
    )

    if not notification.is_read:
        notification.is_read = True
        notification.save(update_fields=["is_read"])

    return notification


def mark_all_as_read(*, actor):
    return Notification.objects.filter(
        user=actor,
        is_read=False
    ).update(is_read=True)


#delete
def delete_notification(*, actor, notification_id):
    notification = get_notification(
        actor=actor,
        notification_id=notification_id
    )

    notification.delete()


def delete_all_notifications(*, actor):
    return Notification.objects.filter(user=actor).delete()
