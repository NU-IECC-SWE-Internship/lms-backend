from .models import CourseReview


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
