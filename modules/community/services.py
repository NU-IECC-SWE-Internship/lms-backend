from django.core.exceptions import ValidationError

from .models import Announcement, CourseReview, DiscussionPost, DiscussionThread


def _update(instance, allowed_fields, fields):
    invalid_fields = fields.keys() - set(allowed_fields)
    if invalid_fields:
        raise ValidationError(
            {field: "This field cannot be updated." for field in sorted(invalid_fields)}
        )

    for field, value in fields.items():
        setattr(instance, field, value)
    instance.full_clean()
    if fields:
        instance.save(update_fields=fields.keys())
    return instance


def create_review(*, enrollment, rating, comment=""):
    review = CourseReview(enrollment=enrollment, rating=rating, comment=comment)
    review.full_clean()
    review.save()
    return review


def list_reviews():
    return CourseReview.objects.order_by("-created_at", "pk")


def get_review(*, review_id):
    return CourseReview.objects.get(pk=review_id)


def update_review(*, review_id, rating=None, comment=None):
    review = get_review(review_id=review_id)
    if rating is not None:
        review.rating = rating
    if comment is not None:
        review.comment = comment
    review.full_clean()
    review.save(update_fields=["rating", "comment"])
    return review


def delete_review(*, review_id):
    get_review(review_id=review_id).delete()


def create_announcement(*, course, author, title, content):
    announcement = Announcement(
        course=course,
        author=author,
        title=title,
        content=content,
    )
    announcement.full_clean()
    announcement.save()
    return announcement


def list_announcements():
    return Announcement.objects.order_by("-created_at", "pk")


def get_announcement(*, announcement_id):
    return Announcement.objects.get(pk=announcement_id)


def update_announcement(*, announcement_id, **fields):
    announcement = get_announcement(announcement_id=announcement_id)
    return _update(announcement, ("course", "author", "title", "content"), fields)


def delete_announcement(*, announcement_id):
    get_announcement(announcement_id=announcement_id).delete()


def create_discussion_thread(*, course, created_by, title):
    thread = DiscussionThread(
        course=course,
        created_by=created_by,
        title=title,
    )
    thread.full_clean()
    thread.save()
    return thread


def list_discussion_threads():
    return DiscussionThread.objects.order_by("-created_at", "pk")


def get_discussion_thread(*, thread_id):
    return DiscussionThread.objects.get(pk=thread_id)


def update_discussion_thread(*, thread_id, **fields):
    thread = get_discussion_thread(thread_id=thread_id)
    return _update(thread, ("course", "created_by", "title"), fields)


def delete_discussion_thread(*, thread_id):
    get_discussion_thread(thread_id=thread_id).delete()


def create_discussion_post(*, thread, author, content, parent_post=None):
    post = DiscussionPost(
        thread=thread,
        author=author,
        content=content,
        parent_post=parent_post,
    )
    post.full_clean()
    post.save()
    return post


def list_discussion_posts():
    return DiscussionPost.objects.order_by("created_at", "pk")


def get_discussion_post(*, post_id):
    return DiscussionPost.objects.get(pk=post_id)


def update_discussion_post(*, post_id, **fields):
    post = get_discussion_post(post_id=post_id)
    return _update(post, ("thread", "author", "parent_post", "content"), fields)


def delete_discussion_post(*, post_id):
    get_discussion_post(post_id=post_id).delete()
